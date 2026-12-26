"""Tests de /t3."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import t3

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_los_pesos_suman_uno():
    # Si no, en un precio quieto no daría el precio.
    assert sum(t3.PESOS) == pytest.approx(1)


def test_quieto_es_el_precio():
    m = t3.calcular(_dias([100.0] * 40))

    assert m.valor == pytest.approx(100)
    assert m.lado == "quieta"
    assert m.giro is None


def test_subiendo_recto_va_menos_atras_que_la_normal():
    m = t3.calcular(_dias([1000 + 10 * i for i in range(80)]))

    # Cada una de las tres capas de Tillson se queda 2 · (1 - 0,7) = 0,6 días
    # atrás: 1,8 en total, contra los 2 de la exponencial de 5.
    assert m.ahora - m.valor == pytest.approx(18, rel=1e-3)
    assert m.ahora - m.normal == pytest.approx(20, rel=1e-3)
    assert m.lado == "sube"


def test_cuando_se_da_la_vuelta_gira_una_vez():
    precios = [1000 + 10 * i for i in range(40)]
    giros = []
    for _ in range(10):
        precios.append(precios[-1] - 30)
        giros.append(t3.calcular(_dias(precios)).giro)

    assert giros.count("baja") == 1
    assert "sube" not in giros


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(50)])

    assert t3.MINIMO == 27
    assert t3.calcular(dias[: t3.MINIMO - 1]) is None
    assert t3.calcular(dias[: t3.MINIMO]) is not None
    assert t3.calcular(dias[:30] + dias[31:]) is None
