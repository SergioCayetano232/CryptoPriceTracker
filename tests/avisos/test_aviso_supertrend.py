from datetime import date, timedelta

import pytest

from crypto_tracker.avisos.aviso_supertrend import (
    AvisoSupertrend,
    AvisoSupertrendError,
    guardar,
    interpretar,
    leer,
    revisar,
)
from crypto_tracker.indicadores.supertrend import Supertrend

HOY = date(2026, 12, 16)
A = AvisoSupertrend("bitcoin", True, HOY - timedelta(days=1))


def _s(sube):
    return Supertrend(100.0, sube, 110.0, None, HOY - timedelta(days=40), 50)


def test_interpretar():
    assert interpretar("btc avisa") == ("bitcoin", True)
    assert interpretar("btc avísame") == ("bitcoin", True)
    assert interpretar("btc avisa no") == ("bitcoin", False)
    assert interpretar("avisa") == (None, True)


@pytest.mark.parametrize("texto", ["btc eth avisa", "avisa no"])
def test_interpretar_lo_que_no_vale(texto):
    with pytest.raises(AvisoSupertrendError):
        interpretar(texto)


def test_solo_avisa_si_cambia_de_lado():
    assert revisar(A, _s(True), HOY) == (False, AvisoSupertrend("bitcoin", True, HOY))
    assert revisar(A, _s(False), HOY) == (True, AvisoSupertrend("bitcoin", False, HOY))


def test_si_faltan_dias_se_queda_con_lo_de_antes():
    assert revisar(A, None, HOY) == (False, AvisoSupertrend("bitcoin", True, HOY))


def test_guardar_y_leer():
    lista = [A, AvisoSupertrend("solana", False, HOY)]

    assert leer(guardar(lista)) == lista
    assert leer("no es json") == []
    assert leer('[["bitcoin"], 3, ["solana", true, "ayer"]]') == []
