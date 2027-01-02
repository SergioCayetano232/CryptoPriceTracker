"""Tests de /zonas."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import zonas
from crypto_tracker.nucleo.periodo import PeriodoError


def _dias(*precios):
    return [(date(2026, 11, 1) + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_reparte_todos_los_dias_en_zonas_redondas():
    precios = [100, 101, 119, 120, 139.99, 155, 101]

    z = zonas.calcular(_dias(*precios), 130)

    assert sum(s.dias for s in z.zonas) == len(precios)
    assert (z.zonas[0].desde, z.zonas[0].hasta) == (100, 110)
    assert [s.dias for s in z.zonas] == [3, 1, 1, 1, 0, 1]
    assert z.mayor == z.zonas[0]
    assert z.debajo == 5


@pytest.mark.parametrize("bajo, alto", [(3e-6, 9e-6), (0.1, 0.9), (40000, 130000)])
def test_nunca_salen_mas_zonas_de_la_cuenta(bajo, alto):
    precios = [bajo + (alto - bajo) * i / 29 for i in range(30)]

    z = zonas.calcular(_dias(*precios), alto)

    assert 3 <= len(z.zonas) <= zonas.TOPE
    assert sum(s.dias for s in z.zonas) == 30


def test_una_que_no_se_mueve_cabe_en_una_zona():
    z = zonas.calcular(_dias(*[1.0] * 10), 1.0)

    assert [s.dias for s in z.zonas] == [10]
    assert z.es_la_de_ahora(z.zonas[0])


def test_con_pocos_dias_no_hay_zonas():
    assert zonas.calcular(_dias(1, 2, 3), 2) is None


def test_lo_que_se_escribe():
    assert zonas.interpretar("btc 30d") == ("bitcoin", 720)
    assert zonas.interpretar("") == ("", zonas.POR_DEFECTO)
    for mal in ("btc eth", "btc 3d"):
        with pytest.raises(PeriodoError):
            zonas.interpretar(mal)
