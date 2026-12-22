"""Tests de /kelly."""

from datetime import datetime, timezone

import pytest

from crypto_tracker.inversion import kelly
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.nucleo.config import Posicion

AHORA = datetime(2026, 12, 1, tzinfo=timezone.utc)


def _venta(cobrado, costo=100.0):
    # Lo vende entero: lo que costó es lo invertido.
    return Movimiento(
        1, "bitcoin", "venta", 1, cobrado, Posicion("bitcoin", 1, costo), AHORA
    )


def test_la_cuenta_de_siempre():
    # 3 de 5 ganan un 20 % de media y 2 pierden un 10 %: 0,6 - 0,4 / 2 = 40 %.
    ventas = [_venta(c) for c in (115, 125, 120, 90, 90)]

    k = kelly.calcular(ventas)

    assert (k.ganadas, k.perdidas) == (3, 2)
    assert k.acierto == pytest.approx(60)
    assert (k.media_gana, k.media_pierde) == (pytest.approx(20), pytest.approx(10))
    assert k.fraccion == pytest.approx(40)
    assert k.mitad == pytest.approx(20)


def test_si_pierdes_mas_de_lo_que_ganas_no_metas_nada():
    k = kelly.calcular([_venta(c) for c in (105, 105, 80, 80, 80)])

    assert k.fraccion < 0
    assert k.mitad == 0


def test_sin_ninguna_ganada():
    k = kelly.calcular([_venta(90)] * 5)

    assert k.fraccion == -100
    assert k.mitad == 0


def test_sin_perder_nunca_no_hay_cuenta():
    k = kelly.calcular([_venta(110)] * 5)

    assert k.fraccion is None
    assert k.mitad is None


def test_cuentan_solo_las_que_dicen_lo_que_costaron():
    sin_coste = Movimiento(1, "bitcoin", "venta", 1, 150, Posicion("bitcoin", 1), AHORA)
    sin_cobro = _venta(None)
    empate = _venta(100)
    ventas = [_venta(110)] * 4 + [sin_coste, sin_cobro, empate]

    assert kelly.calcular(ventas) is None
    assert kelly.calcular(ventas + [_venta(90)]).ganadas == 4
