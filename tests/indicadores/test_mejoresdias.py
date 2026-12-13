"""Tests de /mejoresdias."""

from datetime import date, timedelta

import pytest

from crypto_tracker.avisos.alerts import formatear_mejores_dias
from crypto_tracker.indicadores.mejoresdias import calcular, interpretar
from crypto_tracker.nucleo.periodo import PeriodoError

HOY = date(2026, 12, 13)


def _dias(cambios):
    """Empieza en 100 y cada día cambia ese %. El último es hoy."""
    precios = [100.0]
    for c in cambios:
        precios.append(precios[-1] * (1 + c / 100))
    n = len(precios)
    return [(HOY - timedelta(days=n - 1 - i), p) for i, p in enumerate(precios)]


# 30 días planos, cinco buenos y uno malo.
CAMBIOS = [0] * 15 + [10, 10, 10, 10, 10, -20] + [0] * 15


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("btc", ("bitcoin", 365 * 24)),
        ("btc 90d", ("bitcoin", 90 * 24)),
        ("90d", ("", 90 * 24)),
        ("", ("", 365 * 24)),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize(
    "argumento,dice", [("btc eth", "Escríbelo así"), ("btc 7d", "De 30 días")]
)
def test_interpretar_mal(argumento, dice):
    with pytest.raises(PeriodoError, match=dice):
        interpretar(argumento)


def test_calcular():
    m = calcular(_dias(CAMBIOS))

    assert m.total == pytest.approx((1.1**5 * 0.8 - 1) * 100)
    assert m.sin_mejores == pytest.approx(-20)
    assert m.sin_peores == pytest.approx((1.1**5 - 1) * 100)
    assert len(m.mejores) == 5
    assert m.dias == 36


def test_si_solo_ha_bajado_no_hay_mejores():
    m = calcular(_dias([-1] * 30))

    assert m.mejores == ()
    assert m.sin_mejores == m.total


def test_el_salto_de_un_hueco_no_es_un_dia():
    dias = _dias(CAMBIOS)
    # Sin el día de antes del primer +10%, ese salto es de dos días.
    del dias[15]

    assert len(calcular(dias).mejores) == 4


def test_con_pocos_dias():
    assert calcular(_dias([1] * 29)) is None
    assert calcular([]) is None


def test_formatear():
    texto = formatear_mejores_dias(
        "bitcoin", calcular(_dias(CAMBIOS)), 365 * 24, "eur", HOY - timedelta(days=36)
    )

    assert "Aguantando: 🔺 <b>+28,8%</b> · €1.000 → €1.288" in texto
    assert "Sin sus 5 mejores días: 🔻 <b>-20,0%</b> · €1.000 → €800" in texto
    assert "Solo tengo precios desde el 07/11/2026" in texto


def test_formatear_si_no_subio_ningun_dia():
    texto = formatear_mejores_dias("bitcoin", calcular(_dias([-1] * 30)), 720, "eur")

    assert "No ha subido ningún día" in texto
    assert "Sin sus" not in texto
