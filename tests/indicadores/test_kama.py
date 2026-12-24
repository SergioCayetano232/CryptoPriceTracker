"""Tests de /kama."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import kama

DIA = date(2026, 10, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_en_linea_recta_va_pegada_al_precio():
    r = kama.calcular(_dias([100 + 2 * i for i in range(60)]))

    assert r.eficiencia == pytest.approx(1)
    assert r.rumbo == "sube"
    # Con eficiencia 1 avanza casi a la velocidad de una media de 2 días.
    assert 0 < r.separado < 2


def test_a_tirones_se_queda_quieta():
    precios = [100 + (5 if i % 2 else -5) for i in range(60)]

    r = kama.calcular(_dias(precios))

    assert r.eficiencia == pytest.approx(0)
    assert r.rumbo == "quieta"
    assert r.valor == pytest.approx(100, abs=2)


def test_quieta_del_todo_no_divide_por_cero():
    r = kama.calcular(_dias([100.0] * kama.MINIMO))

    assert r.eficiencia == 0
    assert r.valor == 100


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(60)])

    assert kama.calcular(dias[: kama.MINIMO - 1]) is None
    assert kama.calcular(dias[: kama.MINIMO]) is not None
    assert kama.calcular(dias[:30] + dias[31:]) is None
