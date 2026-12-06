"""Tests de /alerta btc media200."""

from datetime import datetime, timezone

import pytest

from crypto_tracker.avisos.alerta_media import (
    AlertaMedia,
    AlertaMediaError,
    cruzada,
    es_media,
    guardar,
    interpretar,
    leer,
    poner,
    sin,
)

AHORA = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "argumento,si",
    [("btc media200", True), ("eth MEDIA50d", True), ("btc 70000", False)],
)
def test_es_media(argumento, si):
    assert es_media(argumento) is si


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("btc media200", ("bitcoin", 200, False)),
        ("ETH media50d", ("ethereum", 50, False)),
        ("btc media200 no", ("bitcoin", 200, True)),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize(
    "argumento", ["media200", "btc media3", "btc media400", "btc media200 ya", "btc x"]
)
def test_interpretar_mal_escrito(argumento):
    with pytest.raises(AlertaMediaError):
        interpretar(argumento)


def test_espera_el_lado_contrario_al_de_ahora():
    debajo = poner("bitcoin", 200, 90.0, 100.0, AHORA)
    encima = poner("bitcoin", 200, 110.0, 100.0, AHORA)

    assert debajo.sube and not encima.sube
    assert not cruzada(debajo, 99.0, 100.0)
    assert cruzada(debajo, 100.5, 100.0)
    assert cruzada(encima, 99.0, 100.0)
    assert not cruzada(encima, 100.0, 100.0)


def test_guardar_leer_y_quitar():
    lista = [
        AlertaMedia("bitcoin", 200, True, AHORA),
        AlertaMedia("ethereum", 50, False, AHORA),
    ]

    assert leer(guardar(lista)) == lista
    assert sin(lista, "bitcoin", 200) == lista[1:]


@pytest.mark.parametrize("texto", ["", "{", "{}", '[["bitcoin", "x", true, "ayer"]]'])
def test_leer_algo_roto(texto):
    assert leer(texto) == []
