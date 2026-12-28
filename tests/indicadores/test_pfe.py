"""Tests de /pfe."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import pfe

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_sin_dias_suficientes():
    assert pfe.calcular(_dias([100.0] * 15)) is None
    assert pfe.calcular(_dias([100.0] * 16)) is not None


def test_quieto_es_cero():
    p = pfe.calcular(_dias([100.0] * 20))

    assert p.valor == 0
    assert p.lectura == "lioso"


def test_en_linea_recta_es_cien():
    # Pasos iguales: la recta y el camino miden lo mismo.
    p = pfe.calcular(_dias([100.0 + i for i in range(20)]))

    assert p.sin_suavizar == pytest.approx(100)
    assert p.lectura == "sube_recto"


def test_lo_mismo_bajando():
    p = pfe.calcular(_dias([200.0 - 3 * i for i in range(20)]))

    assert p.valor < -pfe.RECTO
    assert p.lectura == "baja_recto"


def test_no_depende_de_lo_que_valga():
    precios = [100.0, 104, 99, 106, 101, 108, 103, 110, 105, 112, 107] * 2
    barata = pfe.calcular(_dias([x / 1000 for x in precios]))
    cara = pfe.calcular(_dias([x * 1000 for x in precios]))

    assert barata.valor == pytest.approx(cara.valor)


def test_a_tirones_es_poco():
    # Sube 5 y baja 4: llega lejos dando muchas vueltas.
    precios = [100.0]
    for i in range(20):
        precios.append(precios[-1] + (5 if i % 2 == 0 else -4))

    p = pfe.calcular(_dias(precios))

    assert 0 < p.valor < pfe.RECTO
    assert p.lectura == "flojo"


def test_rumbo():
    recto = pfe.calcular(_dias([100.0 + i for i in range(20)]))
    # Tras ir de lado, empieza a subir: cada día más recto.
    arranca = pfe.calcular(_dias([100.0] * 15 + [101.0, 103, 106]))

    assert recto.rumbo == "igual"
    assert arranca.rumbo == "mas"
