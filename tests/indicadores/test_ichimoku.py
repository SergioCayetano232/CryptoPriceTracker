"""Tests de /ichimoku."""

from datetime import date, timedelta

from crypto_tracker.indicadores import ichimoku
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres, ancho=1.0):
    return [
        Vela(DIA + timedelta(days=i), c + ancho, c - ancho, c)
        for i, c in enumerate(cierres)
    ]


def test_subiendo_uno_al_dia_con_las_cuentas_a_mano():
    # Cada día cierra en i, con máximo i + 1 y mínimo i - 1. Con k días, el
    # medio del día i es i - (k - 1) / 2.
    r = ichimoku.calcular(_velas(range(78)))

    assert (r.ahora, r.tenkan, r.kijun) == (77, 73, 64.5)
    assert (r.futura_a, r.futura_b) == (68.75, 51.5)
    # La de hoy salió el día 51.
    assert (r.nube_a, r.nube_b) == (42.75, 25.5)
    assert r.hace == 51
    assert r.lado == "encima"
    assert (r.a_favor, r.en_contra) == (4, 0)


def test_bajando_todo_en_contra():
    r = ichimoku.calcular(_velas(range(300, 200, -1)))

    assert r.lado == "debajo"
    assert (r.a_favor, r.en_contra) == (0, 4)


def test_quieta_dentro_de_la_nube_y_sin_votos():
    r = ichimoku.calcular(_velas([100] * 80))

    assert r.lado == "dentro"
    assert set(r.señales.values()) == {None}


def test_sin_dias_bastantes_o_con_un_hueco():
    assert ichimoku.calcular(_velas(range(77))) is None
    velas = _velas(range(100))
    hueco = velas[:30] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[30:]
    ]
    assert ichimoku.calcular(hueco) is None
