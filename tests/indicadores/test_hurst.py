"""Tests de /hurst."""

import math
import random
from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import hurst

DIA = date(2026, 1, 1)


def _dias(cambios):
    """Cierres que salen de ir sumando esos cambios en logaritmos."""
    log, lista = math.log(100), []
    for i, c in enumerate([0.0, *cambios]):
        log += c
        lista.append((DIA + timedelta(days=i), math.exp(log)))
    return lista


def test_al_azar_sale_cerca_de_medio():
    azar = random.Random(7)

    r = hurst.calcular(_dias([azar.gauss(0, 0.03) for _ in range(800)]))

    assert r.h == pytest.approx(0.5, abs=0.05)
    assert r.tipo == "azar"
    assert r.dias == 801


def test_con_rachas_sigue_la_tendencia():
    azar, cambios, antes = random.Random(7), [], 0.0
    for _ in range(800):
        # Cada día se parece al anterior: las subidas tiran de más subidas.
        antes = 0.7 * antes + azar.gauss(0, 0.03)
        cambios.append(antes)

    assert hurst.calcular(_dias(cambios)).tipo == "sigue"


def test_si_cada_dia_deshace_el_anterior_vuelve():
    azar, cambios, antes = random.Random(7), [], 0.0
    for _ in range(800):
        antes = -0.6 * antes + azar.gauss(0, 0.03)
        cambios.append(antes)

    assert hurst.calcular(_dias(cambios)).tipo == "vuelve"


def test_cada_corte():
    assert [hurst.Hurst(h, 90).tipo for h in (0.3, 0.4, 0.5, 0.58, 0.7)] == [
        "vuelve",
        "vuelve",
        "azar",
        "sigue",
        "sigue",
    ]


def test_sin_dias_bastantes_con_hueco_o_quieto():
    assert hurst.calcular(_dias([0.01] * (hurst.MINIMO - 2))) is None
    lista = _dias([0.01, -0.01] * 40)
    hueco = lista[:30] + [(d + timedelta(days=1), p) for d, p in lista[30:]]
    assert hurst.calcular(hueco) is None
    assert hurst.calcular(_dias([0.0] * 80)) is None
