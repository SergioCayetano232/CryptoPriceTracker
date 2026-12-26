"""Tests de /laguerre."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import laguerre

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_va_en_medio():
    r = laguerre.calcular(_dias([100.0] * 30))

    assert r.valor == pytest.approx(50)
    assert r.zona == "medio"


def test_subiendo_sin_parar_se_va_arriba_del_todo():
    r = laguerre.calcular(_dias([100 + i for i in range(30)]))

    assert r.valor == pytest.approx(100)
    assert r.zona == "alto"


def test_bajando_sin_parar_se_va_abajo_del_todo():
    r = laguerre.calcular(_dias([200 - i for i in range(30)]))

    assert r.valor == pytest.approx(0)
    assert r.zona == "bajo"


def test_al_girar_tras_caer_sale_de_la_sobreventa():
    precios = [200.0 - i for i in range(30)]
    for _ in range(10):
        precios.append(precios[-1] + 3)
        r = laguerre.calcular(_dias(precios))
        if r.cruce:
            break

    assert r.cruce == "sube"
    assert r.ayer <= laguerre.BAJO < r.valor


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(30)])

    assert laguerre.calcular(dias[: laguerre.MINIMO - 1]) is None
    assert laguerre.calcular(dias[: laguerre.MINIMO]) is not None
    assert laguerre.calcular(dias[:20] + dias[21:]) is None
