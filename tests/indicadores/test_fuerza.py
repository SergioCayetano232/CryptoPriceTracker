"""Tests de /fuerza."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import fuerza
from crypto_tracker.indicadores.mfi import Dia

DIA = date(2026, 11, 1)


def _dias(*cierres_y_volumenes):
    return [
        Dia(DIA + timedelta(days=i), c, c, c, v)
        for i, (c, v) in enumerate(cierres_y_volumenes)
    ]


def test_subiendo_un_uno_al_dia_empuja_un_uno():
    r = fuerza.calcular(_dias(*[(100 * 1.01**i, 5) for i in range(27)]))

    assert r.larga == pytest.approx(1)
    assert r.corta == pytest.approx(1)
    assert r.lectura == "sube"


def test_pesa_mas_el_dia_con_mas_volumen():
    # Sube y baja un 1 % a días alternos, pero las bajadas mueven el triple.
    precios, p = [], 100.0
    for i in range(41):
        precios.append((p, 3 if i % 2 else 1))
        p *= 0.99 if i % 2 == 0 else 1.01

    assert fuerza.calcular(_dias(*precios)).larga < 0


def test_un_tropiezo_en_una_subida_es_un_respiro():
    subida = [(100 * 1.01**i, 5) for i in range(27)]
    ultimo = subida[-1][0]
    dias = _dias(*subida, (ultimo * 0.97, 5), (ultimo * 0.96, 5))

    r = fuerza.calcular(dias)

    assert r.larga > 0 > r.corta
    assert r.lectura == "respiro"


def test_un_tiron_en_una_bajada_es_un_rebote():
    bajada = [(100 * 0.99**i, 5) for i in range(27)]
    ultimo = bajada[-1][0]

    assert fuerza.calcular(_dias(*bajada, (ultimo * 1.05, 5))).lectura == "rebote"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias(*[(100 + i, 1) for i in range(40)])

    assert fuerza.calcular(dias[:26]) is None
    assert fuerza.calcular(dias[:20] + dias[21:]) is None
