"""Tests de /vwma."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import vwma
from crypto_tracker.indicadores.obv import Dia

DIA = date(2026, 9, 1)


def _dias(cierres, volumenes=None):
    volumenes = volumenes or [100.0] * len(cierres)
    return [
        Dia(DIA + timedelta(days=i), c, v)
        for i, (c, v) in enumerate(zip(cierres, volumenes, strict=True))
    ]


def test_con_el_mismo_volumen_es_la_normal():
    v = vwma.calcular(_dias([100.0 + i for i in range(25)]))

    assert v.valor == pytest.approx(v.normal)
    assert v.volumen == "igual"


def test_si_se_negocia_mas_al_subir_va_por_encima():
    cierres = [100.0 + i for i in range(25)]
    # Cada día un poco más de volumen: pesan más los caros.
    v = vwma.calcular(_dias(cierres, [10.0 * (i + 1) for i in range(25)]))

    assert v.valor > v.normal
    assert v.volumen == "subidas"


def test_si_se_negocia_mas_al_bajar_va_por_debajo():
    cierres = [100.0 + (5 if i % 2 else -5) for i in range(25)]
    volumenes = [100.0 if i % 2 else 500.0 for i in range(25)]

    v = vwma.calcular(_dias(cierres, volumenes))

    assert v.volumen == "bajadas"


def test_al_caer_el_precio_la_cruza():
    cierres = [100.0] * 24 + [90.0]

    assert vwma.calcular(_dias(cierres)).cruce == "baja"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(30)])

    assert vwma.MINIMO == 21
    assert vwma.calcular(dias[: vwma.MINIMO - 1]) is None
    assert vwma.calcular(dias[: vwma.MINIMO]) is not None
    assert vwma.calcular(dias[:20] + dias[21:]) is None
