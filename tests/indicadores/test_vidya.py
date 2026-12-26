"""Tests de /vidya."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import vidya

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_el_precio_y_no_se_mueve():
    v = vidya.calcular(_dias([100.0] * 40))

    assert v.valor == pytest.approx(100)
    assert v.impulso == 0
    assert v.lado == "quieta"
    assert v.cruce is None


def test_subiendo_recto_corre_como_la_normal():
    # Todo subidas: el impulso es 100 y es justo una exponencial.
    v = vidya.calcular(_dias([1000 + 10 * i for i in range(80)]))

    assert v.impulso == pytest.approx(100)
    assert v.valor == pytest.approx(v.normal, rel=1e-3)
    assert v.lado == "sube"


def test_en_un_vaiven_casi_no_se_mueve():
    # Sube y baja lo mismo: en nueve días hay un cambio de más, así que el impulso
    # es de un 11 y casi no se mueve aunque el precio salte diez arriba y abajo.
    v = vidya.calcular(_dias([100.0] * 30 + [110.0, 100.0] * 10))

    assert v.impulso == pytest.approx(100 / 9)
    assert v.valor == pytest.approx(100, abs=2)


def test_al_caer_de_golpe_el_precio_la_cruza():
    v = vidya.calcular(_dias([1000 + 10 * i for i in range(60)] + [1000]))

    assert v.cruce == "baja"
    assert v.separado < 0


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(50)])

    assert vidya.MINIMO == 31
    assert vidya.calcular(dias[: vidya.MINIMO - 1]) is None
    assert vidya.calcular(dias[: vidya.MINIMO]) is not None
    assert vidya.calcular(dias[:30] + dias[31:]) is None
