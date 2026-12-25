"""Tests de /tema."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import tema

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_el_precio():
    t = tema.calcular(_dias([100.0] * 60))

    assert t.valor == pytest.approx(100)
    assert t.cruce is None


def test_subiendo_recto_va_pegada_y_la_normal_se_queda_atras():
    # En línea recta la triple no se retrasa nada; la normal, unos días.
    t = tema.calcular(_dias([1000 + 10 * i for i in range(80)]))

    assert t.valor == pytest.approx(t.ahora, rel=1e-6)
    assert t.separado_normal > 0.5
    assert t.lado == "sube"


def test_al_caer_de_golpe_el_precio_la_cruza():
    precios = [1000 + 10 * i for i in range(70)] + [1000]

    t = tema.calcular(_dias(precios))

    assert t.cruce == "baja"
    assert t.separado < 0


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(70)])

    assert tema.MINIMO == 59
    assert tema.calcular(dias[: tema.MINIMO - 1]) is None
    assert tema.calcular(dias[: tema.MINIMO]) is not None
    assert tema.calcular(dias[:30] + dias[31:]) is None
