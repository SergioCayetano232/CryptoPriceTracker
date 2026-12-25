"""Tests de /qstick."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.indicadores import qstick
from crypto_tracker.indicadores.velas import Vela

DIA = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)


def _velas(cuerpos):
    """Una vela por día que abre en 100 y cierra lo que diga cada cuerpo, en %."""
    return [
        Vela(DIA + timedelta(days=i), 100.0, 110.0, 90.0, 100 * (1 + c / 100))
        for i, c in enumerate(cuerpos)
    ]


def test_mandan_las_verdes():
    q = qstick.calcular(_velas([2, -1] * 8))

    assert q.valor == pytest.approx(0.5)
    assert (q.verdes, q.rojas) == (7, 7)
    assert q.manda == "verdes"


def test_cuenta_las_de_cada_color_y_el_empate():
    q = qstick.calcular(_velas([0] * 5 + [1, -1] * 5))

    assert q.manda == "nadie"
    assert (q.verdes, q.rojas) == (5, 5)


def test_cruza_el_cero_cuando_cambian_las_que_mandan():
    q = qstick.calcular(_velas([-1] * 14 + [20]))

    assert q.ayer == pytest.approx(-1)
    assert q.valor > 0
    assert q.cruce == "sube"
    assert q.manda == "verdes"


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([1] * 20)

    assert qstick.calcular(velas[: qstick.MINIMO - 1]) is None
    assert qstick.calcular(velas[: qstick.MINIMO]) is not None
    assert qstick.calcular(velas[:10] + velas[11:]) is None
