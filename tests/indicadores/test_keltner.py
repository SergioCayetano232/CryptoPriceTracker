"""Tests de /keltner."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import keltner
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_quieta_con_el_mismo_meneo_cada_dia():
    # Siempre a 100 y moviéndose 1 arriba y abajo: el ATR es 2 y la media, 100.
    k = keltner.calcular(_velas([100.0] * 40))

    assert k.media == pytest.approx(100)
    assert k.atr == pytest.approx(2)
    assert (k.alta, k.baja) == (pytest.approx(104), pytest.approx(96))
    assert k.zona == "dentro"
    assert k.posicion == pytest.approx(50)
    # Sin moverse, las de Bollinger son una raya: dentro del canal, apretada.
    assert k.apretada
    assert k.dias_apretada == 40 - keltner.MINIMO
    assert not k.suelta
    assert k.dias == 40


def test_un_tiron_la_saca_por_arriba_y_suelta_el_squeeze():
    k = keltner.calcular(_velas([100.0] * 39 + [110.0]))

    assert k.zona == "encima"
    assert k.posicion > 100
    # Ayer apretada; hoy el tirón abre las de Bollinger.
    assert not k.apretada
    assert k.dias_apretada == 0
    assert k.suelta


def test_bajando_fuerte_se_sale_por_abajo():
    cierres = [100.0] * 35 + [96.0, 92.0, 88.0, 84.0, 80.0]

    k = keltner.calcular(_velas(cierres))

    assert k.zona == "debajo"
    assert k.media < 100


def test_media_exponencial_sigue_al_precio():
    # Sube 1 al día: la media va por detrás, pero no tanto como la normal de 20.
    cierres = [100.0 + i for i in range(40)]

    k = keltner.calcular(_velas(cierres))

    assert cierres[-1] - 10 < k.media < cierres[-1]


def test_sin_dias_bastantes_o_con_un_hueco():
    assert keltner.calcular(_velas([100.0] * keltner.MINIMO)) is None
    assert keltner.calcular(_velas([100.0] * (keltner.MINIMO + 1))) is not None
    velas = _velas([100.0] * 40)
    hueco = velas[:30] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[30:]
    ]
    assert keltner.calcular(hueco) is None


def test_sin_moverse_nada_no_hay_canal():
    assert keltner.calcular(_velas([100.0] * 40, ancho=0)) is None
