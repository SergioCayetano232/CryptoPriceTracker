"""Tests de /adx."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import adx
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_todos_los_dias_es_tendencia_fuerte_al_alza():
    r = adx.calcular(_velas([100 + 3 * i for i in range(40)]))

    assert r.fuerza == "fuerte"
    assert r.sube
    # Nunca hay bajadas: el -DI se queda en cero y el ADX llega a 100.
    assert r.menos == 0
    assert r.adx == pytest.approx(100)
    assert r.dias == 40


def test_bajando_es_tendencia_a_la_baja():
    r = adx.calcular(_velas([300 - 3 * i for i in range(40)]))

    assert not r.sube
    assert r.fuerza == "fuerte"


def test_arriba_y_abajo_va_de_lado():
    r = adx.calcular(_velas([100 + (3 if i % 2 else -3) for i in range(40)]))

    assert r.fuerza == "lado"
    assert r.adx < adx.LADO


def test_cada_corte():
    def con(valor):
        return adx.Adx(valor, 20, 10, None, 30)

    assert [con(v).fuerza for v in (19, 22, 30, 45)] == [
        "lado",
        "debil",
        "tendencia",
        "fuerte",
    ]
    assert con(30).cambio is None
    assert adx.Adx(30, 20, 10, 25, 30).cambio == 5


def test_sin_dias_bastantes_o_con_un_hueco():
    assert adx.calcular(_velas(range(100, 100 + adx.MINIMO - 1))) is None
    velas = _velas(range(100, 140))
    # Un día sin precio: cuenta solo lo de después, que no llega.
    hueco = velas[:20] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[20:]
    ]
    assert adx.calcular(hueco) is None
