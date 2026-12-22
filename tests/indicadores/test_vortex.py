"""Tests de /vortex."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import vortex
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 12, 1)


def _velas(cierres, mecha=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + mecha, c - mecha, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_manda_el_lado_de_arriba():
    r = vortex.calcular(_velas([100 + 2 * i for i in range(16)]))

    # Cada día: arriba |102+1 - (100-1)| = 4, abajo |101 - 101| = 0, rango 3.
    assert r.mas == pytest.approx(4 / 3)
    assert r.menos == pytest.approx(0)
    assert r.lado == "sube"
    assert r.cruce is None


def test_bajando_manda_el_de_abajo():
    assert vortex.calcular(_velas([200 - 2 * i for i in range(16)])).lado == "baja"


def test_cruza_una_vez_cuando_se_da_la_vuelta():
    # Baja dieciséis días y luego sube a ritmo; un tirón suelto no basta, que
    # también suma en la línea de abajo.
    velas = _velas([130 - i for i in range(16)] + [115 + 3 * i for i in range(1, 15)])

    cruces = [vortex.calcular(velas[:k]).cruce for k in range(16, len(velas) + 1)]

    assert [c for c in cruces if c] == ["sube"]
    assert vortex.calcular(velas).lado == "sube"


def test_sin_moverse_no_manda_ninguno():
    r = vortex.calcular(_velas([100] * 16))

    assert r.mas == r.menos
    assert r.lado == "ninguno"


def test_con_un_precio_al_dia_no_sirve():
    assert vortex.calcular(_velas(range(100, 116), mecha=0)) is None


def test_hacen_falta_dieciseis_dias_seguidos():
    velas = _velas(range(100, 116))

    assert vortex.calcular(velas[1:]) is None
    con_hueco = velas[:3] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[3:]
    ]
    assert vortex.calcular(con_hueco) is None
