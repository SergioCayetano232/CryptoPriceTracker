"""Tests de /lateral."""

from datetime import date, timedelta
from math import log10

import pytest

from crypto_tracker.indicadores import lateral
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 12, 1)


def _velas(cierres, mecha=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + mecha, c - mecha, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_a_ritmo_es_tendencia():
    # Cada día sube 2 y se mueve 3 contando el salto: 14 * 3 = 42 de recorrido
    # para 2 * 13 + 2 = 28 de ancho.
    r = lateral.calcular(_velas([100 + 2 * i for i in range(15)]))

    assert r.valor == pytest.approx(100 * log10(42 / 28) / log10(14))
    assert r.zona == "tendencia"
    assert r.hacia == "sube"
    assert r.cambio == pytest.approx(28)


def test_de_ida_y_vuelta_va_de_lado():
    r = lateral.calcular(_velas([100, 104] * 7 + [100]))

    assert r.zona == "lado"
    assert r.valor > lateral.LADO


def test_bajando_dice_hacia_abajo():
    assert lateral.calcular(_velas([200 - 2 * i for i in range(15)])).hacia == "baja"


def test_solo_el_ultimo_tramo_sin_huecos():
    velas = _velas([100 + i for i in range(30)])
    sin_un_dia = velas[:20] + velas[21:]

    assert lateral.calcular(sin_un_dia) is None
    assert lateral.calcular(velas[:14]) is None


def test_con_un_precio_al_dia_no_hay():
    assert lateral.calcular(_velas([100 + i for i in range(15)], mecha=0)) is None
