"""Tests de /acumulacion."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores.acumulacion import calcular
from crypto_tracker.indicadores.mfi import Dia

DIA = date(2026, 11, 1)


def _dias(paso, donde, volumen=lambda i: 10):
    """31 días que cambian `paso` cada uno y cierran en `donde(i)`, de 0 a 1."""
    lista = []
    for i in range(31):
        cierre = 1000 + paso * i
        bajo = cierre - 20 * donde(i)
        lista.append(Dia(DIA + timedelta(days=i), bajo + 20, bajo, cierre, volumen(i)))
    return lista


def test_baja_pero_cierra_arriba_estan_comprando():
    a = calcular(_dias(-5, lambda i: 0.9))

    assert a.cambio == pytest.approx(-15)
    assert a.total == pytest.approx(0.8)
    assert a.lectura == "acumulan"
    assert a.gira is None
    assert len(a.serie) == 31 and a.serie[-1] == pytest.approx(30 * 8)


def test_sube_pero_cierra_abajo_estan_vendiendo():
    assert calcular(_dias(5, lambda i: 0.1)).lectura == "reparten"


def test_en_la_misma_direccion_acompaña():
    assert calcular(_dias(5, lambda i: 0.9)).lectura == "acompaña"
    assert calcular(_dias(-5, lambda i: 0.1)).lectura == "acompaña"


def test_en_medio_no_se_inclina():
    assert calcular(_dias(5, lambda i: 0.5)).lectura == "igual"


def test_la_ultima_semana_puede_ir_al_reves():
    a = calcular(_dias(5, lambda i: 0.1 if i > 23 else 0.9))

    assert a.total > 0 > a.semana
    assert a.gira == "venta"


def test_pesa_mas_el_dia_con_mas_volumen():
    a = calcular(
        _dias(5, lambda i: 0.9 if i % 2 else 0.1, lambda i: 30 if i % 2 else 10)
    )

    assert a.total == pytest.approx(0.8 * (30 - 10) / 40)


def test_sin_dias_o_con_un_precio_al_dia():
    dias = _dias(5, lambda i: 0.9)

    assert calcular(dias[1:]) is None
    assert calcular(dias[:10] + dias[11:]) is None
    planos = [Dia(d.dia, d.cierre, d.cierre, d.cierre, 1) for d in dias]
    assert calcular(planos) is None
