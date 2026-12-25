"""Tests de /pvt."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import pvt
from crypto_tracker.indicadores.obv import Dia

DIA = date(2026, 10, 1)


def _dias(precios, volumen=lambda i: 100.0):
    return [Dia(DIA + timedelta(days=i), p, volumen(i)) for i, p in enumerate(precios)]


def _sube_y_baja(n=31):
    """Sube un 3 % y baja un 1 %, día sí y día no."""
    precios, p = [], 100.0
    for i in range(n):
        p *= 1.03 if i % 2 else 0.99
        precios.append(p)
    return precios


def test_con_el_mismo_volumen_cada_dia_sigue_al_precio():
    p = pvt.calcular(_dias(_sube_y_baja()))

    # Sin pesar nada, es la suma de lo que cambia cada día.
    assert p.pesado == pytest.approx(15 * 3 - 15 * 1, rel=1e-6)
    assert p.lectura == "igual"
    assert len(p.serie) == 31


def test_sube_con_volumen_en_las_subidas():
    p = pvt.calcular(_dias(_sube_y_baja(), lambda i: 300.0 if i % 2 else 50.0))

    assert p.cambio > 0
    assert p.lectura == "acompaña"


def test_sube_pero_el_volumen_va_en_las_bajadas():
    p = pvt.calcular(_dias(_sube_y_baja(), lambda i: 50.0 if i % 2 else 300.0))

    assert p.lectura == "sin_fuerza"


def test_baja_pero_se_compra():
    precios, x = [], 100.0
    for i in range(31):
        x *= 1.02 if i % 2 else 0.97
        precios.append(x)

    p = pvt.calcular(_dias(precios, lambda i: 300.0 if i % 2 else 50.0))

    assert p.cambio < 0
    assert p.lectura == "aguanta"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(40)])

    assert pvt.calcular(dias[:30]) is None
    assert pvt.calcular(dias[:31]) is not None
    assert pvt.calcular(dias[:20] + dias[21:32]) is None
