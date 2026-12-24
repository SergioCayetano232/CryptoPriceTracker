"""Tests de /tsi."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import tsi

DIA = date(2026, 10, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_siempre_subiendo_es_100():
    r = tsi.calcular(_dias([100 + i for i in range(tsi.MINIMO)]))

    assert r.valor == pytest.approx(100)
    assert r.zona == "alta"
    assert r.cruce is None


def test_si_se_da_la_vuelta_cruza_la_señal_hacia_abajo():
    # Sube con algún tropiezo y el último día se hunde: cae por debajo de su señal.
    precios = [100.0]
    for i in range(tsi.MINIMO - 1):
        precios.append(precios[-1] + (-1 if i % 3 == 2 else 2))
    precios.append(precios[-1] - 60)

    r = tsi.calcular(_dias(precios))

    assert r.valor < r.ayer
    assert r.cruce == "baja"


def test_bajando_es_sobreventa():
    r = tsi.calcular(_dias([500 - 3 * i for i in range(60)]))

    assert r.valor == pytest.approx(-100)
    assert r.zona == "baja"


def test_quieta_es_cero():
    assert tsi.calcular(_dias([100] * tsi.MINIMO)).valor == 0


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(60)])

    assert tsi.calcular(dias[: tsi.MINIMO - 1]) is None
    # Con un hueco solo cuenta lo de después.
    assert tsi.calcular(dias[:20] + dias[21:]) is None
    assert tsi.calcular(dias[:-1]) is not None
