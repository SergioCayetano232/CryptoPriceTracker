"""Tests de /nvi."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import nvi
from crypto_tracker.indicadores.obv import Dia

DIA = date(2026, 9, 1)


def _dias(pares):
    return [Dia(DIA + timedelta(days=i), p, v) for i, (p, v) in enumerate(pares)]


def _alterno(n, sube_tranquilo):
    # Un día con poco volumen y otro con mucho; sube en uno y baja en el otro.
    pares, p = [(100.0, 200.0)], 100.0
    for i in range(n):
        tranquilo = i % 2 == 0
        p *= 1.02 if tranquilo == sube_tranquilo else 0.99
        pares.append((p, 100.0 if tranquilo else 200.0))
    return pares


def test_si_sube_los_dias_tranquilos_lo_marca_el_negativo():
    r = nvi.calcular(_dias(_alterno(60, sube_tranquilo=True)))

    assert r.tranquilos == pytest.approx((1.02**30 - 1) * 100)
    assert r.movidos == pytest.approx((0.99**30 - 1) * 100)
    assert r.dias_tranquilos == 30
    assert r.encima


def test_si_baja_los_dias_tranquilos_va_por_debajo():
    r = nvi.calcular(_dias(_alterno(60, sube_tranquilo=False)))

    assert r.tranquilos < 0 < r.movidos
    assert not r.encima


def test_con_el_mismo_volumen_no_cuenta():
    r = nvi.calcular(_dias([(100.0 + i, 50.0) for i in range(61)]))

    assert r.tranquilos == 0
    assert r.movidos == 0
    assert r.cambio == pytest.approx(60)


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias(_alterno(70, True))

    assert nvi.calcular(dias[:60]) is None
    assert nvi.calcular(dias[:61]) is not None
    assert nvi.calcular(dias[:20] + dias[21:]) is None
