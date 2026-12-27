"""Tests de /disparidad."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import disparidad

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_cero():
    d = disparidad.calcular(_dias([100.0] * 40))

    assert d.valor == 0
    assert d.zona == "normal"
    assert d.cruce is None


def test_un_tiron_como_ninguno_esta_estirado():
    precios = [100.0 + (1 if i % 2 else -1) for i in range(50)] + [130.0]

    d = disparidad.calcular(_dias(precios))

    # La media: siete días a 101, seis a 99 y el de 130.
    assert d.valor == pytest.approx((130 / ((7 * 101 + 6 * 99 + 130) / 14) - 1) * 100)
    assert d.mas_lejos == 100
    assert d.zona == "arriba"
    assert d.techo == d.valor
    assert d.cruce is None


def test_con_poca_historia_no_dice_estirado():
    d = disparidad.calcular(_dias([100.0] * 15 + [130.0]))

    assert d.mas_lejos == 100
    assert d.zona == "normal"


def test_cruza_su_media_al_caer():
    d = disparidad.calcular(_dias([100.0 + i for i in range(30)] + [100.0]))

    assert d.cruce == "baja"
    assert d.valor < 0


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(30)])

    assert disparidad.MINIMO == 15
    assert disparidad.calcular(dias[: disparidad.MINIMO - 1]) is None
    assert disparidad.calcular(dias[: disparidad.MINIMO]) is not None
    assert disparidad.calcular(dias[:20] + dias[21:]) is None
