"""Tests de /demarker."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import demarker
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(precios):
    return [
        Vela(DIA + timedelta(days=i), p + 1, p - 1, p) for i, p in enumerate(precios)
    ]


def test_sin_dias_suficientes():
    assert demarker.calcular(_velas([100.0] * 15)) is None
    assert demarker.calcular(_velas([100.0] * 16)) is not None


def test_quieto_va_en_medio():
    d = demarker.calcular(_velas([100.0] * 20))

    assert d.valor == 0.5
    assert d.zona == "media"
    assert d.sale is None


def test_solo_subiendo_es_uno():
    d = demarker.calcular(_velas([100.0 + i for i in range(20)]))

    assert d.valor == 1
    assert d.sube == 14
    assert d.baja == 0
    assert d.zona == "alta"


def test_mitad_y_mitad():
    # Sube 2 y baja 1 cada vez: los techos suman 14 y los suelos 7.
    precios = [100.0]
    for i in range(19):
        precios.append(precios[-1] + (2 if i % 2 else -1))

    d = demarker.calcular(_velas(precios))

    assert d.valor == pytest.approx(14 / 21)


def test_sale_de_la_sobreventa():
    bajada = [200.0 - 2 * i for i in range(20)]
    d = demarker.calcular(_velas(bajada + [bajada[-1] + 30]))

    assert d.ayer == 0
    assert d.valor == pytest.approx(30 / (30 + 26))
    assert d.sale == "de_baja"
