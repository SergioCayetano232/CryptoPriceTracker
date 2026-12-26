"""Tests de /chandelier."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import chandelier
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=2.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho / 2, c - ancho / 2, c)
        for i, c in enumerate(cierres)
    ]


def test_quieto_cuelga_a_tres_rangos_del_maximo():
    c = chandelier.calcular(_velas([100.0] * 30))

    assert c.atr == pytest.approx(2)
    assert c.largo == pytest.approx(101 - 6)
    assert c.corto == pytest.approx(99 + 6)
    assert c.distancia == pytest.approx(5)
    assert c.lado == "sube"
    assert c.salto is None


def test_subiendo_el_stop_sube_con_el_maximo():
    c = chandelier.calcular(_velas([100 + i for i in range(40)]))

    assert c.largo > c.ayer_largo
    assert c.lado == "sube"


def test_un_hundimiento_lo_hace_saltar():
    c = chandelier.calcular(_velas([100.0] * 30 + [90.0]))

    assert c.salto == "baja"
    assert c.lado == "baja"
    assert c.distancia < 0


def test_un_tiron_arriba_salta_el_de_los_cortos():
    c = chandelier.calcular(_velas([100.0] * 30 + [110.0]))

    assert c.salto == "sube"


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0] * 30)

    assert chandelier.MINIMO == 24
    assert chandelier.calcular(velas[: chandelier.MINIMO - 1]) is None
    assert chandelier.calcular(velas[: chandelier.MINIMO]) is not None
    assert chandelier.calcular(velas[:10] + velas[11:]) is None
