"""Tests de /rmi."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import rmi
from crypto_tracker.indicadores.rsi import _valores

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_sin_dias_suficientes():
    assert rmi.calcular(_dias([100.0] * 19)) is None
    assert rmi.calcular(_dias([100.0] * 20)) is not None


def test_con_momento_uno_es_el_rsi():
    precios = [100.0, 103, 101, 104, 102, 99, 105, 107, 104, 108] * 3

    assert rmi.valores(precios, 1) == pytest.approx(_valores(precios))


def test_quieto_es_50():
    r = rmi.calcular(_dias([100.0] * 30))

    assert r.valor == 50
    assert r.zona == "media"


def test_subiendo_a_tirones_esta_mas_arriba_que_el_rsi():
    # Sube 3 y baja 1: el RSI ve las bajadas, el RMI casi no.
    precios = [100.0]
    for i in range(40):
        precios.append(precios[-1] + (3 if i % 2 == 0 else -1))

    r = rmi.calcular(_dias(precios))

    assert r.valor == 100
    assert r.rsi < r.valor
    assert r.zona == "alta"


def test_sale_de_la_sobreventa():
    bajada = [200.0 - 2 * i for i in range(30)]
    r = rmi.calcular(_dias(bajada + [bajada[-1] + 80]))

    assert r.ayer == 0
    assert r.sale == "de_baja"
    assert r.cambio == pytest.approx((222 / 150 - 1) * 100)
