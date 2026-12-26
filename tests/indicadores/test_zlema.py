"""Tests de /zlema."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import zlema

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_el_precio():
    z = zlema.calcular(_dias([100.0] * 40))

    assert z.valor == pytest.approx(100)
    assert z.cruce is None


def test_subiendo_recto_va_pegada_y_la_normal_se_queda_atras():
    z = zlema.calcular(_dias([1000 + 10 * i for i in range(80)]))

    # Con un retraso de 9 y la normal de 20, que se queda 9,5 días atrás:
    # le falta medio día.
    assert z.ahora - z.valor == pytest.approx(5, rel=1e-3)
    assert z.separado_normal > 5 * z.separado
    assert z.lado == "sube"


def test_al_caer_de_golpe_el_precio_la_cruza():
    z = zlema.calcular(_dias([1000 + 10 * i for i in range(60)] + [1000]))

    assert z.cruce == "baja"
    assert z.separado < 0


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(50)])

    assert zlema.MINIMO == 30
    assert zlema.calcular(dias[: zlema.MINIMO - 1]) is None
    assert zlema.calcular(dias[: zlema.MINIMO]) is not None
    assert zlema.calcular(dias[:25] + dias[26:]) is None
