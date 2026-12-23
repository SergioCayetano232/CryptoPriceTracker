"""Tests de /masa."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import masa
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 10, 1)


def _velas(rangos):
    return [
        Vela(DIA + timedelta(days=i), 100 + r / 2, 100 - r / 2, 100)
        for i, r in enumerate(rangos)
    ]


def test_con_el_rango_de_siempre_suma_25():
    r = masa.calcular(_velas([4] * 50))

    assert r.valor == pytest.approx(25)
    assert r.estado == "normal"
    assert r.giro_hace is None
    assert r.cambio == pytest.approx(0)


def test_si_se_ensancha_de_golpe_pasa_de_27():
    r = masa.calcular(_velas([2] * 45 + [10] * 4))

    assert r.valor > masa.ALTO
    assert r.estado == "alerta"


def test_al_volver_a_lo_normal_completa_el_giro():
    velas = _velas([2] * 45 + [10] * 4 + [2] * 30)

    hechos = [masa.calcular(velas[:k]) for k in range(49, len(velas) + 1)]
    giros = [h.giro_hace for h in hechos]

    assert any(h.estado == "alerta" for h in hechos)
    assert 0 in giros
    # Unos días después sigue saliendo, y al final ya no.
    primero = giros.index(0)
    assert giros[primero + 3] == 3
    assert giros[-1] is None


def test_pocos_dias_o_un_precio_al_dia_no_hay():
    assert masa.calcular(_velas([4] * (masa.MINIMO - 1))) is None
    assert masa.calcular(_velas([0] * 50)) is None
