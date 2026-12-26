"""Tests de /rwi."""

import math
from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import rwi
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(precios):
    return [Vela(DIA + timedelta(days=i), p, p, p) for i, p in enumerate(precios)]


def test_subiendo_recto_es_tendencia_y_cuanto_mas_lejos_mas():
    r = rwi.calcular(_velas([1000 + 10 * i for i in range(30)]))

    # Diez cada día durante n días contra diez por raíz de n: raíz de n, y lo
    # más lejos que mira es 14.
    assert r.arriba == pytest.approx(math.sqrt(14))
    assert r.abajo == 0
    assert r.dias == 14
    assert r.lectura == "sube"
    assert r.cambio is None


def test_en_un_vaiven_es_azar():
    r = rwi.calcular(_velas([100.0, 110.0] * 15))

    assert max(r.arriba, r.abajo) < 1
    assert r.lectura == "azar"


def test_un_salto_tras_estar_quieto_es_tendencia_desde_hoy():
    r = rwi.calcular(_velas([100.0] * 20 + [130.0]))

    # Con n días, 30 de subida contra un paso medio de 30 / n por raíz de n: gana
    # el más largo, 14.
    assert r.arriba == pytest.approx(math.sqrt(14))
    assert r.dias == 14
    assert r.cambio == "sube"


def test_bajando_es_al_reves():
    r = rwi.calcular(_velas([2000 - 10 * i for i in range(30)]))

    assert r.lectura == "baja"
    assert r.abajo == pytest.approx(math.sqrt(14))


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0 + i for i in range(30)])

    assert rwi.MINIMO == 16
    assert rwi.calcular(velas[: rwi.MINIMO - 1]) is None
    assert rwi.calcular(velas[: rwi.MINIMO]) is not None
    assert rwi.calcular(velas[:20] + velas[21:]) is None
