"""Tests de /asimetria."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores.asimetria import calcular, interpretar
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 9, 1)


def _dias(cambios):
    dias, precio = [(DIA, 100.0)], 100.0
    for i, c in enumerate(cambios, 1):
        precio *= 1 + c / 100
        dias.append((DIA + timedelta(days=i), precio))
    return dias


def test_interpretar():
    assert interpretar("btc") == ("bitcoin", 90 * 24)
    assert interpretar("eth 60d") == ("ethereum", 60 * 24)
    assert interpretar("") == ("", 90 * 24)


@pytest.mark.parametrize("mal", ["btc eth", "btc 7d", "btc 30d"])
def test_interpretar_mal(mal):
    with pytest.raises(PeriodoError):
        interpretar(mal)


def test_sube_poco_a_poco_y_baja_de_golpe():
    a = calcular(_dias([1] * 27 + [-8, -10, -12]))

    assert a.lado == "sustos"
    assert (a.cuantos, a.contados) == (3, 30)
    assert a.susto == pytest.approx(-10)
    assert a.alegria == pytest.approx(1)
    assert a.diferencia == pytest.approx(900)
    assert a.peor == (DIA + timedelta(days=30), pytest.approx(-12))


def test_al_reves():
    a = calcular(_dias([-1] * 27 + [8, 10, 12]))

    assert a.lado == "alegrias"
    assert a.mejor[1] == pytest.approx(12)


def test_parecidos_es_igual():
    assert calcular(_dias([2, -2] * 15)).lado == "igual"
    # Un 10 % justo de diferencia, también.
    assert calcular(_dias([2, -2.2] * 15)).lado == "igual"
    assert calcular(_dias([2, -2.3] * 15)).lado == "sustos"


def test_sin_dias_o_de_un_solo_color():
    assert calcular(_dias([2, -2] * 14)) is None
    assert calcular(_dias([1] * 40)) is None
    assert calcular(_dias([0] * 40)) is None
    # Con huecos no hay cambios de un día.
    assert calcular(_dias([2, -2] * 40)[::2]) is None
