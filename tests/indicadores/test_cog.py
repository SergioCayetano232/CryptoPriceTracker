"""Tests de /cog."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import cog

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_cero():
    c = cog.calcular(_dias([100.0] * 20))

    assert c.valor == pytest.approx(0)
    assert c.lado == "quieto"
    assert c.giro is None


def test_subiendo_es_positivo():
    c = cog.calcular(_dias([100.0 + 10 * i for i in range(30)]))

    assert c.valor > 0
    # Con todo subiendo lo mismo, el centro se queda casi quieto y va a menos:
    # cada vez pesa menos lo que sube un día sobre lo que vale.
    assert c.lado == "baja"


def test_al_darse_la_vuelta_gira_una_vez():
    precios = [100.0] * 15 + [100.0 + 10 * i for i in range(1, 8)]
    giros = []
    for _ in range(6):
        precios.append(precios[-1] - 15)
        giros.append(cog.calcular(_dias(precios)).giro)

    assert giros[0] == "baja"
    assert giros.count("baja") == 1
    assert "sube" not in giros


def test_cuenta_los_dias_del_mismo_lado():
    precios = [100.0] * 15 + [100.0 + 10 * i for i in range(1, 5)]

    c = cog.calcular(_dias(precios))

    assert c.lado == "sube"
    assert c.dias == 4


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(30)])

    assert cog.MINIMO == 12
    assert cog.calcular(dias[: cog.MINIMO - 1]) is None
    assert cog.calcular(dias[: cog.MINIMO]) is not None
    assert cog.calcular(dias[:20] + dias[21:]) is None
