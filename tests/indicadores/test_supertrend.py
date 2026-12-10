"""Tests de /supertrend."""

from datetime import date, timedelta

from crypto_tracker.indicadores import supertrend
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_va_al_alza_con_la_linea_debajo():
    r = supertrend.calcular(_velas([100 + 2 * i for i in range(30)]))

    assert r.sube
    assert r.giro is None
    assert r.linea < r.ahora == 158
    assert r.distancia < 0
    assert r.desde == DIA + timedelta(days=supertrend.PERIODO)
    assert r.dias == 30


def test_la_linea_solo_sube_mientras_sube():
    velas = _velas([100 + 2 * i + (3 if i % 3 == 0 else 0) for i in range(30)])

    lineas = [supertrend.calcular(velas[:n]).linea for n in range(15, 31)]

    assert lineas == sorted(lineas)


def test_un_desplome_le_da_la_vuelta_ese_dia():
    cierres = [100 + 2 * i for i in range(25)] + [100, 95, 90]

    r = supertrend.calcular(_velas(cierres))

    assert not r.sube
    assert r.giro == DIA + timedelta(days=25)
    assert r.linea > r.ahora


def test_sin_dias_bastantes_o_con_un_hueco():
    assert supertrend.calcular(_velas(range(100, 100 + supertrend.MINIMO - 1))) is None
    velas = _velas(range(100, 130))
    # Un día sin precio: cuenta solo lo de después, que no llega.
    hueco = velas[:20] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[20:]
    ]
    assert supertrend.calcular(hueco) is None
    assert supertrend.calcular(velas[: supertrend.MINIMO]) is not None
