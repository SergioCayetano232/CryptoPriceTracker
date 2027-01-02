from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.inversion import ventas
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.mensajes.cartera import formatear_ventas
from crypto_tracker.nucleo.config import Posicion

INICIO = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


def _mov(n, tipo, dia, cantidad, coste, antes=None, coin="bitcoin"):
    tenia = Posicion(coin, *antes) if antes else None
    cuando = INICIO + timedelta(days=dia)
    return Movimiento(n, coin, tipo, cantidad, coste, tenia, cuando)


def _redondas(*pares):
    """Comprar 1 por 100 y venderlo entero: (días guardado, lo que dieron)."""
    lista, dia = [], 0
    for dias, cobrado in pares:
        n = len(lista)
        lista.append(_mov(n + 1, "compra", dia, 1, 100))
        lista.append(_mov(n + 2, "venta", dia + dias, 1, cobrado, (1, 100)))
        dia += dias + 1
    return lista


def test_los_dias_y_el_porcentaje():
    v = ventas.calcular(_redondas((10, 150), (40, 80)))

    assert [x.dias for x in v.todas] == [pytest.approx(40), pytest.approx(10)]
    assert v.mejor.porcentaje == pytest.approx(50)
    assert v.peor.ganancia == pytest.approx(-20)
    assert len(v.ganando.ventas) == len(v.perdiendo.ventas) == 1


def test_si_sale_de_dos_compras_pesa_cada_una():
    lista = [
        _mov(1, "compra", 0, 1, 100),
        _mov(2, "compra", 10, 3, 300, (1, 100)),
        _mov(3, "venta", 20, 2, 300, (4, 400)),
    ]

    # Una llevaba 20 días y la otra, 10.
    assert ventas.calcular(lista).todas[0].dias == pytest.approx(15)


def test_lo_del_env_no_lleva_fecha():
    lista = [_mov(1, "venta", 5, 1, 150, (2, 200))]

    v = ventas.calcular(lista)

    assert v.todas[0].dias is None
    assert v.todas[0].porcentaje == pytest.approx(50)
    assert "guardada no sé cuánto" in formatear_ventas(v, "eur", None)


@pytest.mark.parametrize(
    ("ganando", "perdiendo", "costumbre"),
    [(5, 60, "pronto"), (60, 5, "tarde"), (30, 32, "igual"), (0.1, 0.3, "igual")],
)
def test_la_costumbre(ganando, perdiendo, costumbre):
    v = ventas.calcular(_redondas(*[(ganando, 120), (perdiendo, 90)] * 3))

    assert v.costumbre == costumbre


def test_con_pocas_no_dice_la_costumbre():
    v = ventas.calcular(_redondas((5, 120), (5, 120), (5, 120), (60, 90)))

    assert v.costumbre is None
    assert "Con 3 de cada te digo" in formatear_ventas(v, "eur", None)


def test_ni_gana_ni_pierde_no_va_en_ningun_grupo():
    v = ventas.calcular(_redondas((5, 100)))

    assert len(v.todas) == 1
    assert not v.ganando.ventas and not v.perdiendo.ventas
    assert "Ganando: <b>0</b>\n" in formatear_ventas(v, "eur", None)


def test_sin_lo_que_costo_no_cuenta():
    lista = [
        _mov(1, "recompensa", 0, 1, 0),
        _mov(2, "venta", 5, 1, 50, (1, 0)),
        _mov(3, "venta", 6, 1, None, (2, 200), "ethereum"),
    ]
    v = ventas.calcular(lista)

    assert v.todas == [] and v.sin_datos == 2
    assert "no sé lo que te dieron" in formatear_ventas(v, "eur", None)


def test_solo_las_de_una():
    lista = _redondas((10, 150)) + [
        _mov(8, "venta", 50, 1, 90, (1, 100), "solana"),
    ]

    v = ventas.calcular(lista, "solana")

    assert [x.coin_id for x in v.todas] == ["solana"]
