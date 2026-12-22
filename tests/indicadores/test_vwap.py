"""Tests de /vwap."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import vwap
from crypto_tracker.indicadores.obv import Dia
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 12, 1)


def _dias(*pares):
    return [Dia(DIA + timedelta(days=i), c, v) for i, (c, v) in enumerate(pares)]


def test_pesa_mas_el_dia_que_mas_se_negocio():
    # Media normal, 105; pero el día de 110 movió el triple.
    dias = _dias(*[(100, 100)] * 6, (110, 300))

    r = vwap.calcular(dias, 104.0)

    assert r.vwap == pytest.approx((600 * 100 + 110 * 300) / 900)
    assert r.dias == 7
    assert r.caro == pytest.approx(300 / 900 * 100)


def test_encima_debajo_y_en_ella():
    dias = _dias(*[(100, 1)] * 7)

    assert vwap.calcular(dias, 103).lado == "encima"
    assert vwap.calcular(dias, 97).lado == "debajo"
    assert vwap.calcular(dias, 100.5).lado == "en_ella"
    assert vwap.calcular(dias, 103).diferencia == pytest.approx(3)


def test_sin_una_semana_con_volumen_no_hay():
    assert vwap.calcular(_dias(*[(100, 1)] * 6), 100) is None


def test_interpretar():
    assert vwap.interpretar("") == ("", 30 * 24)
    assert vwap.interpretar("btc") == ("bitcoin", 30 * 24)
    assert vwap.interpretar("eth 90d") == ("ethereum", 90 * 24)
    assert vwap.interpretar("7d") == ("", 7 * 24)


@pytest.mark.parametrize("argumento", ["btc 3d", "btc eth"])
def test_interpretar_mal(argumento):
    with pytest.raises(PeriodoError):
        vwap.interpretar(argumento)
