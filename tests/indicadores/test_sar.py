"""Tests de /sar."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import sar
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_el_stop_va_por_debajo_y_se_acerca():
    s = sar.calcular(_velas(range(100, 130)))

    assert s.sube
    assert s.sar < s.ahora
    # Nunca dentro de las dos últimas velas.
    assert s.sar <= 128 - 1
    assert s.extremo == 130
    assert s.desde == DIA + timedelta(days=1)
    assert s.dias_giro == 28
    # No ha girado en todo lo guardado: no sé desde cuándo sube.
    assert not s.giro
    # Con un mes subiendo, el paso ya va al tope: el stop está muy cerca.
    assert s.distancia < 5


def test_bajando_va_por_encima():
    s = sar.calcular(_velas(range(200, 170, -1)))

    assert not s.sube
    assert s.sar > s.ahora
    assert s.sar >= 172 + 1
    assert s.extremo == 170


def test_se_da_la_vuelta_cuando_el_precio_cruza_el_stop():
    # Veinte días subiendo y luego una caída de golpe.
    cierres = list(range(100, 120)) + [100, 98, 96]

    s = sar.calcular(_velas(cierres))

    assert not s.sube
    assert s.desde == DIA + timedelta(days=20)
    assert s.dias_giro == 2
    assert s.giro
    assert s.sar > s.ahora
    # Al girar, el stop salta a lo más alto de la subida.
    assert s.sar <= 120


def test_wilder_paso_a_paso(monkeypatch):
    monkeypatch.setattr(sar, "MINIMO", 3)
    velas = [
        Vela(DIA, 11, 9, 10),
        Vela(DIA + timedelta(days=1), 12, 10, 11),
        Vela(DIA + timedelta(days=2), 13, 11, 12),
    ]

    s = sar.calcular(velas)

    # Arranca subiendo con el stop en 9. El día 2 saldría 9,06, pero no puede
    # pasar del bajo de anteayer (9); marca máximo (13) y el paso sube a 0,04.
    # Mañana: 9 + 0,04 * (13 - 9).
    assert s.sube
    assert s.sar == pytest.approx(9.16)
    assert s.extremo == 13
    assert s.dias_giro == 1


def test_sin_dias_bastantes_o_con_un_hueco():
    assert sar.calcular(_velas(range(100, 100 + sar.MINIMO - 1))) is None
    assert sar.calcular(_velas(range(100, 100 + sar.MINIMO))) is not None
    velas = _velas(range(100, 140))
    hueco = velas[:30] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[30:]
    ]
    assert sar.calcular(hueco) is None
