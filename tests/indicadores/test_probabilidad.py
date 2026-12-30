"""Tests de /probabilidad."""

import math
import random
from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores.probabilidad import (
    ProbabilidadError,
    calcular,
    interpretar,
)

DIA = date(2026, 9, 1)


def _vaiven(cuantos=41, paso=0.03):
    """Un día sube un 3 % y al otro lo baja."""
    precios = [100 * math.exp(paso * (i % 2)) for i in range(cuantos)]
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_interpretar():
    assert interpretar("btc 70000 7d") == ("bitcoin", 70000, 7)
    assert interpretar("btc a 70k €") == ("bitcoin", 70000, 30)
    assert interpretar("eth 3.000 2sem") == ("ethereum", 3000, 14)


@pytest.mark.parametrize(
    "mal",
    ["", "btc", "btc nada", "btc 0", "btc 70000 pronto", "btc 70000 5h", "a b c d"],
)
def test_interpretar_mal(mal):
    with pytest.raises(ProbabilidadError):
        interpretar(mal)


def test_cuanto_mas_lejos_mas_dificil_y_con_tiempo_mas_facil():
    cerca = calcular(100, _vaiven(), 105, 30)
    lejos = calcular(100, _vaiven(), 150, 30)

    assert 0 < lejos.toca < cerca.toca < 1
    assert cerca.acaba == cerca.toca / 2
    assert [p for p, _ in cerca.otros] == [7, 90, 365]
    assert [t for _, t in cerca.otros] == sorted(t for _, t in cerca.otros)


def test_igual_de_facil_doblar_que_caer_a_la_mitad():
    sube = calcular(100, _vaiven(), 200, 365)
    baja = calcular(100, _vaiven(), 50, 365)

    assert sube.toca == pytest.approx(baja.toca)
    assert (sube.falta, baja.falta) == (pytest.approx(100), pytest.approx(-50))


def test_cuadra_con_tirarlo_muchas_veces():
    p = calcular(100, _vaiven(), 115, 30)
    azar, tocan, veces, trozos = random.Random(7), 0, 1500, 20
    paso = p.al_dia / 100 / math.sqrt(trozos)
    for _ in range(veces):
        x = 0.0
        for _ in range(30 * trozos):
            x += azar.gauss(0, paso)
            if x >= math.log(1.15):
                tocan += 1
                break

    assert tocan / veces == pytest.approx(p.toca, abs=0.05)


def test_sin_dias_o_sin_moverse():
    assert calcular(100, _vaiven(10), 110, 30) is None
    assert calcular(100, _vaiven(paso=0), 110, 30) is None
