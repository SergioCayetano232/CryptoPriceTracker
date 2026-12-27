"""Tests de /alma."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import alma

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_el_precio():
    a = alma.calcular(_dias([100.0] * 15))

    assert a.valor == pytest.approx(100.0)
    assert a.cruce is None


def test_subiendo_va_mas_cerca_que_la_simple():
    a = alma.calcular(_dias([100.0 + 10 * i for i in range(20)]))

    assert a.lado == "sube"
    # La simple de 9 días va 4 días por detrás; esta, día y medio.
    assert a.normal == pytest.approx(250.0)
    assert 270 < a.valor < 280
    assert 0 < a.separado < a.separado_normal


def test_al_caer_el_precio_la_cruza_una_vez():
    precios = [100.0] * 12
    cruces = []
    for _ in range(4):
        precios.append(precios[-1] - 5)
        cruces.append(alma.calcular(_dias(precios)).cruce)

    assert cruces == ["baja", None, None, None]


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(30)])

    assert alma.MINIMO == 10
    assert alma.calcular(dias[: alma.MINIMO - 1]) is None
    assert alma.calcular(dias[: alma.MINIMO]) is not None
    assert alma.calcular(dias[:20] + dias[21:]) is None
