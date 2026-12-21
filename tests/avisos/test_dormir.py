"""Tests de /dormir: las horas tranquilas cambiadas desde Telegram."""

import time as reloj
from dataclasses import replace
from datetime import datetime, time, timedelta

import pytest

import main
from crypto_tracker.avisos.diario import duerme, leer_dormir, separar_finde
from crypto_tracker.nucleo import binance, coingecko, database, telegram
from crypto_tracker.nucleo.config import Config, ConfigError, Watch


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("23-8", (time(23), time(8))),
        ("23:30 7:00", (time(23, 30), time(7))),
        ("de 0 a 7", (time(0), time(7))),
        ("  1-6:45 ", (time(1), time(6, 45))),
        ("no", None),
        ("OFF", None),
    ],
)
def test_leer(texto, esperado):
    assert leer_dormir(texto) == esperado


@pytest.mark.parametrize("texto", ["23", "mañana", "25-8", "23-8-9", "a-b"])
def test_leer_mal_escrito(texto):
    with pytest.raises(ConfigError, match="No entiendo"):
        leer_dormir(texto)


def test_leer_misma_hora():
    with pytest.raises(ConfigError, match="misma hora"):
        leer_dormir("8-8")


def test_se_guarda_y_se_lee(tmp_path):
    ruta = str(tmp_path / "test.db")
    database.init_db(ruta)

    assert database.horas_dormir(ruta) == (False, None)
    database.guardar_dormir(ruta, (time(23, 30), time(7)))
    assert database.horas_dormir(ruta) == (True, (time(23, 30), time(7)))
    database.guardar_dormir(ruta, None)
    assert database.horas_dormir(ruta) == (True, None)


def test_lo_guardado_roto_manda_el_env(tmp_path):
    ruta = str(tmp_path / "test.db")
    database.init_db(ruta)
    with database._connect(ruta) as conn:
        conn.execute(
            "INSERT INTO ajustes (clave, valor) VALUES (?, ?)",
            (database.HORAS_DORMIR, "las once"),
        )

    assert database.horas_dormir(ruta) == (False, None)


# --- el comando ---


@pytest.fixture
def config(tmp_path):
    ruta = str(tmp_path / "test.db")
    database.init_db(ruta)
    return Config("token", "123", [Watch("bitcoin", percent=5)], "eur", 300, ruta, 0)


@pytest.fixture
def enviados(monkeypatch):
    lista = []
    monkeypatch.setattr(
        telegram, "send_message", lambda t, c, texto, **kw: lista.append(texto) or True
    )
    return lista


def _mensaje(texto):
    return {"chat": {"id": 123}, "text": texto, "date": int(reloj.time())}


def test_a_secas_sin_nada(config, enviados):
    main.atender(config, _mensaje("/dormir"))

    assert "suenan siempre" in enviados[0]


def test_a_secas_dice_las_del_env(config, enviados):
    del_env = replace(config, horas_tranquilas=(time(23), time(8)))

    main.atender(del_env, _mensaje("/dormir"))

    assert "De 23:00 a 08:00 los avisos llegan sin sonar" in enviados[0]


def test_ponerlas_cambia_el_sonido(config, enviados):
    tres = datetime(2026, 9, 29, 3, 0)
    assert main._sin_sonido(config, tres) is False

    main.atender(config, _mensaje("/dormir 23-8"))

    assert "de 23:00 a 08:00 te llegan sin sonar" in enviados[0]
    assert main._sin_sonido(config, tres) is True
    assert main._sin_sonido(config, datetime(2026, 9, 29, 15, 0)) is False


def test_no_gana_al_env(config, enviados):
    del_env = replace(config, horas_tranquilas=(time(23), time(8)))

    main.atender(del_env, _mensaje("/dormir no"))
    main.atender(del_env, _mensaje("/dormir"))

    assert "suenan siempre" in enviados[0]
    assert "Ahora los avisos suenan siempre" in enviados[1]
    assert main._sin_sonido(del_env, datetime(2026, 9, 29, 3, 0)) is False


def test_mal_escrito_no_toca_nada(config, enviados):
    main.atender(config, _mensaje("/dormir <b>pronto</b>"))

    assert "No entiendo '&lt;b&gt;pronto&lt;/b&gt;'" in enviados[0]
    assert database.horas_dormir(config.database_path) == (False, None)


def test_tranquilas_es_lo_mismo(config, enviados):
    main.atender(config, _mensaje("/tranquilas 0-7"))

    assert "de 00:00 a 07:00" in enviados[0]


def test_noche_sigue_siendo_el_hotel(config, enviados):
    main.atender(config, _mensaje("/dormir 23-8"))

    assert main.comandos.interpretar("/noche")[0] == "hotel"


def test_sale_en_ajustes(config, enviados):
    main.atender(config, _mensaje("/dormir 1-6"))
    main.atender(config, _mensaje("/ajustes"))

    assert "🌙 Sin sonar de 01:00 a 06:00" in enviados[1]


def test_los_avisos_llegan_sin_sonar(config, monkeypatch):
    sonidos = []
    monkeypatch.setattr(
        telegram,
        "send_message",
        lambda t, c, texto, sin_sonido=False, **kw: sonidos.append(sin_sonido) or True,
    )
    monkeypatch.setattr(coingecko, "get_prices", lambda ids, cur: {"bitcoin": 90000.0})
    # El ciclo también mira el máximo y Binance: sin esto, saldría a internet.
    monkeypatch.setattr(coingecko, "maximos", lambda ids, cur: {})
    monkeypatch.setattr(binance, "precios", lambda ids, cur: {})
    ahora = datetime.now()
    database.guardar_dormir(
        config.database_path,
        (
            (ahora - timedelta(hours=1)).time().replace(second=0, microsecond=0),
            (ahora + timedelta(hours=1)).time().replace(second=0, microsecond=0),
        ),
    )

    main.ejecutar_ciclo(config, {"bitcoin": "%60000.0"})

    assert sonidos == [True]


# --- los findes ---

# El 25 de septiembre de 2026 es viernes.
NOCHE = (time(23), time(8))


@pytest.mark.parametrize(
    "dia, hora, sin_sonar",
    [
        (24, 23, True),  # jueves por la noche, la de siempre
        (25, 7, True),
        (25, 23, False),  # el viernes a las 23 aún estás despierto
        (26, 0, False),
        (26, 1, True),
        (26, 10, True),
        (26, 11, False),
        (27, 10, True),
        (27, 23, True),  # el domingo ya es la noche del lunes
        (28, 7, True),
        (28, 8, False),
    ],
)
def test_duerme_con_otro_horario_los_findes(dia, hora, sin_sonar):
    ahora = datetime(2026, 9, dia, hora)

    assert duerme(ahora, NOCHE, (time(1), time(11))) is sin_sonar


def test_un_finde_que_empieza_antes_de_las_doce():
    finde = (time(22), time(11))

    assert duerme(datetime(2026, 9, 25, 22, 30), NOCHE, finde) is True
    assert duerme(datetime(2026, 9, 27, 22, 30), NOCHE, finde) is False


def test_duerme_solo_unos_dias():
    sabado, lunes = datetime(2026, 9, 26, 3), datetime(2026, 9, 28, 3)

    assert (duerme(sabado, NOCHE, None), duerme(lunes, NOCHE, None)) == (False, True)
    assert (duerme(sabado, None, NOCHE), duerme(lunes, None, NOCHE)) == (True, False)


def test_con_el_mismo_horario_da_igual_el_dia():
    for tramo in (NOCHE, (time(1), time(7)), (time(14), time(16))):
        for h in range(24):
            una = {
                duerme(datetime(2026, 9, dia, h), tramo, tramo) for dia in range(21, 28)
            }
            assert len(una) == 1


def test_separar_finde():
    assert separar_finde("findes 0-11") == (True, "0-11")
    assert separar_finde("Finde") == (True, "")
    assert separar_finde("23-8") == (False, "23-8")


def test_dormir_findes(config, enviados):
    diez_sabado = datetime(2026, 9, 26, 10)
    main.atender(config, _mensaje("/dormir 23-8"))
    assert main._sin_sonido(config, diez_sabado) is False

    main.atender(config, _mensaje("/dormir findes 0-11"))
    main.atender(config, _mensaje("/dormir"))
    main.atender(config, _mensaje("/ajustes"))

    assert main._sin_sonido(config, diez_sabado) is True
    assert "de 00:00 a 11:00" in enviados[1]
    assert "De 23:00 a 08:00" in enviados[2]
    assert "🛌 Los findes, de 00:00 a 11:00" in enviados[2]
    assert "🛌 Los findes, sin sonar de 00:00 a 11:00" in enviados[3]

    main.atender(config, _mensaje("/dormir findes igual"))
    assert main._sin_sonido(config, diez_sabado) is False
    assert main._sin_sonido(config, datetime(2026, 9, 26, 7)) is True


def test_dormir_findes_mal_escrito_no_toca_nada(config, enviados):
    main.atender(config, _mensaje("/dormir findes pronto"))

    assert "No entiendo" in enviados[0]
    assert database.horas_dormir(config.database_path, database.HORAS_FINDE)[0] is False


def test_cambiar_las_de_diario_recuerda_las_del_finde(config, enviados):
    main.atender(config, _mensaje("/dormir findes no"))
    main.atender(config, _mensaje("/dormir 0-7"))

    assert "Los findes suenan siempre" in enviados[1]
