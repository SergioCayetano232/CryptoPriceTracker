"""Tests de /caidas."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores.caidas import calcular, interpretar
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 9, 1)


def _dias(*precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_interpretar():
    assert interpretar("btc 10%") == ("bitcoin", 10, None)
    assert interpretar("eth -7,5 90d") == ("ethereum", 7.5, 90 * 24)
    assert interpretar("cartera") == ("cartera", 10, None)
    assert interpretar("") == ("", 10, None)


@pytest.mark.parametrize("mal", ["btc eth", "btc 1%", "btc 95%"])
def test_interpretar_mal(mal):
    with pytest.raises(PeriodoError):
        interpretar(mal)


def test_cada_caida_con_lo_que_tardo():
    # Cae un 20 % y vuelve a los 4 días; luego un 5 %, que no llega; y un 10 %.
    c = calcular(_dias(100, 90, 80, 95, 100, 95, 110, 99, 105), 10)

    assert [(b.pico.day, b.valle.day, b.tardo) for b in c.lista] == [
        (1, 3, 4),
        (7, 8, None),
    ]
    assert [b.hondo for b in c.lista] == [pytest.approx(-20), pytest.approx(-10)]
    assert c.tipico == 4
    assert c.abierta is c.lista[-1]
    assert c.ahora == pytest.approx(-100 * 5 / 110)


def test_un_rebote_sin_volver_al_pico_es_la_misma():
    c = calcular(_dias(100, 80, 95, 75, 101), 10)

    assert len(c.lista) == 1
    assert c.lista[0].hondo == pytest.approx(-25)
    assert c.abierta is None


def test_sin_caidas_y_sin_dias():
    c = calcular(_dias(100, 101, 102), 10)

    assert (c.lista, c.tipico, c.abierta, c.ahora) == ([], None, None, 0)
    assert calcular(_dias(100), 10) is None
    assert calcular([], 10) is None
