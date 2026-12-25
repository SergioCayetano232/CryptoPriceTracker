"""Tests de /eom."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import eom
from crypto_tracker.indicadores.mfi import Dia

DIA = date(2026, 10, 1)


def _dias(precios, volumen=lambda i: 100.0):
    # Cada día va de un 1 % por debajo a un 1 % por encima del cierre.
    return [
        Dia(DIA + timedelta(days=i), p * 1.01, p * 0.99, p, volumen(i))
        for i, p in enumerate(precios)
    ]


def test_subiendo_con_el_volumen_de_siempre():
    e = eom.calcular(_dias([100 * 1.01**i for i in range(20)]))

    # Un 1 % cada día, en un día de un 2 % de ancho y con el volumen normal.
    assert e.valor == pytest.approx(2, rel=1e-3)
    assert e.lado == "sube"
    assert e.soltura == "normal"
    assert e.cruce is None


def test_lo_mismo_con_poco_volumen_es_mas_facil():
    precios = [100 * 1.01**i for i in range(30)]
    # Los últimos días sube igual pero con la mitad de volumen.
    e = eom.calcular(_dias(precios, lambda i: 50.0 if i >= 20 else 100.0))

    assert e.soltura == "facil"
    assert e.valor > e.ayer


def test_cruza_el_cero_al_darse_la_vuelta():
    precios = [100 * 0.99**i for i in range(20)] + [100 * 0.99**19 * 1.5]

    e = eom.calcular(_dias(precios))

    assert e.cruce == "sube"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(20)])

    assert eom.calcular(dias[: eom.MINIMO - 1]) is None
    assert eom.calcular(dias[: eom.MINIMO]) is not None
    assert eom.calcular(dias[:8] + dias[9:]) is None
