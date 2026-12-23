"""Tests de /chande."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import chande

DIA = date(2026, 12, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_todo_subidas_es_100():
    r = chande.calcular(_dias([100 + i for i in range(16)]))

    assert r.valor == pytest.approx(100)
    assert (r.suben, r.bajan) == (14, 0)
    assert r.zona == "alta"


def test_cuenta_cuanto_sube_y_no_solo_cuantos_dias():
    # Diez días sube 1 y cuatro baja 5: más días arriba, pero pesa más lo de abajo.
    precios = [100.0]
    for i in range(15):
        precios.append(precios[-1] + (1 if i % 15 < 11 else -5))
    precios = precios[:16]

    r = chande.calcular(_dias(precios))

    assert (r.suben, r.bajan) == (10, 4)
    assert r.valor == pytest.approx((10 - 20) / 30 * 100)
    assert r.zona == "media"


def test_bajando_es_sobreventa_y_sabe_lo_de_ayer():
    r = chande.calcular(_dias([200 - i for i in range(15)] + [190]))

    assert r.ayer == pytest.approx(-100)
    assert r.zona == "baja"
    assert r.valor > r.ayer


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(30)])

    assert chande.calcular(dias[:15]) is None
    assert chande.calcular(dias[:20] + dias[21:]) is None
    assert chande.calcular(_dias([100] * 16)).valor == 0
