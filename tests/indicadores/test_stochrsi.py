"""Tests de /stochrsi."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import rsi, stochrsi

DIA = date(2026, 10, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def _sierra(n):
    # Sube 3 y baja 2, una y otra vez: el RSI baila y el estocástico tiene rango.
    precios = [100.0]
    for i in range(n - 1):
        precios.append(precios[-1] + (3 if i % 4 < 2 else -2))
    return precios


def test_en_el_rsi_mas_alto_de_dos_semanas_es_100():
    precios = _sierra(50) + [0.0] * 3
    for i in range(3):
        precios[-3 + i] = precios[-4 + i] + 10

    r = stochrsi.calcular(_dias(precios))

    assert r.k == pytest.approx(100)
    assert r.zona == "alta"
    assert r.rsi == pytest.approx(rsi.calcular(_dias(precios)).valor)


def test_tras_un_hundimiento_esta_abajo_y_cruza():
    precios = _sierra(50)
    precios.append(precios[-1] - 40)

    r = stochrsi.calcular(_dias(precios))

    assert r.k < r.ayer_k
    assert r.zona in ("baja", "media")
    assert 0 <= r.k <= 100 and 0 <= r.d <= 100


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias(_sierra(60))

    assert stochrsi.calcular(dias[: stochrsi.MINIMO - 1]) is None
    assert stochrsi.calcular(dias[: stochrsi.MINIMO]) is not None
    assert stochrsi.calcular(dias[:30] + dias[31:]) is None
