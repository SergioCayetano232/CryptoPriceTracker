"""Tests de /frama."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import frama
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres):
    return [Vela(DIA + timedelta(days=i), c, c, c) for i, c in enumerate(cierres)]


def test_en_linea_recta_va_pegada_al_precio():
    f = frama.calcular(_velas([100.0 + 10 * i for i in range(40)]))

    assert f.dimension == pytest.approx(1.0)
    assert f.peso == pytest.approx(1.0)
    assert f.valor == pytest.approx(490.0)
    assert f.lado == "sube"


def test_de_lado_casi_no_se_mueve():
    # Arriba y abajo cada día: llena todo el hueco.
    f = frama.calcular(_velas([100.0 if i % 2 else 110.0 for i in range(40)]))

    assert f.dimension == pytest.approx(2.0)
    assert f.peso == pytest.approx(frama.LENTA, abs=1e-3)
    assert 100 < f.valor < 110


def test_quieta_no_cruza():
    f = frama.calcular(_velas([100.0] * 40))

    assert f.valor == pytest.approx(100.0)
    assert f.cruce is None


def test_al_caer_de_golpe_la_cruza():
    # Ayer en 110, por encima de ella; hoy en 80.
    precios = [100.0 if i % 2 else 110.0 for i in range(41)] + [80.0]

    assert frama.calcular(_velas(precios)).cruce == "baja"


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0 + i for i in range(50)])

    assert frama.MINIMO == 32
    assert frama.calcular(velas[: frama.MINIMO - 1]) is None
    assert frama.calcular(velas[: frama.MINIMO]) is not None
    assert frama.calcular(velas[:40] + velas[41:]) is None
