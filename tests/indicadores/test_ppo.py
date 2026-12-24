"""Tests de /ppo."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import macd, ppo

DIA = date(2026, 10, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_es_el_macd_entre_la_media_lenta():
    precios = [100 + (i % 7) * 3 + i for i in range(60)]

    r = ppo.calcular(_dias(precios))
    m = macd.calcular(_dias(precios))

    lenta = macd._media(precios, macd.LENTA)[-1]
    assert r.valor == pytest.approx(m.macd / lenta * 100)


def test_no_depende_del_precio():
    # Lo mismo a 1 que a 50.000: por eso se pueden comparar.
    forma = [1 + (i % 5) * 0.02 + i * 0.01 for i in range(60)]

    barata = ppo.calcular(_dias(forma))
    cara = ppo.calcular(_dias([p * 50000 for p in forma]))

    assert barata.valor == pytest.approx(cara.valor)
    assert barata.señal == pytest.approx(cara.señal)


def test_cruza_la_señal_si_se_da_la_vuelta():
    # Subiendo cada vez más deprisa, el PPO va por encima de su señal.
    precios = [100 * 1.0005 ** (i * i) for i in range(50)]
    r = ppo.calcular(_dias(precios))
    assert r.valor > r.señal
    assert r.cruce is None

    girada = ppo.calcular(_dias(precios + [precios[-1] * 0.7]))
    assert girada.cruce == "baja"


def test_ordena_de_la_que_mas_empuja_a_la_que_menos():
    sube = ppo.calcular(_dias([100 + i for i in range(40)]))
    baja = ppo.calcular(_dias([200 - i for i in range(40)]))

    orden = ppo.ordenar([("eth", baja), ("btc", sube)])

    assert [c for c, _ in orden] == ["btc", "eth"]


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(60)])

    assert ppo.calcular(dias[: ppo.MINIMO - 1]) is None
    assert ppo.calcular(dias[: ppo.MINIMO]) is not None
    assert ppo.calcular(dias[:30] + dias[31:]) is None
