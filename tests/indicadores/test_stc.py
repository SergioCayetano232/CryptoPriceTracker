"""Tests de /stc."""

from datetime import date, timedelta

from crypto_tracker.indicadores import stc

DIA = date(2026, 8, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_subiendo_cada_vez_mas_se_va_arriba():
    s = stc.calcular(_dias([1000 + 2 * i + i * i / 20 for i in range(80)]))

    assert s.zona == "alta"
    assert 0 <= s.valor <= 100


def test_bajando_cada_vez_mas_se_va_abajo():
    # En euros: el MACD va en dinero, y un % fijo sobre algo que baja es cada vez
    # menos dinero.
    s = stc.calcular(_dias([1000 - 2 * i - i * i / 20 for i in range(80)]))

    assert s.zona == "baja"


def test_da_la_compra_al_rebotar():
    precios = [1000 - 2 * i - i * i / 20 for i in range(75)]
    precios += [precios[-1] + 25 * i for i in range(1, 15)]
    dias = _dias(precios)

    señales = [stc.calcular(dias[:k]).señal for k in range(75, len(dias) + 1)]

    assert señales.count("compra") == 1
    assert "venta" not in señales[: señales.index("compra")]


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(80)])

    assert stc.MINIMO == 71
    assert stc.calcular(dias[: stc.MINIMO - 1]) is None
    assert stc.calcular(dias[: stc.MINIMO]) is not None
    assert stc.calcular(dias[:40] + dias[41:]) is None
