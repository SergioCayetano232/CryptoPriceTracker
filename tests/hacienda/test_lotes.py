"""Tests de /lotes: lo que queda de cada compra, con FIFO."""

from datetime import datetime, timezone

import pytest

import main
from crypto_tracker.hacienda import fifo, lotes
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.nucleo import coingecko, database
from crypto_tracker.nucleo.config import Config, Posicion, Watch

ENERO = datetime(2026, 1, 10, tzinfo=timezone.utc)
MARZO = datetime(2026, 3, 5, tzinfo=timezone.utc)
MAYO = datetime(2026, 5, 20, tzinfo=timezone.utc)


def _pos(cantidad, invertido):
    return Posicion("bitcoin", cantidad, invertido)


def _mov(id, tipo, cantidad, coste, antes, cuando):
    return Movimiento(id, "bitcoin", tipo, cantidad, coste, antes, cuando)


def _quedan(movimientos, cartera):
    return fifo.lotes(movimientos, (cartera,))["bitcoin"]


def test_la_venta_se_come_el_lote_mas_viejo_y_lo_demas_guarda_su_fecha():
    historia = [
        _mov(1, "compra", 1, 100, None, ENERO),
        _mov(2, "compra", 1, 300, _pos(1, 100), MARZO),
        _mov(3, "venta", 1.5, 600, _pos(2, 400), MAYO),
    ]

    quedan = _quedan(historia, _pos(0.5, 150))

    assert len(quedan) == 1
    assert quedan[0].cuando == MARZO
    assert quedan[0].cantidad == pytest.approx(0.5)
    assert quedan[0].coste == pytest.approx(150)


def test_lo_del_env_va_primero_y_sin_fecha():
    historia = [_mov(1, "compra", 1, 300, _pos(1, 100), MARZO)]

    quedan = _quedan(historia, _pos(2, 400))

    assert [lote.cuando for lote in quedan] == [None, MARZO]


def test_lo_que_gana_cada_lote_a_precio_de_hoy():
    r = lotes.calcular(
        "bitcoin", [fifo.Lote(1, 100, ENERO), fifo.Lote(1, 300, MARZO)], 200.0
    )

    primero, segundo = r.vivos
    assert primero.ganancia == pytest.approx(100)
    assert primero.porcentaje == pytest.approx(100)
    assert segundo.ganancia == pytest.approx(-100)
    assert segundo.precio_compra == pytest.approx(300)
    assert (r.verdes, r.rojos) == (1, 1)
    assert r.cantidad == pytest.approx(2)


def test_sin_coste_o_sin_precio_no_hay_ganancia():
    r = lotes.calcular("bitcoin", [fifo.Lote(1, None, ENERO)], 200.0)
    assert r.vivos[0].ganancia is None
    assert r.vivos[0].valor == pytest.approx(200)

    r = lotes.calcular("bitcoin", [fifo.Lote(1, 100, ENERO)], None)
    assert r.vivos[0].ganancia is None
    assert (r.verdes, r.rojos) == (0, 0)


def test_una_recompensa_a_coste_cero_no_da_porcentaje():
    r = lotes.calcular("bitcoin", [fifo.Lote(1, 0.0, ENERO)], 200.0)

    assert r.vivos[0].ganancia == pytest.approx(200)
    assert r.vivos[0].porcentaje is None


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr(coingecko, "get_prices", lambda *a, **k: {"bitcoin": 200.0})
    ruta = str(tmp_path / "test.db")
    database.init_db(ruta)
    return Config(
        telegram_token="token",
        telegram_chat_id="123",
        watchlist=[Watch("bitcoin", percent=5)],
        vs_currency="eur",
        check_interval=300,
        database_path=ruta,
        history_days=0,
    )


def test_lotes_por_telegram_tras_comprar_y_vender(config):
    main.responder(config, "compra", "btc 1 100")
    main.responder(config, "compra", "btc 1 300")
    main.responder(config, "venta", "btc 0.5 150")

    texto = main.responder(config, "lotes", "btc")

    assert "<b>Bitcoin</b>: 1,5 en 2 lotes" in texto
    # El primero ya va a medias: de 1 a 100 quedan 0,5 a 100 cada uno.
    assert "· 0,5 a €100,00" in texto
    assert "🔺 <b>+€50,00</b> (+100,0%)" in texto
    assert "🔻 <b>-€100,00</b> (-33,3%)" in texto
    assert "🟢 1 ganando · 🔴 1 perdiendo" in texto


def test_lotes_de_una_que_no_tienes(config):
    main.responder(config, "compra", "btc 1 100")

    assert "No tienes <b>solana</b>" in main.responder(config, "lotes", "sol")


def test_lotes_sin_cartera(config):
    assert "No tienes cartera puesta" in main.responder(config, "lotes", "")


def test_con_un_solo_lote_no_cuenta_cuantos_ganan(config):
    main.responder(config, "compra", "btc 1 100")

    texto = main.responder(config, "lotes", "")

    assert "1 en 1 lote" in texto
    assert "ganando" not in texto
