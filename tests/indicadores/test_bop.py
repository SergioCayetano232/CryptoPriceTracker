"""Tests de /bop."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.indicadores import bop
from crypto_tracker.indicadores.velas import Vela

DIA = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)


def _velas(cierres):
    """Días que van de 90 a 110 y abren en 100."""
    return [
        Vela(DIA + timedelta(days=i), 100.0, 110.0, 90.0, c)
        for i, c in enumerate(cierres)
    ]


def test_cerrando_arriba_mandan_los_compradores():
    b = bop.calcular(_velas([105.0] * 20))

    # Cinco de subida en un día de veinte de ancho.
    assert b.hoy == pytest.approx(0.25)
    assert b.media == pytest.approx(0.25)
    assert b.lado == "compradores"
    assert (b.compradores, b.vendedores) == (14, 0)
    assert b.cruce is None


def test_el_dia_que_pasan_a_mandar_los_vendedores():
    # Siete arriba y siete abajo dejan la media en cero; el de hoy, abajo, la cruza.
    b = bop.calcular(_velas([105.0] * 8 + [95.0] * 7 + [90.0]))

    assert b.ayer == pytest.approx(0)
    assert b.media < 0
    assert b.cruce == "vendedores"
    assert b.hoy == pytest.approx(-0.5)
    assert (b.compradores, b.vendedores) == (6, 8)


def test_un_dia_quieto_no_cuenta_para_nadie():
    velas = _velas([105.0] * 20)
    velas[-1] = Vela(velas[-1].inicio, 100.0, 100.0, 100.0, 100.0)

    b = bop.calcular(velas)

    assert b.hoy == 0
    assert (b.compradores, b.vendedores) == (13, 0)


def test_cerca_de_cero_no_manda_nadie():
    # En los 14: seis arriba, siete abajo y hoy en lo más alto, +0,5.
    b = bop.calcular(_velas([105.0] * 8 + [95.0] * 7 + [110.0]))

    assert b.media == pytest.approx(0.25 / 14)
    assert (b.compradores, b.vendedores) == (7, 7)
    assert b.lado == "empate"
    assert b.cruce is None


def test_con_un_precio_al_dia_no_hay_recorrido():
    velas = [
        Vela(DIA + timedelta(days=i), 100.0, 100.0, 100.0, 100.0) for i in range(20)
    ]

    assert bop.calcular(velas) is None


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([105.0] * 20)

    assert bop.MINIMO == 15
    assert bop.calcular(velas[: bop.MINIMO - 1]) is None
    assert bop.calcular(velas[: bop.MINIMO]) is not None
    assert bop.calcular(velas[:10] + velas[11:]) is None
