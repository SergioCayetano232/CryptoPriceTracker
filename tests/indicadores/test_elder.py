"""Tests de /elder."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import elder
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 12, 1)


def _velas(cierres, mecha=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + mecha, c - mecha, c)
        for i, c in enumerate(cierres)
    ]


def test_en_un_precio_quieto_cada_lado_es_su_mecha():
    r = elder.calcular(_velas([100] * 26))

    assert r.toros == pytest.approx(1)
    assert r.osos == pytest.approx(-1)
    assert not r.media_sube


def test_subiendo_con_los_vendedores_aflojando_es_compra():
    # La media va unos 6 por detrás: ayer el mínimo quedó a 10 del cierre y hoy
    # solo a 8, todavía bajo la media pero menos.
    velas = _velas([100 + i for i in range(25)], mecha=10)
    velas.append(Vela(DIA + timedelta(days=25), 127, 117, 125))

    r = elder.calcular(velas)

    assert r.media_sube
    assert r.osos < 0
    assert r.lectura == "compra"


def test_bajando_con_los_compradores_aflojando_es_venta():
    velas = _velas([200 - i for i in range(25)], mecha=10)
    velas.append(Vela(DIA + timedelta(days=25), 183, 173, 175))

    assert elder.calcular(velas).lectura == "venta"


def test_subiendo_sin_mas_es_que_sube():
    assert elder.calcular(_velas([100 + 5 * i for i in range(26)])).lectura == "sube"


def test_pocos_dias_o_un_precio_al_dia_no_hay():
    assert elder.calcular(_velas([100] * 25)) is None
    assert elder.calcular(_velas([100 + i for i in range(26)], mecha=0)) is None
