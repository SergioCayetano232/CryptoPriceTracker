"""Tests de /ultimate."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import ultimate
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 12, 1)


def _velas(cierres, mecha=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + mecha, c - mecha, c)
        for i, c in enumerate(cierres)
    ]


def test_cerrando_siempre_en_lo_mas_alto_es_100():
    velas = [Vela(DIA + timedelta(days=i), 100, 90, 100) for i in range(30)]

    r = ultimate.calcular(velas)

    assert r.valor == pytest.approx(100)
    assert r.zona == "alta"


def test_cerrando_en_medio_queda_en_medio():
    r = ultimate.calcular(_velas([100] * 30))

    assert r.valor == pytest.approx(50)
    assert r.medias == pytest.approx((0.5, 0.5, 0.5))
    assert r.zona == "media"


def test_la_semana_pesa_mas_que_el_mes():
    # Tres semanas cerrando abajo y la última cerrando arriba.
    velas = [Vela(DIA + timedelta(days=i), 100, 90, 90) for i in range(23)]
    velas += [Vela(DIA + timedelta(days=i), 100, 90, 100) for i in range(23, 30)]

    r = ultimate.calcular(velas)

    assert r.medias[0] == pytest.approx(1)
    assert r.medias[2] == pytest.approx(7 / 28)
    assert r.valor == pytest.approx(100 * (4 + 2 * 0.5 + 0.25) / 7)
    assert r.ayer < r.valor


def test_bajando_sin_parar_es_sobreventa():
    assert ultimate.calcular(_velas([200 - 3 * i for i in range(30)])).zona == "baja"


def test_pocos_dias_o_un_precio_al_dia_no_hay():
    assert ultimate.calcular(_velas([100] * 29)) is None
    assert ultimate.calcular(_velas([100 + i for i in range(30)], mecha=0)) is None


def test_la_zona_va_con_el_numero_que_se_ve():
    assert ultimate.Ultimate(69.7, 60, (0.7, 0.7, 0.7)).zona == "alta"
    assert ultimate.Ultimate(69.4, 60, (0.7, 0.7, 0.7)).zona == "media"
