"""Tests de /despues."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores.despues import calcular, interpretar
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 9, 1)


def _dias(*precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_interpretar():
    assert interpretar("btc -5%") == ("bitcoin", -5, None)
    assert interpretar("btc +8% 90d") == ("bitcoin", 8, 90 * 24)
    assert interpretar("eth 2,5") == ("ethereum", -2.5, None)
    assert interpretar("30d") == ("", -5, 30 * 24)
    assert interpretar("") == ("", -5, None)


@pytest.mark.parametrize("mal", ["btc eth", "btc 0%", "btc -80%"])
def test_interpretar_mal(mal):
    with pytest.raises(PeriodoError):
        interpretar(mal)


def test_lo_que_hace_despues_de_caer():
    # Dos caídas del 10 %: tras la primera sube un 10 % y tras la segunda un 20 %.
    d = calcular(_dias(100, 100, 90, 99, 99, 99, 89.1, 106.92, 106.92), -5)

    assert d.veces == 2
    assert d.ultima == (DIA + timedelta(days=6), pytest.approx(-10))
    al_dia = d.plazos[0]
    assert (al_dia.dias, al_dia.veces, al_dia.suben) == (1, 2, 2)
    assert al_dia.tipico == pytest.approx(15)
    assert al_dia.normal == 0
    # A los 3 días solo se sabe de la primera, y a los 7 de ninguna.
    assert [(p.dias, p.veces) for p in d.plazos] == [(1, 2), (3, 1)]


def test_tambien_subiendo():
    d = calcular(_dias(100, 110, 99, 99, 99), 10)

    assert d.veces == 1
    assert d.plazos[0].tipico == pytest.approx(-10)
    assert d.plazos[0].suben == 0


def test_la_caida_justa_cuenta():
    assert calcular(_dias(100, 95, 95), -5).veces == 1
    assert calcular(_dias(100, 96, 96), -5) is None


def test_un_hueco_no_es_una_caida():
    dias = [(DIA, 100.0), (DIA + timedelta(days=5), 50.0)]

    assert calcular(dias, -5) is None
    assert calcular([], -5) is None


def test_si_fue_ayer_aun_no_hay_despues():
    assert calcular(_dias(100, 100, 90), -5).plazos == []
