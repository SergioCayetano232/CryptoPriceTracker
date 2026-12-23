"""Tests de /hull."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import hull

DIA = date(2026, 11, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_en_una_recta_va_pegada_al_precio():
    # La normal de 20 días va 9,5 días por detrás; la de Hull, dos tercios de día.
    r = hull.calcular(_dias([100 + i for i in range(30)]))

    assert r.media == pytest.approx(129 - 2 / 3)
    assert r.normal == pytest.approx(119.5)
    assert r.lado == "sube"
    assert not r.giro


def test_gira_antes_que_la_normal():
    precios = [100 + 2 * i for i in range(30)] + [158 - 2 * i for i in range(1, 15)]
    dias = _dias(precios)

    giros = [
        k for k in range(hull.MINIMO, len(dias) + 1) if hull.calcular(dias[:k]).giro
    ]

    # Da la vuelta en el día 30 y la media lo ve en pocos días.
    assert len(giros) == 1
    assert giros[0] - 30 <= 4
    assert hull.calcular(dias).lado == "baja"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(40)])

    assert hull.calcular(dias[: hull.MINIMO - 1]) is None
    assert hull.calcular(dias[: hull.MINIMO]) is not None
    assert hull.calcular(dias[:30] + dias[31:]) is None
