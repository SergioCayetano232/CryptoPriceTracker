"""Tests de /pivotes."""

from datetime import date

import pytest

from crypto_tracker.indicadores import pivotes
from crypto_tracker.indicadores.estocastico import Vela

HOY = date(2026, 12, 9)
AYER = date(2026, 12, 8)


def test_los_niveles_de_siempre():
    # Ayer de 90 a 110 y cerró en 100: el pivote es 100
    r = pivotes.calcular([Vela(AYER, 110, 90, 100)], 104, HOY)

    assert r.p == pytest.approx(100)
    assert (r.r1, r.r2, r.r3) == pytest.approx((110, 120, 130))
    assert (r.s1, r.s2, r.s3) == pytest.approx((90, 80, 70))
    assert r.ayer == AYER
    assert [n for n, _ in r.niveles] == ["R3", "R2", "R1", "P", "S1", "S2", "S3"]


def test_entre_que_niveles_esta():
    velas = [Vela(AYER, 110, 90, 100)]

    assert pivotes.calcular(velas, 104, HOY).entre == ("R1", "P")
    assert pivotes.calcular(velas, 140, HOY).entre == (None, "R3")
    assert pivotes.calcular(velas, 60, HOY).entre == ("S3", None)


def test_sin_ayer_o_sin_moverse():
    assert pivotes.calcular([Vela(date(2026, 12, 7), 110, 90, 100)], 100, HOY) is None
    assert pivotes.calcular([Vela(AYER, 100, 100, 100)], 100, HOY) is None
