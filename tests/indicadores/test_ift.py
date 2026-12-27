"""Tests de /ift."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import ift

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_cero():
    i = ift.calcular(_dias([100.0] * 20))

    assert i.valor == pytest.approx(0)
    assert i.zona == "media"


def test_subiendo_se_pega_a_uno():
    i = ift.calcular(_dias([100.0 + i for i in range(20)]))

    assert i.rsi == 100
    assert i.valor == pytest.approx(1, abs=1e-3)
    assert i.zona == "alta"


def test_al_darse_la_vuelta_da_venta_una_vez():
    precios = [100.0 + 2 * i for i in range(20)]
    señales = []
    for _ in range(6):
        precios.append(precios[-1] - 3)
        señales.append(ift.calcular(_dias(precios)).señal)

    assert señales.count("venta") == 1
    assert "compra" not in señales


def test_al_rebotar_da_compra():
    precios = [200.0 - 2 * i for i in range(20)]
    señales = []
    for _ in range(6):
        precios.append(precios[-1] + 3)
        señales.append(ift.calcular(_dias(precios)).señal)

    assert señales.count("compra") == 1


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(30)])

    assert ift.MINIMO == 15
    assert ift.calcular(dias[: ift.MINIMO - 1]) is None
    assert ift.calcular(dias[: ift.MINIMO]) is not None
    assert ift.calcular(dias[:20] + dias[21:]) is None
