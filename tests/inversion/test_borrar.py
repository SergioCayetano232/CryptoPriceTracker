from datetime import datetime

import pytest

from crypto_tracker.inversion import borrar
from crypto_tracker.inversion.movimientos import Movimiento, MovimientoError


def _mov(tipo="compra", coste=1188.8, nota=None):
    cuando = datetime(2026, 11, 2, 12).astimezone()
    return Movimiento(12, "bitcoin", tipo, 0.02, coste, None, cuando, nota, None, None)


@pytest.mark.parametrize(
    "texto, sale",
    [
        ("12", (12, None)),
        ("#12", (12, None)),
        ("12 Sí", (12, True)),
        ("12 no", (12, False)),
    ],
)
def test_interpretar(texto, sale):
    assert borrar.interpretar(texto) == sale


@pytest.mark.parametrize("texto", ["", "btc", "12 13", "12 si ya", "-3"])
def test_interpretar_mal(texto):
    with pytest.raises(MovimientoError, match="/borrar 12"):
        borrar.interpretar(texto)


def test_para_volver_a_apuntarlo():
    compra = borrar.para_volver(_mov(nota="por el halving"))
    assert compra == "/compra bitcoin 0.02 1188.8 el 02/11/2026 por el halving"
    traspaso = borrar.para_volver(_mov("traspaso", None))
    assert traspaso == "/traspaso bitcoin 0.02 el 02/11/2026"


def test_no_hay_vuelta_si_no_quedaria_igual():
    assert borrar.para_volver(_mov(coste=None)) is None
    assert borrar.para_volver(_mov("recompensa")) is None
