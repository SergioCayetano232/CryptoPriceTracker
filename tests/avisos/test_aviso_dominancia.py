"""Tests de /dominancia avisa."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.aviso_dominancia import (
    AvisoDominancia,
    AvisoDominanciaError,
    a_texto,
    de_texto,
    interpretar,
    poner,
    salta,
)
from crypto_tracker.indicadores.dominancia import Foto

AHORA = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def _foto(bitcoin, horas=24):
    return Foto(AHORA + timedelta(hours=horas), bitcoin, None, None)


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("", None),
        ("avisa 60", 60.0),
        ("AVISA 57,5%", 57.5),
        ("avísame 55", 55.0),
        ("avisa no", False),
        ("no", False),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize(
    "argumento", ["hola", "avisa", "avisa mucho", "avisa 0", "avisa 100", "avisa 1 2"]
)
def test_interpretar_mal_escrito(argumento):
    with pytest.raises(AvisoDominanciaError):
        interpretar(argumento)


def test_poner_mira_hacia_donde_esperar():
    assert poner(60, 57.3, AHORA) == AvisoDominancia(60, True, AHORA)
    assert not poner(55, 57.3, AHORA).sube


def test_poner_justo_donde_esta_no_vale():
    with pytest.raises(AvisoDominanciaError):
        poner(57.3, 57.31, AHORA)


def test_salta_al_cruzar_hacia_su_lado():
    a = AvisoDominancia(60, True, AHORA)

    assert not salta(a, _foto(59.9))
    assert salta(a, _foto(60.0))
    assert not salta(AvisoDominancia(55, False, AHORA), _foto(56))
    assert salta(AvisoDominancia(55, False, AHORA), _foto(54.2))


def test_las_fotos_de_antes_de_ponerlo_no_cuentan():
    a = AvisoDominancia(60, True, AHORA)

    assert not salta(a, _foto(65, horas=-1))
    assert not salta(a, None)


def test_texto_va_y_vuelve():
    a = AvisoDominancia(57.5, False, AHORA)

    assert de_texto(a_texto(a)) == a


@pytest.mark.parametrize("texto", ["", "x|sube|ayer", "60|sube"])
def test_texto_roto(texto):
    assert de_texto(texto) is None
