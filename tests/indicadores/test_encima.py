from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import encima
from crypto_tracker.nucleo.periodo import PeriodoError

PRIMERO = date(2026, 12, 1)


def _dias(*precios):
    """None es un día sin precio."""
    return [
        (PRIMERO + timedelta(days=i), float(p))
        for i, p in enumerate(precios)
        if p is not None
    ]


def test_cuenta_los_dias_y_la_racha():
    e = encima.calcular(_dias(50, 61, 62, 60, 59, 63, 58, 57), 60)

    assert (e.encima, e.contados, e.parte) == (4, 8, 50)
    assert (e.larga.desde.day, e.larga.hasta.day, e.larga.dias) == (2, 4, 3)
    assert (e.arriba, e.ahora.dias) == (False, 2)


def test_un_hueco_corta_la_racha():
    e = encima.calcular(_dias(61, 61, None, 61), 60)

    assert e.larga.dias == 2
    assert (e.arriba, e.ahora.dias) == (True, 1)


def test_con_empate_la_mas_nueva():
    assert encima.calcular(_dias(61, 50, 61), 60).larga.desde.day == 3


def test_nunca_por_encima_y_sin_dias():
    e = encima.calcular(_dias(50, 51), 60)

    assert (e.encima, e.larga, e.ahora.dias) == (0, None, 2)
    assert encima.calcular([], 60) is None


def test_interpretar():
    assert encima.interpretar("btc 60k") == ("bitcoin", 60000, encima.MAXIMO)
    assert encima.interpretar("eth 2.500 € 90d") == ("ethereum", 2500, 90 * 24)
    for mal in ("btc", "btc caro", "btc 0", "btc 60000 ayer"):
        with pytest.raises(encima.EncimaError):
            encima.interpretar(mal)
    with pytest.raises(PeriodoError):
        encima.interpretar("btc 60000 900d")
