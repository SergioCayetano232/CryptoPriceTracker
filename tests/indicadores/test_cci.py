"""Tests de /cci."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import cci
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_a_mano_con_veinte_dias():
    # Diecinueve en 100 y hoy en 120: el típico de hoy es 120 y la media, 101.
    # La desviación media: (19 * 1 + 19) / 20 = 1,9. CCI = 19 / (0,015 * 1,9).
    c = cci.calcular(_velas([100] * 20 + [120]))

    assert c.media == pytest.approx(101)
    assert c.valor == pytest.approx(19 / (0.015 * 1.9))
    assert c.ayer == 0
    assert c.zona == "extremo_alto"
    assert c.cruza == "entra_alto"


def test_bajando_de_golpe_es_al_reves():
    c = cci.calcular(_velas([100] * 20 + [80]))

    assert c.valor == pytest.approx(-19 / (0.015 * 1.9))
    assert c.zona == "extremo_bajo"
    assert c.cruza == "entra_bajo"


@pytest.mark.parametrize(
    "valor, zona",
    [
        (250, "extremo_alto"),
        (200, "extremo_alto"),
        (150, "alto"),
        (0, "medio"),
        (-100, "bajo"),
        (-199, "bajo"),
        (-200, "extremo_bajo"),
    ],
)
def test_zonas(valor, zona):
    assert cci.Cci(valor, 0, 100, 100).zona == zona


@pytest.mark.parametrize(
    "ayer, hoy, cruza",
    [
        (90, 110, "entra_alto"),
        (110, 90, "sale_alto"),
        (-90, -110, "entra_bajo"),
        (-110, -90, "sale_bajo"),
        (120, 150, None),
        (10, 20, None),
    ],
)
def test_cruces(ayer, hoy, cruza):
    assert cci.Cci(hoy, ayer, 100, 100).cruza == cruza


def test_sin_moverse_esta_en_su_media():
    c = cci.calcular(_velas([100] * 21, ancho=0))

    assert c.valor == 0
    assert c.zona == "medio"


def test_sin_dias_bastantes_o_con_un_hueco():
    assert cci.calcular(_velas([100] * cci.PERIODO)) is None
    assert cci.calcular(_velas([100] * cci.MINIMO)) is not None
    velas = _velas(range(100, 140))
    hueco = velas[:25] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[25:]
    ]
    assert cci.calcular(hueco) is None
