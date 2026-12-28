"""Tests de /pvo."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import pvo
from crypto_tracker.indicadores.obv import Dia

DIA = date(2026, 9, 1)


def _dias(volumenes, precio=100.0):
    return [Dia(DIA + timedelta(days=i), precio, v) for i, v in enumerate(volumenes)]


def test_sin_dias_suficientes():
    assert pvo.MINIMO == 35
    assert pvo.calcular(_dias([100.0] * 34)) is None
    assert pvo.calcular(_dias([100.0] * 35)) is not None


def test_volumen_quieto_es_cero():
    p = pvo.calcular(_dias([500.0] * 40))

    assert p.valor == 0
    assert p.volumen == "igual"
    assert p.cruce is None
    assert p.cambio == 0


def test_volumen_creciendo():
    p = pvo.calcular(_dias([100.0 * 1.05**i for i in range(40)]))

    assert p.valor > pvo.PLANO
    assert p.volumen == "crece"


def test_volumen_apagandose():
    p = pvo.calcular(_dias([1000.0 * 0.95**i for i in range(40)]))

    assert p.volumen == "se_apaga"


def test_un_dia_de_mucho_volumen_cruza_la_senal():
    p = pvo.calcular(_dias([100.0] * 40 + [1000.0]))

    # Las medias: 100 + 900·2/13 y 100 + 900·2/27.
    rapida = 100 + 900 * 2 / 13
    lenta = 100 + 900 * 2 / 27
    assert p.valor == pytest.approx((rapida / lenta - 1) * 100)
    assert p.cruce == "sube"


def test_el_precio_de_dos_semanas():
    lista = [Dia(DIA + timedelta(days=i), 100.0 + i, 100.0) for i in range(40)]

    p = pvo.calcular(lista)

    assert p.cambio == pytest.approx((139 / 125 - 1) * 100)
