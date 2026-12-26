"""Tests de /connors."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import connors

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def _vaiven(n):
    # Arriba y abajo cada día, siempre lo mismo: ni rachas ni días raros.
    return [100.0 + (i % 2) for i in range(n)]


def test_un_dia_muy_malo_tras_varios_bajando_es_sobreventa():
    precios = _vaiven(70) + [99.0, 98.0, 97.0, 90.0]

    c = connors.calcular(_dias(precios))

    assert c.racha == -4
    assert c.puesto == 0
    assert c.zona == "bajo"


def test_un_dia_muy_bueno_tras_varios_subiendo_es_sobrecompra():
    precios = _vaiven(70) + [102.0, 103.0, 104.0, 112.0]

    c = connors.calcular(_dias(precios))

    # El vaivén acaba subiendo, así que la racha empieza un día antes.
    assert c.racha == 5
    assert c.puesto == 100
    assert c.zona == "alto"


def test_es_la_media_de_sus_tres_partes():
    precios = _vaiven(70) + [101.5, 100.5]

    c = connors.calcular(_dias(precios))

    assert c.valor == pytest.approx((c.rsi + c.rsi_racha + c.puesto) / 3)
    assert c.zona == "medio"


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias(_vaiven(80))

    assert connors.MINIMO == 63
    assert connors.calcular(dias[: connors.MINIMO - 1]) is None
    assert connors.calcular(dias[: connors.MINIMO]) is not None
    assert connors.calcular(dias[:30] + dias[31:]) is None
