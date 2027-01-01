from datetime import date, timedelta

import pytest

from crypto_tracker.inversion import alfa

CAMBIOS = [2, -1, 3, -2, 1] * 8  # en %


def _serie(cambios, extra=0.0):
    valor, serie = 100.0, [(date(2026, 10, 1), 100.0)]
    for c in cambios:
        valor *= 1 + (c + extra) / 100
        serie.append((serie[-1][0] + timedelta(days=1), valor))
    return serie


def test_igual_que_bitcoin_no_hay_alfa():
    a = alfa.calcular(_serie(CAMBIOS), _serie(CAMBIOS))

    assert a.beta == pytest.approx(1)
    assert a.alfa == pytest.approx(0)
    assert (a.lado, a.dias) == ("igual", 41)


def test_lo_que_suma_de_mas_cada_dia():
    a = alfa.calcular(_serie(CAMBIOS, 0.5), _serie(CAMBIOS))

    assert a.beta == pytest.approx(1)
    assert a.alfa == pytest.approx(a.gana - a.bitcoin)
    assert a.lado == "mejor"
    assert alfa.calcular(_serie(CAMBIOS, -0.5), _serie(CAMBIOS)).lado == "peor"


def test_moverse_el_doble_no_es_hacerlo_mejor():
    a = alfa.calcular(_serie([c * 2 for c in CAMBIOS]), _serie(CAMBIOS))

    assert a.beta == pytest.approx(2)
    assert a.tocaba == pytest.approx(a.bitcoin * 2)


def test_solo_los_dias_en_comun():
    btc = _serie(CAMBIOS)

    assert alfa.calcular(_serie(CAMBIOS)[:35], btc).dias == 35
    assert alfa.calcular(_serie(CAMBIOS)[:20], btc) is None
    # Todo en estables: no se mueve y no hay con qué comparar.
    assert alfa.calcular([(d, 100.0) for d, _ in btc], btc) is None
