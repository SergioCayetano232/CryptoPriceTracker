"""Tests de /dpo."""

import math
from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import dpo

DIA = date(2026, 8, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_saca_el_ciclo_aunque_haya_tendencia():
    # Una ola de 15 días encima de una subida: la subida no tiene que despistarle.
    precios = [100 + i * 0.5 + 5 * math.sin(2 * math.pi * i / 15) for i in range(90)]

    r = dpo.calcular(_dias(precios))

    assert r.ciclo == pytest.approx(15, abs=0.5)
    assert r.ciclos >= 4
    assert r.dia == DIA + timedelta(days=89 - dpo.RETRASO)
    assert 0 <= r.desde_arranque < 30
    assert r.proximo == pytest.approx(r.ciclo - r.desde_arranque)


def test_sin_olas_no_hay_ciclo():
    r = dpo.calcular(_dias([100 + i for i in range(50)]))

    assert r.ciclo is None
    assert r.proximo is None
    # En una recta cada día está justo en la media de su alrededor.
    assert r.valor == pytest.approx(0, abs=1e-9)


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(60)])

    assert dpo.calcular(dias[: dpo.MINIMO - 1]) is None
    assert dpo.calcular(dias[: dpo.MINIMO]) is not None
    assert dpo.calcular(dias[:30] + dias[31:]) is None
