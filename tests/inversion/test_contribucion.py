"""Tests de /contribucion."""

from datetime import datetime, timedelta

import pytest

from crypto_tracker.inversion.cartera import Valor
from crypto_tracker.inversion.contribucion import (
    calcular,
    interpretar_sin,
    sin_ella,
)
from crypto_tracker.nucleo.periodo import PeriodoError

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


VALORES = [Valor("bitcoin", 1100, 1000), Valor("solana", 900, 1000)]


def test_sin_la_que_resta():
    s = sin_ella(
        _serie({"bitcoin": 1000, "solana": 1000}, {"bitcoin": 1100, "solana": 900}),
        "solana",
        VALORES,
        lambda serie: serie[-1][1],
    )

    assert s.con == pytest.approx(0)
    assert s.sin == pytest.approx(10)
    assert s.aporta == pytest.approx(-10)
    # Le llega la serie de cada una: la entera y la de sin ella.
    assert (s.mueve_con, s.mueve_sin) == (2000, 1100)
    assert s.compra == pytest.approx((0, 10))


def test_sin_saber_lo_que_costo_una_no_hay_desde_que_compraste():
    serie = _serie({"bitcoin": 1, "solana": 1}, {"bitcoin": 2, "solana": 1})
    valores = [Valor("bitcoin", 2, None), Valor("solana", 1, 1)]

    assert sin_ella(serie, "solana", valores, lambda s: None).compra is None


def test_sin_nada_con_que_comparar():
    una = _serie({"bitcoin": 1000}, {"bitcoin": 1100})

    assert sin_ella(una, "bitcoin", VALORES, lambda s: None) is None
    assert sin_ella(una[:1], "solana", VALORES, lambda s: None) is None
    assert sin_ella([], "solana", VALORES, lambda s: None) is None


def test_interpretar_sin():
    assert interpretar_sin("") == (None, 720)
    assert interpretar_sin("sol") == ("solana", 720)
    assert interpretar_sin("7d") == (None, 168)
    assert interpretar_sin("sol 7d") == ("solana", 168)
    with pytest.raises(PeriodoError, match="/sin sol"):
        interpretar_sin("sol eth 7d")
