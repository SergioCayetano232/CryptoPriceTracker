"""Tests de /calmar."""

from datetime import date, timedelta

import pytest

from crypto_tracker.inversion.calmar import calcular, interpretar
from crypto_tracker.inversion.sharpe import SharpeError

DIA = date(2026, 9, 1)


def _dias(*precios):
    precios = [precios[0]] * (30 - len(precios)) + list(precios)
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_lo_que_gana_por_punto_de_caida():
    # Cae un 20 % (de 125 a 100) y acaba ganando un 40 %.
    c = calcular(_dias(100, 125, 110, 100, 140))

    assert c.gana == pytest.approx(40)
    assert c.peor == pytest.approx(-20)
    assert c.ratio == pytest.approx(2)
    assert (c.pico, c.valle) == (
        DIA + timedelta(days=26),
        DIA + timedelta(days=28),
    )
    assert c.nota.startswith("bueno")


def test_las_notas():
    assert calcular(_dias(100, 80, 90)).nota.startswith("pierdes")
    assert calcular(_dias(100, 80, 110)).nota.startswith("flojo")
    assert calcular(_dias(100, 90, 200)).nota.startswith("muy bueno")


def test_sin_caidas_o_sin_dias():
    assert calcular(_dias(100, 110, 120)) is None
    assert calcular(_dias(100, 99.99, 100)) is None
    assert calcular(_dias(100, 80, 90)[1:]) is None
    assert calcular([]) is None


def test_interpretar():
    assert interpretar("") == 90
    assert interpretar("180d") == 180
    with pytest.raises(SharpeError, match="/calmar 90d"):
        interpretar("5d")
