"""Tests de /awesome."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import awesome
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 10, 1)


def _velas(cierres, ancho=2.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_recto_va_por_encima_de_cero():
    # Sube 1 al día: la media de 5 va 14,5 días por delante de la de 34.
    r = awesome.calcular(_velas([100 + i for i in range(50)]))

    assert r.valor == pytest.approx(14.5)
    assert r.pct == pytest.approx(14.5 / 149 * 100)
    assert r.cruce is None
    # Recto, la barra no crece ni mengua: cuenta como roja.
    assert r.verdes == [False] * awesome.BARRAS


def test_cruza_el_cero_y_cuenta_las_barras_seguidas():
    # Baja 40 días y luego rebota fuerte: al cuarto día de rebote cruza el cero.
    cierres = [200 - i for i in range(40)] + [160 + 8 * i for i in range(1, 5)]
    lista = _velas(cierres)

    r = awesome.calcular(lista)
    ayer = awesome.calcular(lista[:-1])

    assert ayer.valor < 0 < r.valor
    assert r.cruce == "sube"
    assert r.verdes[-1]
    assert r.seguidas == 4


def test_con_pocos_dias_seguidos_no_hay():
    lista = _velas([100 + i for i in range(60)])

    assert awesome.calcular(lista[: awesome.MINIMO - 1]) is None
    assert awesome.calcular(lista[: awesome.MINIMO]) is not None
    assert awesome.calcular(lista[:30] + lista[31:]) is None
