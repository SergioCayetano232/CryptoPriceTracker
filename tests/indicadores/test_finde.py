"""Tests de /finde."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores.finde import calcular, interpretar
from crypto_tracker.nucleo.periodo import PeriodoError

LUNES = date(2026, 9, 7)


def _dias(semanas, entre_semana, sabado, domingo):
    """Cada día multiplica el precio de ayer por lo que toque."""
    dias, precio = [], 100.0
    for i in range(semanas * 7):
        dia = LUNES + timedelta(days=i)
        # Sube y baja lo mismo, para que no se vaya de madre.
        if dia.weekday() < 5:
            precio *= 1 + entre_semana if dia.weekday() % 2 else 1 / (1 + entre_semana)
        else:
            precio *= sabado if dia.weekday() == 5 else domingo
        dias.append((dia, precio))
    return dias


def test_se_mueve_menos_en_finde():
    f = calcular(_dias(5, 0.04, 1.01, 1.01))

    assert f.findes == 5
    assert f.mueve_finde == pytest.approx(1)
    assert f.mueve_semana == pytest.approx(3.9, abs=0.1)
    assert f.cuanto == "menos"
    assert f.suben == 5
    assert f.tipico == pytest.approx(2.01)
    assert f.ultimo == (LUNES + timedelta(days=33), pytest.approx(2.01))
    assert f.desde == LUNES


def test_se_mueve_mas_y_baja():
    f = calcular(_dias(4, 0.01, 0.95, 1.0))

    assert f.cuanto == "más"
    assert f.suben == 0
    assert f.tipico == pytest.approx(-5)


def test_igual_y_quieta():
    assert calcular(_dias(4, 0.02, 1.02, 1 / 1.02)).cuanto == "igual"
    quieta = calcular(_dias(4, 0, 1, 1))
    assert (quieta.cuanto, quieta.diferencia) == ("igual", None)


def test_hacen_falta_cuatro_findes_enteros():
    dias = _dias(4, 0.02, 1.01, 1.01)

    assert calcular(dias) is not None
    # Sin el último domingo, quedan tres.
    assert calcular(dias[:-1]) is None
    assert calcular([]) is None


def test_interpretar():
    assert interpretar("btc") == ("bitcoin", 90 * 24)
    assert interpretar("60d") == ("", 60 * 24)
    with pytest.raises(PeriodoError):
        interpretar("btc eth")
