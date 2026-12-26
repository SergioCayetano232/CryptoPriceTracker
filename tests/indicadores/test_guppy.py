"""Tests de /guppy."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import guppy

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_van_todas_juntas():
    g = guppy.calcular(_dias([100.0] * 70))

    assert g.lado == "cruzadas"
    assert g.hueco == pytest.approx(0)
    assert g.ancho_lentas == pytest.approx(0)
    assert g.cruce is None


def test_subiendo_las_rapidas_van_encima_y_se_separan():
    g = guppy.calcular(_dias([1000 + 10 * i for i in range(80)]))

    assert g.lado == "sube"
    assert g.hueco > 0
    # Cada una se queda atrás lo mismo cada día: el hueco ya no crece.
    assert g.hueco == pytest.approx(g.hueco_ayer, rel=0.05)
    # Las rápidas, de más arriba a más abajo.
    assert g.rapidas == sorted(g.rapidas, reverse=True)


def test_bajando_es_al_reves():
    g = guppy.calcular(_dias([2000 - 10 * i for i in range(80)]))

    assert g.lado == "baja"
    assert g.hueco < 0


def test_al_darse_la_vuelta_se_despegan_hacia_abajo():
    # Quieto y luego cae: el día que la última rápida pasa por debajo, cruce.
    precios = [100.0] * 70
    cruces = []
    for _ in range(20):
        precios.append(precios[-1] * 0.97)
        g = guppy.calcular(_dias(precios))
        cruces.append(g.cruce)

    assert cruces.count("baja") == 1
    assert "sube" not in cruces


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(80)])

    assert guppy.MINIMO == 61
    assert guppy.calcular(dias[: guppy.MINIMO - 1]) is None
    assert guppy.calcular(dias[: guppy.MINIMO]) is not None
    assert guppy.calcular(dias[:30] + dias[31:]) is None
