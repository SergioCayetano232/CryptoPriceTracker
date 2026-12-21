"""Tests de /avisos."""

import pytest

from crypto_tracker.avisos import interruptores
from crypto_tracker.avisos.interruptores import AvisoError
from crypto_tracker.nucleo.config import Config


def _config(**cambios):
    datos = dict(
        telegram_token="t",
        telegram_chat_id="1",
        watchlist=[],
        vs_currency="eur",
        check_interval=330,
        database_path=":memory:",
        history_days=90,
    )
    return Config(**{**datos, **cambios})


def test_interpretar():
    assert interruptores.interpretar("") is None
    assert interruptores.interpretar("RSI sí") == ("rsi", True)
    assert interruptores.interpretar("caída no") == ("caida", False)


@pytest.mark.parametrize("texto", ["pepe si", "rsi", "rsi quizas", "rsi si ya"])
def test_interpretar_mal(texto):
    with pytest.raises(AvisoError):
        interruptores.interpretar(texto)


@pytest.mark.parametrize("clave", interruptores.AVISOS)
def test_encender_y_apagar_cada_uno(clave):
    puesto = interruptores.aplicar(_config(), {clave: True})
    quitado = interruptores.aplicar(puesto, {clave: False})

    assert interruptores.encendido(puesto, clave)
    assert not interruptores.encendido(quitado, clave)


def test_encender_no_pisa_la_cifra_del_env():
    config = _config(brusco_porcentaje=5.0, brusco_minutos=30)

    assert interruptores.aplicar(config, {"brusco": True}) == config


def test_uno_que_ya_no_existe_no_rompe():
    assert interruptores.aplicar(_config(), {"viejo": True}) == _config()


@pytest.mark.parametrize(
    "clave, cambios, dice",
    [
        ("cruce", {}, "HISTORY_DAYS"),
        ("brusco", {"check_interval": 3600}, "CHECK_INTERVAL"),
        ("721", {"vs_currency": "usd"}, "euros"),
    ],
)
def test_los_que_no_saltarian_nunca(clave, cambios, dice):
    with pytest.raises(AvisoError, match=dice):
        interruptores.comprobar(_config(**cambios), clave)


def test_guardando_todo_se_puede_encender_cualquiera():
    for clave in interruptores.AVISOS:
        interruptores.comprobar(_config(history_days=0), clave)


def test_ida_y_vuelta_del_texto():
    cambios = {"rsi": True, "calma": False}

    assert interruptores.de_texto(interruptores.a_texto(cambios)) == cambios
    assert interruptores.de_texto("") == {}
