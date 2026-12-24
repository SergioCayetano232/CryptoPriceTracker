"""Tests de /regresion."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import regresion
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 11, 1)


def _dias(precios, salto=1):
    return [(DIA + timedelta(days=i * salto), p) for i, p in enumerate(precios)]


def test_subiendo_un_uno_por_ciento_al_dia():
    r = regresion.calcular(_dias([100 * 1.01**i for i in range(30)]))

    assert r.al_dia == pytest.approx(1)
    assert r.al_mes == pytest.approx((1.01**30 - 1) * 100)
    assert r.recta == pytest.approx(100 * 1.01**29)
    assert r.r2 == pytest.approx(1)
    assert r.z == pytest.approx(0, abs=1e-6)
    assert r.zona == "recta"


def test_un_salto_al_final_se_sale_del_canal():
    precios = [100 * (1.02 if i % 2 else 0.98) for i in range(30)]
    precios[-1] = 130

    r = regresion.calcular(_dias(precios))

    assert r.z > regresion.ANCHO
    assert r.zona == "encima"
    assert r.suelo < r.recta < r.techo < r.ahora


def test_con_huecos_cuenta_las_fechas_de_verdad():
    # Un precio cada dos días subiendo un 2 %: algo menos de un 1 % al día.
    r = regresion.calcular(_dias([100 * 1.02**i for i in range(15)], salto=2))

    assert r.al_dia == pytest.approx((1.02**0.5 - 1) * 100)
    assert r.dias == 15


def test_con_pocos_dias_no_hay():
    assert regresion.calcular(_dias([100.0] * (regresion.MINIMO - 1))) is None
    quieta = regresion.calcular(_dias([100.0] * regresion.MINIMO))
    assert quieta.al_dia == 0
    assert quieta.z == 0


def test_interpretar():
    assert regresion.interpretar("btc 90d") == ("bitcoin", 90 * 24)
    assert regresion.interpretar("") == ("", 30 * 24)
    assert regresion.interpretar("60d") == ("", 60 * 24)
    with pytest.raises(PeriodoError):
        regresion.interpretar("btc eth 30d")
