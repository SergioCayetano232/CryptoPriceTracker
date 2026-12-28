"""Tests de /qqe."""

import math
from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import qqe

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_sin_dias_suficientes():
    assert qqe.calcular(_dias([100.0] * 59)) is None


def test_quieto_se_queda_en_medio():
    q = qqe.calcular(_dias([100.0] * 60))

    assert q.valor == 50
    assert q.lado == "medio"
    assert q.alza
    # No ha girado nunca: lleva así todo lo guardado.
    assert q.dias == q.guardados == 46
    assert not q.giro


def test_subiendo_va_arriba_con_la_linea_debajo():
    q = qqe.calcular(_dias([100.0 * 1.01**i for i in range(60)]))

    assert q.valor == pytest.approx(100)
    assert q.lado == "arriba"
    assert q.alza
    assert q.linea <= q.valor


def test_al_caer_tras_subir_gira_ese_dia():
    subida = [100.0 * 1.01**i for i in range(60)]

    q = qqe.calcular(_dias(subida + [subida[-1] * 0.95]))

    assert not q.alza
    assert q.giro
    assert q.linea > q.valor
    assert q.ayer == pytest.approx(100)


def test_al_dia_siguiente_ya_no_es_giro():
    subida = [100.0 * 1.01**i for i in range(60)]
    caida = [subida[-1] * 0.95, subida[-1] * 0.95**2]

    q = qqe.calcular(_dias(subida + caida))

    assert not q.alza
    assert q.dias == 2
    assert not q.giro


def test_en_ondas_va_cambiando():
    q = qqe.calcular(_dias([100 + 10 * math.sin(i / 6) for i in range(70)]))

    assert q.dias < q.guardados
    assert q.lado == "abajo"
