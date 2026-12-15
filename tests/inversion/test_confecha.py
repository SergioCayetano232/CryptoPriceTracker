"""Tests de la fecha de /compra y /venta."""

from datetime import date, datetime

import pytest

from crypto_tracker.inversion.confecha import momento, separar
from crypto_tracker.inversion.movimientos import MovimientoError

HOY = date(2026, 12, 15)
UNO = date(2026, 12, 1)


@pytest.mark.parametrize(
    "texto, sale",
    [
        ("btc 0.01 600 el 01/12", ("btc 0.01 600", UNO)),
        ("btc 0.01 el 01/12", ("btc 0.01", UNO)),
        ("btc 0.01 @60000 El 1-12-2026", ("btc 0.01 @60000", UNO)),
        ("btc 0.01 600 ayer", ("btc 0.01 600", date(2026, 12, 14))),
        ("btc todo el 01/12", ("btc todo", UNO)),
        ("btc 0.01 600 el 01/12 por el halving", ("btc 0.01 600 por el halving", UNO)),
        ("btc 0.01 600 com 1 el 01/12 dip", ("btc 0.01 600 com 1 dip", UNO)),
        ("btc 0.01 600 el 01/12 com 1", ("btc 0.01 600 com 1", UNO)),
        # Sin año y aún sin llegar, es la del año pasado
        ("btc 0.01 600 el 20/12", ("btc 0.01 600", date(2025, 12, 20))),
    ],
)
def test_separar(texto, sale):
    assert separar(texto, HOY) == sale


@pytest.mark.parametrize(
    "texto",
    [
        "btc",
        "btc 0.01",
        "btc 0.01 600",
        "btc 0.01 600 com 1",
        "btc 0.01 600 el halving",
        "btc 0.01 600 el",
        "btc 0.01 600 lo vendo el 25/12",
    ],
)
def test_lo_que_no_es_una_fecha_se_queda_igual(texto):
    assert separar(texto, HOY) == (texto, None)


def test_una_fecha_que_no_vale():
    with pytest.raises(MovimientoError, match="todavía no"):
        separar("btc 0.01 600 el 20/12/2026", HOY)
    with pytest.raises(MovimientoError, match="no existe"):
        separar("btc 0.01 600 el 31/02", HOY)


def test_momento():
    assert momento(None, HOY) is None
    assert momento(HOY, HOY) is None
    local = momento(UNO, HOY).astimezone()
    assert local.replace(tzinfo=None) == datetime(2026, 12, 1, 12)
