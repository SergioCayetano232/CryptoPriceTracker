"""Tests de /pgo."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import pgo
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres):
    return [Vela(DIA + timedelta(days=i), c, c, c) for i, c in enumerate(cierres)]


def test_quieto_es_cero():
    p = pgo.calcular(_velas([100.0] * 20))

    assert p.valor == 0
    assert p.zona == "dentro"
    assert p.cruce is None


def test_subiendo_recto_va_seis_dias_y_medio_por_delante():
    # La media de 14 días va 6,5 por detrás y cada día se mueve 10.
    p = pgo.calcular(_velas([100.0 + 10 * i for i in range(30)]))

    assert p.atr == pytest.approx(10.0)
    assert p.valor == pytest.approx(6.5)
    assert p.zona == "arriba"


def test_al_arrancar_sale_por_arriba_una_vez():
    precios = [100.0 if i % 2 else 104.0 for i in range(20)]
    cruces = []
    for _ in range(4):
        precios.append(precios[-1] + 8)
        cruces.append(pgo.calcular(_velas(precios)).cruce)

    assert cruces.count("sale_arriba") == 1
    assert "sale_abajo" not in cruces


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0 + i for i in range(30)])

    assert pgo.MINIMO == 16
    assert pgo.calcular(velas[: pgo.MINIMO - 1]) is None
    assert pgo.calcular(velas[: pgo.MINIMO]) is not None
    assert pgo.calcular(velas[:20] + velas[21:]) is None
