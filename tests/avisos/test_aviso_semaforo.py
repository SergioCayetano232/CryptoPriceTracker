"""Tests de /semaforo ... avisa."""

from datetime import date

import pytest

from crypto_tracker.avisos import aviso_semaforo
from crypto_tracker.avisos.aviso_semaforo import AvisoSemaforo, AvisoSemaforoError
from crypto_tracker.indicadores.semaforo import AMBAR, ROJO, VERDE

HOY = date(2026, 12, 14)


@pytest.mark.parametrize(
    "texto, sale",
    [
        ("btc avisa", ("bitcoin", True)),
        ("avísame eth", ("ethereum", True)),
        ("btc avisa no", ("bitcoin", False)),
        ("avisa", (None, True)),
    ],
)
def test_interpretar(texto, sale):
    assert aviso_semaforo.es_aviso(texto)
    assert aviso_semaforo.interpretar(texto) == sale


@pytest.mark.parametrize("texto", ["btc eth avisa", "avisa no"])
def test_interpretar_mal(texto):
    with pytest.raises(AvisoSemaforoError):
        aviso_semaforo.interpretar(texto)


def test_sin_avisa_es_el_semaforo_de_siempre():
    assert not aviso_semaforo.es_aviso("btc")
    assert not aviso_semaforo.es_aviso("")


def test_solo_avisa_al_cambiar_de_color():
    a = AvisoSemaforo("bitcoin", AMBAR)

    assert aviso_semaforo.revisar(a, AMBAR, HOY) == (
        False,
        AvisoSemaforo("bitcoin", AMBAR, HOY),
    )
    assert aviso_semaforo.revisar(a, VERDE, HOY) == (
        True,
        AvisoSemaforo("bitcoin", VERDE, HOY),
    )


def test_la_primera_luz_se_apunta_sin_avisar():
    a = AvisoSemaforo("bitcoin")

    assert aviso_semaforo.revisar(a, ROJO, HOY) == (
        False,
        AvisoSemaforo("bitcoin", ROJO, HOY),
    )


def test_sin_luz_se_queda_la_de_antes():
    a = AvisoSemaforo("bitcoin", VERDE)

    assert aviso_semaforo.revisar(a, None, HOY) == (
        False,
        AvisoSemaforo("bitcoin", VERDE, HOY),
    )


def test_una_por_cripto_y_se_guardan():
    lista = aviso_semaforo.poner(
        [AvisoSemaforo("bitcoin", AMBAR)], AvisoSemaforo("bitcoin", VERDE, HOY)
    )
    lista = aviso_semaforo.poner(lista, AvisoSemaforo("solana"))

    assert aviso_semaforo.leer(aviso_semaforo.guardar(lista)) == [
        AvisoSemaforo("bitcoin", VERDE, HOY),
        AvisoSemaforo("solana"),
    ]
    assert aviso_semaforo.sin(lista, "bitcoin") == [AvisoSemaforo("solana")]


@pytest.mark.parametrize("texto", ["nada", "3", '[["bitcoin", "verde"]]', "[[1,2,3]]"])
def test_leer_tira_lo_que_no_entiende(texto):
    assert aviso_semaforo.leer(texto) == []
