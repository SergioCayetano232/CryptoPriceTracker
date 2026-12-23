"""Tests de /kst."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import kst

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_subiendo_un_uno_al_dia_suma_los_cuatro_tramos():
    r = kst.calcular(_dias([100 * 1.01**i for i in range(70)]))

    # Cada tramo es lo que sube en sus días, por su peso.
    esperado = sum(p * (1.01**d - 1) * 100 for d, _, p in kst.TRAMOS)
    assert r.valor == pytest.approx(esperado)
    assert r.señal == pytest.approx(esperado)
    assert r.lado == "sube"
    assert r.cruce is None


def test_bajando_va_hacia_abajo():
    assert kst.calcular(_dias([100 * 0.99**i for i in range(70)])).lado == "baja"


def test_cruza_su_señal_al_darse_la_vuelta():
    # La bajada va a más: si fuera siempre al mismo ritmo, el KST y su señal
    # valdrían lo mismo y los decimales se inventarían cruces.
    precios = [100 * 0.99 ** (i + i * i / 100) for i in range(60)]
    precios += [precios[-1] * 1.02**i for i in range(1, 30)]
    dias = _dias(precios)

    cruces = [kst.calcular(dias[:k]).cruce for k in range(kst.MINIMO, len(dias) + 1)]

    assert [c for c in cruces if c] == ["sube"]


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(80)])

    assert kst.MINIMO == 54
    assert kst.calcular(dias[: kst.MINIMO - 1]) is None
    assert kst.calcular(dias[: kst.MINIMO]) is not None
    assert kst.calcular(dias[:60] + dias[61:]) is None
