"""Tests de /trix."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import trix

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_subiendo_al_mismo_ritmo_va_hacia_arriba():
    # Un 1 % al día: la media triple acaba subiendo lo mismo.
    r = trix.calcular(_dias([100 * 1.01**i for i in range(80)]))

    assert r.valor == pytest.approx(1, abs=0.01)
    assert r.lado == "sube"
    assert r.cruce is None


def test_bajando_va_hacia_abajo():
    assert trix.calcular(_dias([100 * 0.99**i for i in range(80)])).lado == "baja"


def test_cruza_su_señal_una_vez_al_darse_la_vuelta():
    precios = [100 * 0.99**i for i in range(60)]
    precios += [precios[-1] * 1.02**i for i in range(1, 30)]
    dias = _dias(precios)

    cruces = [trix.calcular(dias[:k]).cruce for k in range(trix.MINIMO, len(dias) + 1)]

    assert [c for c in cruces if c] == ["sube"]


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(80)])

    assert trix.calcular(dias[: trix.MINIMO - 1]) is None
    assert trix.calcular(dias[:60] + dias[61:]) is None
    assert trix.calcular(dias[: trix.MINIMO]) is not None
