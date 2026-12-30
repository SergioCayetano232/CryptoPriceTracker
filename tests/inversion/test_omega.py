"""Tests de /omega."""

from datetime import date, timedelta

import pytest

from crypto_tracker.inversion.omega import calcular, interpretar
from crypto_tracker.inversion.sharpe import SharpeError

DIA = date(2026, 9, 1)


def _dias(cambios, valor=1000.0):
    dias = [(DIA, valor)]
    for i, c in enumerate(cambios, 1):
        valor += c
        dias.append((DIA + timedelta(days=i), valor))
    return dias


def test_interpretar():
    assert interpretar("") == 90
    assert interpretar("180d") == 180
    with pytest.raises(SharpeError, match="/omega 90d"):
        interpretar("5d")


def test_lo_que_ganas_por_lo_que_pierdes():
    dias = _dias([30, -20] * 15)
    o = calcular(dias)

    assert (o.gana, o.pierde) == (450, 300)
    assert (o.buenos, o.malos, o.contados) == (15, 15, 30)
    assert o.ratio == pytest.approx(1.5)
    # Lo que sobra es lo que ha ganado de verdad.
    assert o.gana - o.pierde == dias[-1][1] - dias[0][1]


@pytest.mark.parametrize(
    "sube, nota", [(10, "pierdes"), (22, "justo"), (26, "bueno"), (40, "muy bueno")]
)
def test_nota(sube, nota):
    assert calcular(_dias([sube, -20] * 15)).nota.startswith(nota)


def test_sin_dias_o_sin_dias_malos():
    assert calcular(_dias([30, -20] * 14)) is None
    assert calcular(_dias([10] * 40)) is None
    assert calcular(_dias([0] * 40)) is None
    assert calcular([]) is None
