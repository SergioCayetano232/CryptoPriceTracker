"""Tests de /td."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import td

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_bajando_cuenta_hasta_nueve():
    # Cuatro días quietos y luego bajando: el primero que baja es el 1.
    precios = [100.0] * 9 + [100.0 - i for i in range(1, 10)]

    t = td.calcular(_dias(precios))

    assert t.lado == "baja"
    assert t.dias == 9
    assert t.cuenta == 9
    assert t.entera
    assert t.ultimo == td.Nueve(DIA + timedelta(days=17), "baja", 91.0)


def test_pasado_el_nueve_vuelve_a_empezar():
    precios = [100.0] * 9 + [100.0 + i for i in range(1, 12)]

    t = td.calcular(_dias(precios))

    assert t.lado == "sube"
    assert t.dias == 11
    assert t.cuenta == 2
    assert t.desde_ultimo == pytest.approx(111 / 109 * 100 - 100)


def test_un_dia_al_reves_corta_la_cuenta():
    # El 99,5 cierra por encima del 98 de cuatro días antes: corta y cuenta al revés.
    precios = [100.0] * 9 + [99.0, 98.0, 97.0, 96.0, 95.0, 99.5]

    t = td.calcular(_dias(precios))

    assert (t.lado, t.dias) == ("sube", 1)
    assert t.ultimo is None

    t = td.calcular(_dias([*precios, 94.0]))

    assert (t.lado, t.dias) == ("baja", 1)


def test_igual_que_hace_cuatro_dias_no_cuenta():
    t = td.calcular(_dias([100.0] * 20))

    assert t.lado is None
    assert t.cuenta == 0


def test_si_viene_de_antes_de_lo_guardado_no_es_entera():
    t = td.calcular(_dias([100.0 + i for i in range(20)]))

    assert t.dias == 16
    assert not t.entera


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(30)])

    assert td.MINIMO == 13
    assert td.calcular(dias[: td.MINIMO - 1]) is None
    assert td.calcular(dias[: td.MINIMO]) is not None
    assert td.calcular(dias[:20] + dias[21:]) is None
