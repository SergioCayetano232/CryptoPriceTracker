"""Tests de /racha ... avisa."""

from datetime import date

import pytest

from crypto_tracker.avisos import aviso_racha
from crypto_tracker.avisos.aviso_racha import AvisoRacha, AvisoRachaError
from crypto_tracker.indicadores.racha import Racha

HOY = date(2026, 12, 9)


def _racha(dias, sube=True, desde=date(2026, 12, 1)):
    return Racha(sube, dias, desde, 100.0, 110.0, True)


@pytest.mark.parametrize(
    "texto, sale",
    [
        ("btc avisa 5", ("bitcoin", 5)),
        ("eth avisa", ("ethereum", aviso_racha.POR_DEFECTO)),
        ("sol avisa 7d", ("solana", 7)),
        ("btc avisa no", ("bitcoin", None)),
        ("avisa", (None, None)),
    ],
)
def test_interpretar(texto, sale):
    assert aviso_racha.interpretar(texto) == sale


@pytest.mark.parametrize(
    "texto", ["btc 5", "btc avisa mucho", "btc avisa 2", "btc avisa 40"]
)
def test_interpretar_mal(texto):
    with pytest.raises(AvisoRachaError):
        aviso_racha.interpretar(texto)


def test_avisa_una_vez_por_racha():
    a = AvisoRacha("bitcoin", 5)

    assert aviso_racha.revisar(a, _racha(4)) is None
    avisado = aviso_racha.revisar(a, _racha(5))
    assert avisado.avisada == "sube:2026-12-01"
    # La misma racha, un día más larga: ya avisé
    assert aviso_racha.revisar(avisado, _racha(6)) is None
    # Otra racha, para abajo: vuelve a avisar
    otra = _racha(5, sube=False, desde=date(2026, 12, 10))
    assert aviso_racha.revisar(avisado, otra).avisada == "baja:2026-12-10"
    assert aviso_racha.revisar(a, None) is None


def test_sin_el_dia_de_hoy():
    dias = [(date(2026, 12, 7), 1.0), (date(2026, 12, 8), 2.0), (HOY, 3.0)]

    assert aviso_racha.cerrados(dias, HOY) == dias[:2]


def test_poner_quitar_guardar_y_leer():
    lista = aviso_racha.poner([AvisoRacha("bitcoin", 5, "sube:x")], "bitcoin", 7)
    lista = aviso_racha.poner(lista, "solana", 3)

    assert lista == [AvisoRacha("bitcoin", 7), AvisoRacha("solana", 3)]
    assert aviso_racha.leer(aviso_racha.guardar(lista)) == lista
    assert aviso_racha.sin(lista, "bitcoin") == [AvisoRacha("solana", 3)]
    assert aviso_racha.leer("esto no es json") == []
    assert aviso_racha.leer('[["bitcoin", "x", null], ["sol", 3, null]]') == [
        AvisoRacha("sol", 3)
    ]
