"""Tests de /atr."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import atr
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 11, 1)


def _velas(n, alto=105.0, bajo=95.0, cierre=100.0, desde=DIA):
    return [Vela(desde + timedelta(days=i), alto, bajo, cierre) for i in range(n)]


def test_con_dias_iguales_el_atr_es_su_rango():
    r = atr.calcular(_velas(15))

    assert r.atr == pytest.approx(10)
    assert r.porcentaje == pytest.approx(10)
    assert r.stop(2) == pytest.approx(80)
    assert r.antes is None


def test_cuenta_el_salto_desde_el_cierre_de_ayer():
    # Cierra a 100 y al día siguiente se mueve entre 120 y 118: el rango es 20.
    lista = [*_velas(14), Vela(DIA + timedelta(days=14), 120, 118, 119)]

    r = atr.calcular(lista)

    assert r.atr == pytest.approx((13 * 10 + 20) / 14)


def test_suaviza_como_wilder_y_compara_con_hace_dos_semanas():
    lista = _velas(15) + _velas(14, 110, 90, 100, DIA + timedelta(days=15))

    r = atr.calcular(lista)

    assert r.antes == pytest.approx(10)
    esperado = 10.0
    for _ in range(14):
        esperado = (esperado * 13 + 20) / 14
    assert r.atr == pytest.approx(esperado)
    assert r.cambio == pytest.approx((esperado / 10 - 1) * 100)


def test_sin_dias_seguidos_bastantes():
    hueco = _velas(10) + _velas(10, desde=DIA + timedelta(days=12))

    assert atr.calcular(hueco) is None
    assert atr.calcular(_velas(14)) is None
