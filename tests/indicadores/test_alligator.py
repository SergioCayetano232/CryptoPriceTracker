"""Tests de /alligator."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import alligator
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres):
    return [
        Vela(DIA + timedelta(days=i), c + 1, c - 1, c) for i, c in enumerate(cierres)
    ]


def test_quieto_duerme():
    a = alligator.calcular(_velas([100.0] * 40))

    assert a.estado == "duerme"
    assert a.labios == pytest.approx(100)
    assert a.dias == len(a.estados)


def test_subiendo_come_hacia_arriba():
    a = alligator.calcular(_velas([100 * 1.02**i for i in range(50)]))

    assert a.estado == "arriba"
    assert a.labios > a.dientes > a.mandibula
    assert a.abierta > 1


def test_bajando_come_hacia_abajo():
    a = alligator.calcular(_velas([1000 * 0.98**i for i in range(50)]))

    assert a.estado == "abajo"


def test_al_arrancar_despues_de_dormir_despierta():
    precios = [100.0] * 40
    for _ in range(30):
        precios.append(precios[-1] * 1.02)
        a = alligator.calcular(_velas(precios))
        if a.estado != "duerme":
            break

    assert a.estado == "arriba"
    assert a.despierta
    assert a.dias == 1


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0] * 30)

    assert alligator.MINIMO == 21
    assert alligator.calcular(velas[: alligator.MINIMO - 1]) is None
    assert len(alligator.calcular(velas[: alligator.MINIMO]).estados) == 1
    assert alligator.calcular(velas[:10] + velas[11:]) is None
