"""Tests de /donchian."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import donchian
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_dentro_del_canal_de_los_20_dias_de_antes():
    # Un día viejo muy alto que ya no cuenta, y 20 entre 99 y 111.
    cierres = [500] + [100 + i % 11 for i in range(20)] + [105]

    r = donchian.calcular(_velas(cierres))

    assert (r.techo, r.suelo, r.ahora) == (111, 99, 105)
    assert r.rompe is None
    assert r.posicion == 50.0
    assert r.ancho == pytest.approx(12.12, abs=0.01)


def test_hoy_no_cuenta_para_el_canal_y_por_eso_lo_puede_romper():
    r = donchian.calcular(_velas([100] * 20 + [120]))

    assert r.techo == 101
    assert r.rompe == "arriba"
    assert r.posicion > 100

    assert donchian.calcular(_velas([100] * 20 + [90])).rompe == "abajo"


def test_canal_plano():
    r = donchian.Donchian(100, 100, 100)
    assert r.posicion == 50.0 and r.rompe is None


def test_sin_dias_bastantes_o_con_un_hueco():
    assert donchian.calcular(_velas([100] * 20)) is None
    velas = _velas([100] * 30)
    hueco = velas[:15] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[15:]
    ]
    assert donchian.calcular(hueco) is None
