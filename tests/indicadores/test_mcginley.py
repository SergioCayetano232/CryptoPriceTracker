"""Tests de /mcginley."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import mcginley

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_se_queda_en_el_precio():
    m = mcginley.calcular(_dias([100.0] * 40))

    assert m.valor == pytest.approx(100)
    assert m.rumbo == "quieta"
    assert m.separado == pytest.approx(0)
    assert m.cruce is None


def test_subiendo_va_por_debajo_del_precio():
    m = mcginley.calcular(_dias([100 * 1.01**i for i in range(50)]))

    assert m.rumbo == "sube"
    assert m.separado > 0


def test_al_caer_de_golpe_el_precio_la_cruza():
    precios = [100 * 1.01**i for i in range(45)] + [100 * 1.01**44 * 0.75]

    m = mcginley.calcular(_dias(precios))

    assert m.cruce == "baja"
    assert m.separado < 0


def test_baja_mas_deprisa_de_lo_que_sube():
    # Tras un salto, persigue antes una caída que una subida del mismo tamaño.
    base = [100.0] * 40
    arriba = mcginley.calcular(_dias(base + [120.0] * 5))
    abajo = mcginley.calcular(_dias(base + [80.0] * 5))

    assert (100 - abajo.valor) > (arriba.valor - 100)


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(50)])

    assert mcginley.calcular(dias[: mcginley.MINIMO - 1]) is None
    assert mcginley.calcular(dias[: mcginley.MINIMO]) is not None
    assert mcginley.calcular(dias[:30] + dias[31:]) is None
