"""Tests de /pmo."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import pmo

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_cero():
    p = pmo.calcular(_dias([100.0] * 70))

    assert p.valor == pytest.approx(0)
    assert p.lado == "cero"
    assert p.cruce is None


def test_subiendo_un_uno_al_dia_tiende_a_diez():
    # Un 1 % cada día, por 10: con tiempo de sobra se queda en 10.
    p = pmo.calcular(_dias([100 * 1.01**i for i in range(300)]))

    assert p.valor == pytest.approx(10, rel=1e-3)
    assert p.lado == "sube"


def test_al_darse_la_vuelta_cruza_la_señal_hacia_abajo():
    precios = [100 * 1.01**i for i in range(80)]
    for _ in range(10):
        precios.append(precios[-1] * 0.97)
        p = pmo.calcular(_dias(precios))
        if p.cruce:
            break

    assert p.cruce == "baja"
    assert p.gira == "baja"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(80)])

    assert pmo.MINIMO == 65
    assert pmo.calcular(dias[: pmo.MINIMO - 1]) is None
    assert pmo.calcular(dias[: pmo.MINIMO]) is not None
    assert pmo.calcular(dias[:30] + dias[31:]) is None
