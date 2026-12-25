"""Tests de /coppock."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import coppock

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_subiendo_un_uno_al_dia_suma_los_dos_cambios():
    c = coppock.calcular(_dias([100 * 1.01**i for i in range(40)]))

    # Siempre al mismo ritmo, la media da lo mismo que cada día.
    assert c.valor == pytest.approx((1.01**14 - 1) * 100 + (1.01**11 - 1) * 100)
    assert c.giro is None
    assert c.señal is None


def test_la_señal_de_compra_al_girar_por_debajo_de_cero():
    # Baja cada vez más deprisa y luego rebota: la curva gira hacia arriba
    # cuando aún está por debajo de cero.
    precios = [100 * 0.99 ** (i + i * i / 100) for i in range(40)]
    precios += [precios[-1] * 1.02**i for i in range(1, 15)]
    dias = _dias(precios)

    señales = [
        coppock.calcular(dias[:k]).señal for k in range(coppock.MINIMO, len(dias) + 1)
    ]

    assert [s for s in señales if s] == ["compra"]


def test_pierde_fuerza_por_encima_de_cero():
    precios = [100 * 1.01 ** (i + i * i / 100) for i in range(40)]
    precios += [precios[-1] * 0.98**i for i in range(1, 6)]
    dias = _dias(precios)

    señales = [
        coppock.calcular(dias[:k]).señal for k in range(coppock.MINIMO, len(dias) + 1)
    ]

    assert [s for s in señales if s] == ["cuidado"]


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(40)])

    assert coppock.MINIMO == 26
    assert coppock.calcular(dias[: coppock.MINIMO - 1]) is None
    assert coppock.calcular(dias[: coppock.MINIMO]) is not None
    assert coppock.calcular(dias[:30] + dias[31:]) is None
