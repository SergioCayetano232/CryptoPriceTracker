"""Tests de /acelerador."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import acelerador
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(precios):
    return [Vela(DIA + timedelta(days=i), p, p, p) for i, p in enumerate(precios)]


def test_subiendo_recto_no_acelera():
    a = acelerador.calcular(_velas([1000 + 10 * i for i in range(60)]))

    # El awesome se queda fijo, así que su media también: no hay aceleración.
    assert a.valor == 0
    assert a.senal is None
    assert a.cruce is None


def test_cuando_empieza_a_subir_mas_deprisa_acelera():
    precios = [1000.0] * 45 + [1000 + 5 * i * i for i in range(1, 8)]

    a = acelerador.calcular(_velas(precios))

    assert a.valor > 0
    assert a.verdes[-3:] == [True, True, True]
    # Dos verdes por encima de cero ya le valían a Williams.
    assert a.senal == "sube"
    assert a.pct == pytest.approx(a.valor / precios[-1] * 100)


def test_cuando_frena_la_subida_salen_rojas():
    precios = [1000.0] * 45 + [1000 + 5 * i * i for i in range(1, 8)]
    precios += [precios[-1]] * 4

    a = acelerador.calcular(_velas(precios))

    assert not a.verdes[-1]
    assert a.seguidas >= 2


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0 + (i % 5) for i in range(60)])

    assert acelerador.MINIMO == 39
    assert acelerador.calcular(velas[: acelerador.MINIMO - 1]) is None
    assert acelerador.calcular(velas[: acelerador.MINIMO]) is not None
    assert acelerador.calcular(velas[:40] + velas[41:]) is None
