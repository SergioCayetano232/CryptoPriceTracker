"""Tests de /vhf."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import vhf

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_en_linea_recta_es_uno():
    v = vhf.calcular(_dias([1000 + 10 * i for i in range(50)]))

    assert v.valor == pytest.approx(1)
    assert v.va == "igual"
    assert v.hacia == "sube"


def test_en_un_vaiven_casi_cero():
    v = vhf.calcular(_dias([100.0, 110.0] * 25))

    # Diez de alto contra 28 idas y vueltas de diez.
    assert v.valor == pytest.approx(10 / 280)


def test_cuando_arranca_una_tendencia_va_a_mas():
    v = vhf.calcular(_dias([100.0, 110.0] * 20 + [110 + 10 * i for i in range(1, 8)]))

    assert v.valor > v.antes
    assert v.va == "mas"


def test_quieto_no_hay_nada():
    v = vhf.calcular(_dias([100.0] * 40))

    assert v.valor == 0
    assert v.va == "igual"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(50)])

    assert vhf.MINIMO == 36
    assert vhf.calcular(dias[: vhf.MINIMO - 1]) is None
    assert vhf.calcular(dias[: vhf.MINIMO]) is not None
    assert vhf.calcular(dias[:20] + dias[21:]) is None
