"""Tests de /gratis."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.hacienda.impuestos import cuota
from crypto_tracker.inversion.gratis import (
    calcular,
    con_impuestos,
    metido,
    ordenar,
)
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.nucleo.config import Posicion

DIA = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _mov(id, tipo, cantidad, coste, antes=None):
    posicion = Posicion("bitcoin", *antes) if antes else None
    cuando = DIA + timedelta(days=id)
    return Movimiento(id, "bitcoin", tipo, cantidad, coste, posicion, cuando)


def _pos(cantidad, invertido):
    return Posicion("bitcoin", cantidad, invertido)


def test_al_doble_se_vende_la_mitad():
    g = calcular(_pos(0.02, 1000), 100_000)

    assert g.llega and not g.ya
    assert (g.vender, g.parte) == (0.01, 50)


def test_si_pierdes_dice_a_que_precio():
    g = calcular(_pos(0.02, 1000), 40_000)

    assert not g.llega
    assert g.objetivo == 50_000
    assert g.falta == pytest.approx(25)


def test_lo_que_ya_sacaste_cuenta():
    historia = [
        _mov(1, "compra", 0.02, 1000),
        _mov(2, "venta", 0.005, 400, (0.02, 1000)),
    ]
    # La posición diría 750, pero de los 1000 ya han vuelto 400.
    posicion = _pos(0.015, 750)

    assert metido(posicion, historia) == 600
    assert calcular(posicion, 80_000, historia).vender == 0.0075


def test_vendida_la_parte_justa_ya_es_gratis():
    historia = [
        _mov(1, "compra", 0.02, 1000),
        _mov(2, "venta", 0.01, 1000, (0.02, 1000)),
    ]
    g = calcular(_pos(0.01, 500), 100_000, historia)

    assert g.ya and g.llega
    assert (g.vender, g.parte) == (0, 0)


def test_si_la_vendiste_toda_y_volviste_se_empieza_de_cero():
    historia = [
        _mov(1, "compra", 0.02, 1000),
        _mov(2, "venta", 0.02, 5000, (0.02, 1000)),
        _mov(3, "compra", 0.01, 700),
    ]
    assert metido(_pos(0.01, 700), historia) == 700


def test_lo_del_env_y_las_recompensas():
    historia = [
        _mov(1, "compra", 0.01, 700, (0.02, 1000)),
        _mov(2, "recompensa", 0.001, 80, (0.03, 1700)),
    ]
    # Una recompensa no la pagaste tú.
    assert metido(_pos(0.031, 1780), historia) == 1700
    assert metido(_pos(0.02, 1000), []) == 1000


def test_sin_saber_lo_que_costo():
    assert calcular(_pos(0.02, None), 50_000) is None
    sin_precio = [_mov(1, "compra", 0.02, 1000), _mov(2, "venta", 0.01, None, (1, 1))]
    assert metido(_pos(0.01, 500), sin_precio) is None
    del_env = [_mov(1, "compra", 0.01, 700, (0.02, None))]
    assert metido(_pos(0.03, None), del_env) is None


def test_con_hacienda_se_vende_un_poco_mas():
    posicion = _pos(0.02, 1000)
    g = con_impuestos(calcular(posicion, 100_000), posicion, [], 0)

    # Vendes la mitad: ganas 500, al 19 %.
    assert g.hacienda == pytest.approx(95)
    assert g.con_hacienda > g.vender
    cobrado = g.con_hacienda * 100_000
    ganado = cobrado - g.con_hacienda * 50_000
    assert cobrado - cuota(ganado) == pytest.approx(1000, abs=0.01)


def test_hacienda_cuando_no_toca_nada():
    posicion = _pos(0.02, 1000)
    # Las pérdidas que ya llevas se comen la ganancia.
    g = con_impuestos(calcular(posicion, 100_000), posicion, [], -5000)

    assert g.hacienda == 0
    assert g.con_hacienda is None


def test_si_ni_vendiendola_toda_da_para_hacienda():
    posicion = _pos(0.02, 1000)
    # Vale lo justo: hay ganancia en lo primero que sale, pero no sobra nada.
    historia = [
        _mov(1, "compra", 0.01, 100),
        _mov(2, "compra", 0.01, 900, (0.01, 100)),
    ]
    g = con_impuestos(calcular(posicion, 50_000, historia), posicion, historia, 5000)

    assert g.vender == 0.02
    assert g.con_hacienda is None


def test_ordenar():
    casi, mitad, lejos = (
        calcular(_pos(1, invertido), 100) for invertido in (90, 50, 300)
    )
    assert ordenar([lejos, casi, mitad]) == [mitad, casi, lejos]
