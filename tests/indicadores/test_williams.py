"""Tests de /williams."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import williams
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_cerca_del_techo_es_sobrecompra():
    w = williams.calcular(_velas(range(100, 120)))

    # Techo 120 (el alto de hoy), suelo 105, cierra a 119: 1/15 por debajo.
    assert (w.techo, w.suelo, w.ahora) == (120, 105, 119)
    assert w.valor == pytest.approx(-100 / 15)
    assert w.zona == "alta"
    assert w.sale is None


def test_cerca_del_suelo_es_sobreventa():
    w = williams.calcular(_velas(range(200, 180, -1)))

    assert w.zona == "baja"
    assert w.valor < williams.SOBREVENTA


def test_en_medio():
    w = williams.calcular(_velas([100, 110] * 10 + [105]))

    assert w.valor == pytest.approx(-50)
    assert w.zona == "media"


def test_sale_de_la_sobreventa():
    # Bajando hasta ayer y hoy un rebote de golpe.
    w = williams.calcular(_velas(list(range(200, 180, -1)) + [190]))

    assert w.ayer <= williams.SOBREVENTA < w.valor
    assert w.sale == "de_baja"


def test_sale_de_la_sobrecompra():
    w = williams.calcular(_velas(list(range(100, 120)) + [110]))

    assert w.sale == "de_alta"


def test_sin_moverse_se_queda_en_medio():
    w = williams.calcular(_velas([100] * 20, ancho=0))

    assert w.valor == -50
    assert w.zona == "media"


def test_sin_dias_bastantes_o_con_un_hueco():
    assert williams.calcular(_velas(range(100, 100 + williams.PERIODO))) is None
    assert williams.calcular(_velas(range(100, 100 + williams.MINIMO))) is not None
    velas = _velas(range(100, 130))
    hueco = velas[:20] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[20:]
    ]
    assert williams.calcular(hueco) is None
