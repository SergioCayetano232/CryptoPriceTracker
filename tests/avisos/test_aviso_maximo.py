from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.aviso_maximo import (
    AvisoMaximo,
    AvisoMaximoError,
    guardar,
    interpretar,
    leer,
    revisar,
    toca_mirar,
)
from crypto_tracker.indicadores.maximo import Maximo

AHORA = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)
A = AvisoMaximo("bitcoin", "eur", 100.0)


def _m(precio, maximo, horas=0):
    return Maximo("bitcoin", precio, maximo, AHORA - timedelta(hours=horas))


def test_interpretar():
    assert interpretar("btc avisa") == ("bitcoin", True)
    assert interpretar("BTC avisa no") == ("bitcoin", False)
    assert interpretar("avisa") == (None, True)


@pytest.mark.parametrize("texto", ["btc avisa 5", "avisa btc", "btc eth avisa"])
def test_interpretar_lo_que_no_vale(texto):
    with pytest.raises(AvisoMaximoError):
        interpretar(texto)


def test_toca_mirar_solo_al_pasar_el_maximo():
    assert not toca_mirar(A, None, "eur", AHORA)
    assert not toca_mirar(A, 100.0, "eur", AHORA)
    assert toca_mirar(A, 100.1, "eur", AHORA)


def test_un_maximo_reciente_avisa_aunque_ya_haya_bajado():
    avisa, nuevo = revisar(A, _m(101, 110, horas=3), "eur", AHORA)

    assert avisa
    assert (nuevo.maximo, nuevo.avisado) == (110, AHORA)


def test_uno_de_hace_dias_se_apunta_sin_avisar():
    avisa, nuevo = revisar(A, _m(101, 110, horas=72), "eur", AHORA)

    assert not avisa
    assert (nuevo.maximo, nuevo.avisado) == (110, None)


def test_si_coingecko_no_lo_confirma_no_avisa():
    avisa, nuevo = revisar(A, _m(99, 100), "eur", AHORA)

    assert not avisa
    assert not toca_mirar(nuevo, 105, "eur", AHORA + timedelta(minutes=30))


def test_al_cambiar_de_moneda_empieza_de_cero():
    assert toca_mirar(A, 50, "usd", AHORA)
    avisa, nuevo = revisar(A, _m(90, 120), "usd", AHORA)

    assert not avisa
    assert (nuevo.moneda, nuevo.maximo) == ("usd", 120)


def test_guardar_y_leer():
    lista = [A, AvisoMaximo("solana", "usd", 290.5, AHORA, AHORA)]

    assert leer(guardar(lista)) == lista
    assert leer("no es json") == []
    assert leer('[["bitcoin"], 3]') == []
