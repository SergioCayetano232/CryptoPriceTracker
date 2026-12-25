"""Tests de /rvi."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.indicadores import rvi
from crypto_tracker.indicadores.velas import Vela

DIA = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)


def _velas(cuerpos):
    """Días que van de 90 a 110 y abren en 100: el cuerpo es lo que cierra de más."""
    return [
        Vela(DIA + timedelta(days=i), 100.0, 110.0, 90.0, 100.0 + c)
        for i, c in enumerate(cuerpos)
    ]


def test_cierra_en_lo_mas_alto_cada_dia():
    r = rvi.calcular(_velas([10] * 20))

    # Cierra 10 por encima en un día de 20 de ancho: la mitad del recorrido.
    assert r.valor == pytest.approx(0.5)
    assert r.señal == pytest.approx(0.5)
    assert r.lado == "sube"
    assert r.cruce is None


def test_cruza_la_señal_al_cambiar_de_lado():
    r = rvi.calcular(_velas([-8] * 19 + [10]))

    assert r.cruce == "sube"
    assert r.lado == "baja"


def test_quieta_no_hay():
    velas = [
        Vela(DIA + timedelta(days=i), 100.0, 100.0, 100.0, 100.0) for i in range(20)
    ]

    assert rvi.calcular(velas) is None


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([5] * 20)

    assert rvi.MINIMO == 17
    assert rvi.calcular(velas[: rvi.MINIMO - 1]) is None
    assert rvi.calcular(velas[: rvi.MINIMO]) is not None
    assert rvi.calcular(velas[:8] + velas[9:]) is None
