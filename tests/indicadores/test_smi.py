"""Tests de /smi."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import smi
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, mecha=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + mecha, c - mecha, c)
        for i, c in enumerate(cierres)
    ]


def test_quieto_es_cero():
    s = smi.calcular(_velas([100.0] * 30, mecha=0))

    assert s.valor == 0
    assert s.zona == "media"


def test_subiendo_esta_arriba():
    s = smi.calcular(_velas([100.0 + 2 * i for i in range(30)]))

    assert s.valor > smi.SOBRECOMPRA
    assert s.zona == "alta"
    assert s.techo == pytest.approx(159.0)
    assert s.suelo == pytest.approx(139.0)


def test_bajando_esta_abajo():
    s = smi.calcular(_velas([200.0 - 2 * i for i in range(30)]))

    assert s.valor < smi.SOBREVENTA
    assert s.zona == "baja"


def test_al_darse_la_vuelta_cruza_su_señal_una_vez():
    precios = [100.0 + 2 * i for i in range(25)]
    cruces = []
    for _ in range(5):
        precios.append(precios[-1] - 6)
        cruces.append(smi.calcular(_velas(precios)).cruce)

    assert cruces[0] == "baja"
    assert cruces.count("baja") == 1
    assert "sube" not in cruces


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0 + i for i in range(30)])

    assert smi.MINIMO == 17
    assert smi.calcular(velas[: smi.MINIMO - 1]) is None
    assert smi.calcular(velas[: smi.MINIMO]) is not None
    assert smi.calcular(velas[:20] + velas[21:]) is None
