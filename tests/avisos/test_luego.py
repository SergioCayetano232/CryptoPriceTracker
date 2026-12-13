"""Tests de /luego, el botón de «En 1 h» de los avisos."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.avisados import Aviso
from crypto_tracker.avisos.luego import (
    Luego,
    LuegoError,
    a_texto,
    de_texto,
    interpretar,
    reciente,
    tocan,
)

AHORA = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)
HORA = timedelta(hours=1)


@pytest.mark.parametrize(
    "argumento, esperado",
    [
        ("btc 1h", (["bitcoin"], HORA)),
        ("btc", (["bitcoin"], HORA)),
        ("btc eth 30m", (["bitcoin", "ethereum"], timedelta(minutes=30))),
        ("btc bitcoin 2h", (["bitcoin"], timedelta(hours=2))),
        ("btc no", (["bitcoin"], None)),
        ("1inch", (["1inch"], HORA)),
        ("1inch 2h", (["1inch"], timedelta(hours=2))),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize(
    "argumento, error",
    [
        ("", "Escríbelo así"),
        ("no", "¿De cuál?"),
        ("btc 8d", "una semana"),
        ("btc 3x", "No entiendo"),
    ],
)
def test_interpretar_mal(argumento, error):
    with pytest.raises(LuegoError, match=error):
        interpretar(argumento)


def test_un_aviso_viejo_no_cuenta():
    assert reciente(Aviso(AHORA - timedelta(minutes=20), 64000.0, True), AHORA)
    assert not reciente(Aviso(AHORA - timedelta(days=3), 64000.0, True), AHORA)
    assert not reciente(None, AHORA)


def test_cambio():
    x = Luego("bitcoin", AHORA + HORA, AHORA, 64000.0)
    assert x.cambio(60800.0) == pytest.approx(-5)


def test_tocan():
    x = Luego("bitcoin", AHORA, AHORA - HORA, 1.0)
    assert tocan([x], AHORA) == [x]
    assert tocan([x], AHORA - timedelta(seconds=1)) == []


def test_guardar_y_leer():
    x = Luego("bitcoin", AHORA + HORA, AHORA, 0.000012)
    assert de_texto("bitcoin", a_texto(x)) == x
    assert de_texto("bitcoin", "roto") is None
