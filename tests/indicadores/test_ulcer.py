"""Tests de /ulcer."""

import math
from datetime import datetime, timezone

import pytest

from crypto_tracker.indicadores import ulcer
from crypto_tracker.nucleo.periodo import PeriodoError


def test_solo_subiendo_no_duele():
    r = ulcer.calcular([100, 101, 102, 103, 104, 105, 106])

    assert r.indice == 0
    assert r.peor == 0
    assert r.abajo == 0
    assert r.nivel == "tranquila"


def test_cuenta_lo_hondo_y_lo_largo():
    # Cae un 10 % y se queda ahí tres días de siete.
    r = ulcer.calcular([100, 100, 100, 100, 90, 90, 90])

    assert r.indice == pytest.approx(math.sqrt(3 * 100 / 7))
    assert r.peor == pytest.approx(-10)
    assert r.abajo == pytest.approx(3 / 7 * 100)


def test_la_misma_caida_mas_larga_duele_mas():
    corta = ulcer.calcular([100] * 6 + [80] + [100] * 7)
    larga = ulcer.calcular([100] * 6 + [80] * 8)

    assert corta.peor == larga.peor
    assert larga.indice > corta.indice


def test_niveles():
    assert ulcer.calcular([100] * 6 + [60]).nivel == "dura"
    assert ulcer.calcular([100] * 4 + [85] * 3).nivel == "normal"


def test_con_menos_de_una_semana_no_hay():
    assert ulcer.calcular([100] * 6) is None


def test_se_queda_con_el_ultimo_valor_de_cada_dia():
    def a(dia, hora):
        return datetime(2026, 12, dia, hora, tzinfo=timezone.utc).astimezone()

    serie = [(a(1, 9), 100.0), (a(1, 15), 50.0), (a(1, 20), 110.0), (a(2, 12), 99.0)]

    assert ulcer.cierres(serie) == [110.0, 99.0]


def test_interpretar():
    assert ulcer.interpretar("") == ("", 90 * 24)
    assert ulcer.interpretar("cartera 30d") == ("cartera", 30 * 24)
    assert ulcer.interpretar("btc") == ("bitcoin", 90 * 24)
    with pytest.raises(PeriodoError):
        ulcer.interpretar("btc 2d")
    with pytest.raises(PeriodoError):
        ulcer.interpretar("btc eth")
