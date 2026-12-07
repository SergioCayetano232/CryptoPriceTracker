"""Tests de /beta."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import beta
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 11, 1)
# Cambios de bitcoin día a día, sin ningún patrón.
BTC = [0.01, -0.02, 0.03, 0.005, -0.01, 0.02, -0.03, 0.015, -0.005, 0.01] * 2


def _serie(cambios, inicio=100.0):
    precios, p = [(DIA, inicio)], inicio
    for i, c in enumerate(cambios, 1):
        p *= 1 + c
        precios.append((DIA + timedelta(days=i), p))
    return precios


def test_la_que_se_mueve_el_doble_tiene_beta_dos():
    r = beta.calcular("solana", _serie([2 * c for c in BTC]), _serie(BTC))

    assert r.beta == pytest.approx(2)
    assert r.correlacion == pytest.approx(1)
    assert r.dias == len(BTC)


def test_la_que_va_al_reves_tiene_beta_negativa():
    r = beta.calcular("rara", _serie([-0.5 * c for c in BTC]), _serie(BTC))

    assert r.beta == pytest.approx(-0.5)
    assert r.correlacion == pytest.approx(-1)


def test_sin_dias_bastantes_o_sin_moverse():
    assert beta.calcular("solana", _serie(BTC[:10]), _serie(BTC[:10])) is None
    assert beta.calcular("tether", _serie([0] * 20), _serie(BTC)) is None


def test_interpretar():
    assert beta.interpretar("sol 30d") == ("solana", 720)
    assert beta.interpretar("") == (None, beta.POR_DEFECTO)
    with pytest.raises(PeriodoError):
        beta.interpretar("btc")
    with pytest.raises(PeriodoError):
        beta.interpretar("sol eth")
