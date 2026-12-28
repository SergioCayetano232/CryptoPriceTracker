"""Tests de /kdj."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import kdj
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(precios):
    return [Vela(DIA + timedelta(days=i), p, p, p) for i, p in enumerate(precios)]


def test_sin_dias_suficientes():
    assert kdj.calcular(_velas([100.0] * 18)) is None
    assert kdj.calcular(_velas([100.0] * 19)) is not None


def test_quieto_se_queda_en_50():
    r = kdj.calcular(_velas([100.0] * 30))

    assert (r.k, r.d, r.j) == (50, 50, 50)
    assert r.zona == "media"
    assert r.cruce is None


def test_subiendo_la_j_se_pasa_de_100():
    r = kdj.calcular(
        _velas([100.0 + i for i in range(14)] + [113.0 + 0.1 * i for i in range(6)])
    )

    # Cerrando siempre arriba, la K va por delante de la D y la J más aún.
    assert r.k > r.d
    assert r.j == pytest.approx(3 * r.k - 2 * r.d)


def test_cruce_de_oro_abajo_es_fuerte():
    bajada = [200.0 - 3 * i for i in range(30)]
    r = kdj.calcular(_velas(bajada + [bajada[-1] + 20]))

    assert r.cruce == "oro"
    assert r.fuerte
    assert r.ayer_k < r.ayer_d


def test_al_caer_de_golpe_la_j_sale_por_debajo_de_cero():
    # Tras estar quieto, dos días cerrando en el suelo: la K cae más rápido que
    # la D y la J se va por debajo.
    r = kdj.calcular(_velas([100.0] * 20 + [90.0, 80.0]))

    assert r.k == pytest.approx(50 * 4 / 9)
    assert r.j < 0
    assert r.zona == "baja"


def test_cruce_de_la_muerte_arriba():
    subida = [100.0 + 3 * i for i in range(30)]
    r = kdj.calcular(_velas(subida + [subida[-1] - 20]))

    assert r.cruce == "muerte"
    assert r.fuerte
