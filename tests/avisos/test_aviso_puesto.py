import json
from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.aviso_puesto import (
    AvisoPuesto,
    AvisoPuestoError,
    a_texto,
    de_texto,
    interpretar,
    poner,
    salta,
    sin,
    toca_mirar,
)

AHORA = datetime(2026, 12, 17, 10, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("", (None, None)),
        ("sol", ("solana", None)),
        ("sol avisa 10", ("solana", 10)),
        ("SOL avísame #20", ("solana", 20)),
        ("sol avisa no", ("solana", False)),
        ("sol no", ("solana", False)),
    ],
)
def test_lo_que_entiende(texto, esperado):
    assert interpretar(texto) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "sol 10",
        "sol avisa",
        "sol avisa 0",
        "sol avisa 2.5",
        "sol avisa 5000",
        "sol avisa 10 20",
    ],
)
def test_lo_que_no(texto):
    with pytest.raises(AvisoPuestoError):
        interpretar(texto)


def test_espera_hacia_donde_toca():
    fuera = poner([], "solana", 5, 6, AHORA)
    dentro = poner(fuera, "solana", 10, 6, AHORA)  # la pisa: una por cripto

    assert fuera[0].entra
    assert dentro == [AvisoPuesto("solana", 10, False, AHORA)]
    assert sin(dentro, "solana") == []


@pytest.mark.parametrize(
    "entra, puesto, esperado",
    [
        (True, 11, False),
        (True, 10, True),
        (False, 10, False),
        (False, 11, True),
        (True, None, False),
    ],
)
def test_cuando_salta(entra, puesto, esperado):
    assert salta(AvisoPuesto("solana", 10, entra, AHORA), puesto) is esperado


def test_cada_seis_horas():
    assert toca_mirar(None, AHORA)
    assert not toca_mirar(AHORA, AHORA + timedelta(hours=5))
    assert toca_mirar(AHORA, AHORA + timedelta(hours=6))


def test_se_guarda_y_se_lee():
    lista = [
        AvisoPuesto("solana", 10, True, AHORA),
        AvisoPuesto("tron", 20, False, AHORA),
    ]

    assert de_texto(a_texto(lista, AHORA)) == (lista, AHORA)
    assert de_texto(a_texto(lista, None)) == (lista, None)


def test_lo_roto_no_rompe():
    assert de_texto("{") == ([], None)
    bien = ["tron", 5, False, AHORA.isoformat()]
    roto = json.dumps({"mirado": None, "avisos": [["solana", "diez", True, "x"], bien]})
    assert de_texto(roto)[0] == [AvisoPuesto("tron", 5, False, AHORA)]
