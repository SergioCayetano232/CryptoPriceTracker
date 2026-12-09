"""Tests de /contribucion."""

from datetime import datetime, timedelta

import pytest

from crypto_tracker.inversion.contribucion import calcular

INICIO = datetime(2026, 11, 1, 12)


def _serie(*puntos):
    return [(INICIO + timedelta(days=i), p) for i, p in enumerate(puntos)]


def test_los_puntos_suman_lo_que_se_mueve_la_cartera():
    c = calcular(
        _serie(
            {"bitcoin": 6000, "solana": 1000, "ethereum": 1000},
            {"bitcoin": 6100, "solana": 1500, "ethereum": 800},
        )
    )

    assert c.desde == INICIO
    assert c.cambio == 400
    assert c.porcentaje == 5
    assert [p.coin_id for p in c.partes] == ["solana", "bitcoin", "ethereum"]
    assert sum(c.puntos(p) for p in c.partes) == pytest.approx(5)
    assert c.puntos(c.partes[0]) == 6.25


def test_la_que_manda_va_hacia_donde_va_la_cartera():
    c = calcular(
        _serie({"bitcoin": 1000, "solana": 1000}, {"bitcoin": 700, "solana": 1100})
    )

    assert [p.coin_id for p in c.partes] == ["bitcoin", "solana"]
    parte, cuanto = c.manda
    assert parte.coin_id == "bitcoin"
    # Pierde 300 de los 200 que pierde la cartera: más que toda ella
    assert cuanto == 150


def test_sin_moverse_o_sin_datos():
    quieta = calcular(_serie({"bitcoin": 1000}, {"bitcoin": 1000}))
    assert quieta.manda is None
    assert calcular(_serie({"bitcoin": 1000})) is None
    assert calcular(_serie({"bitcoin": 0}, {"bitcoin": 10})) is None


def test_dos_consultas_seguidas_no_valen():
    serie = [
        (INICIO, {"bitcoin": 1000}),
        (INICIO + timedelta(minutes=5), {"bitcoin": 1001}),
    ]

    assert calcular(serie) is None
