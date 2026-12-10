"""Tests de /aroon."""

from datetime import date, timedelta

from crypto_tracker.indicadores import aroon
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_el_maximo_es_hoy_y_el_minimo_viejo():
    r = aroon.calcular(_velas(range(100, 140)))

    assert (r.desde_maximo, r.desde_minimo) == (0, 25)
    assert (r.arriba, r.abajo) == (100, 0)
    assert r.lectura == "sube"
    assert r.maximo == 140 and r.minimo == 113
    assert r.dia_maximo == DIA + timedelta(days=39)


def test_bajando_es_al_reves():
    r = aroon.calcular(_velas(range(200, 160, -1)))
    assert r.lectura == "baja"
    assert (r.arriba, r.abajo) == (0, 100)


def test_con_el_maximo_y_el_minimo_viejos_va_quieta():
    # El pico hace 20 días y el fondo hace 15; desde entonces, en medio.
    cierres = [100] * 5 + [120] + [100] * 4 + [80] + [100] * 15
    r = aroon.calcular(_velas(cierres))

    assert (r.desde_maximo, r.desde_minimo) == (20, 15)
    assert r.lectura == "quieta"


def test_con_un_empate_cuenta_el_mas_reciente():
    r = aroon.calcular(_velas([100] * 26))
    assert r.desde_maximo == 0 and r.desde_minimo == 0
    assert r.lectura == "mixta"


def test_sin_dias_bastantes_o_con_un_hueco():
    assert aroon.calcular(_velas(range(100, 125))) is None
    velas = _velas(range(100, 140))
    hueco = velas[:20] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[20:]
    ]
    assert aroon.calcular(hueco) is None
