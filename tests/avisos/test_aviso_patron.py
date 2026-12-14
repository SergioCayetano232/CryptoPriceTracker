"""Tests de /patron ... avisa."""

from datetime import date

import pytest

from crypto_tracker.avisos import aviso_patron
from crypto_tracker.avisos.aviso_patron import AvisoPatronError


@pytest.mark.parametrize(
    "texto, sale",
    [
        ("btc avisa", ("bitcoin", True)),
        ("btc 1d avísame", ("bitcoin", True)),
        ("eth avisa no", ("ethereum", False)),
        ("avisa", (None, True)),
    ],
)
def test_interpretar(texto, sale):
    assert aviso_patron.es_aviso(texto)
    assert aviso_patron.interpretar(texto) == sale


@pytest.mark.parametrize(
    "texto, dice",
    [
        ("btc 4h avisa", "velas de un día"),
        ("btc eth avisa", "De una en una"),
        ("avisa no", "De una en una"),
    ],
)
def test_interpretar_mal(texto, dice):
    with pytest.raises(AvisoPatronError, match=dice):
        aviso_patron.interpretar(texto)


def test_sin_avisa_es_el_de_siempre():
    assert not aviso_patron.es_aviso("btc 4h")


def test_guardar_y_leer():
    miradas = {"bitcoin": date(2026, 12, 14), "solana": date(2026, 12, 13)}

    assert aviso_patron.leer(aviso_patron.guardar(miradas)) == miradas


@pytest.mark.parametrize("texto", ["nada", "[1]", '{"bitcoin": 3}', '{"a": "ayer"}'])
def test_leer_tira_lo_que_no_entiende(texto):
    assert aviso_patron.leer(texto) == {}
