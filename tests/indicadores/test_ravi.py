"""Tests de /ravi."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import ravi

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_no_hay_tendencia():
    r = ravi.calcular(_dias([100.0] * 80))

    assert r.valor == 0
    assert not r.tendencia


def test_subiendo_recto_hay_tendencia_y_va_a_menos():
    r = ravi.calcular(_dias([100.0 + i for i in range(80)]))

    # La de 7 va por 176 y la de 65, por 147: un 19,7 % por encima.
    assert r.corta == pytest.approx(176.0)
    assert r.larga == pytest.approx(147.0)
    assert r.valor == pytest.approx(29 / 147 * 100)
    assert r.lado == "sube"
    assert r.tendencia
    # Lo mismo de subida pesa menos según el precio crece.
    assert r.va == "menos"


def test_cayendo_de_golpe_va_a_mas_hacia_abajo():
    r = ravi.calcular(_dias([100.0] * 70 + [100.0 - 3 * i for i in range(1, 11)]))

    assert r.lado == "baja"
    assert r.va == "mas"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(90)])

    assert ravi.MINIMO == 72
    assert ravi.calcular(dias[: ravi.MINIMO - 1]) is None
    assert ravi.calcular(dias[: ravi.MINIMO]) is not None
    assert ravi.calcular(dias[:80] + dias[81:]) is None
