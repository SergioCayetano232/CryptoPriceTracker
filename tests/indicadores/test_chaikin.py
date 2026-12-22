"""Tests de /chaikin."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import chaikin
from crypto_tracker.indicadores.mfi import Dia

DIA = date(2026, 12, 1)


def _dias(*cierres_y_volumenes):
    # Todos se mueven entre 90 y 110: lo que cambia es dónde cierran.
    return [
        Dia(DIA + timedelta(days=i), 110, 90, c, v)
        for i, (c, v) in enumerate(cierres_y_volumenes)
    ]


def test_cerrando_arriba_entra_dinero():
    r = chaikin.calcular(_dias(*[(110, 1)] * 20))

    assert r.valor == pytest.approx(1)
    assert (r.entra, r.sale) == (20, 0)
    assert r.lado == "entra"


def test_pesa_mas_el_dia_con_mas_volumen():
    # Diez cierran en lo más alto y diez en lo más bajo, pero estos mueven el triple.
    r = chaikin.calcular(_dias(*[(110, 1)] * 10, *[(90, 3)] * 10))

    assert r.valor == pytest.approx((10 - 30) / 40)
    assert (r.entra, r.sale) == (10, 10)
    assert r.lado == "sale"


def test_cerrando_en_medio_no_se_inclina():
    assert chaikin.calcular(_dias(*[(100, 1)] * 20)).lado == "igual"


def test_un_dia_sin_recorrido_no_cuenta():
    dias = _dias(*[(110, 1)] * 19) + [Dia(DIA + timedelta(days=19), 100, 100, 100, 5)]

    r = chaikin.calcular(dias)

    assert r.valor == pytest.approx(19 / 24)
    assert r.entra == 19


def test_con_un_precio_al_dia_o_pocos_dias_no_hay():
    planos = [Dia(DIA + timedelta(days=i), 100, 100, 100, 1) for i in range(20)]

    assert chaikin.calcular(planos) is None
    assert chaikin.calcular(_dias(*[(110, 1)] * 19)) is None
