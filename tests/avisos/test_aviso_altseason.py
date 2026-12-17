"""Tests de /altseason avisa."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.aviso_altseason import (
    AvisoAltseasonError,
    Estado,
    guardar,
    interpretar,
    leer,
    revisar,
    toca_mirar,
)

AHORA = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("", None),
        ("avisa", True),
        ("AVÍSAME", True),
        ("avisa no", False),
        ("no", False),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize("argumento", ["hola", "avisa 75", "avisa ya mismo"])
def test_interpretar_mal_escrito(argumento):
    with pytest.raises(AvisoAltseasonError):
        interpretar(argumento)


def test_avisa_al_entrar_y_no_mientras_sigue():
    zona, e = revisar(Estado(), 78)
    assert zona == "altcoins"

    zona, e = revisar(e, 72)
    assert zona is None and e.zona == "altcoins"


def test_tiene_que_alejarse_para_volver_a_avisar():
    # 72 no basta para darla por acabada: 75, 72, 76 sería avisar dos veces.
    _, e = revisar(Estado("altcoins"), 72)
    assert revisar(e, 76)[0] is None

    _, e = revisar(Estado("altcoins"), 60)
    assert e.zona is None
    assert revisar(e, 76)[0] == "altcoins"


def test_tambien_la_temporada_de_bitcoin():
    zona, e = revisar(Estado(), 25)
    assert zona == "bitcoin"
    assert revisar(e, 28)[1].zona == "bitcoin"
    assert revisar(e, 31)[1].zona is None


def test_lo_mira_una_vez_al_dia():
    e = Estado(mirado=AHORA)

    assert toca_mirar(Estado(), AHORA)
    assert not toca_mirar(e, AHORA + timedelta(hours=23))
    assert toca_mirar(e, AHORA + timedelta(hours=24))


def test_guardar_y_leer():
    e = Estado("bitcoin", AHORA)

    assert leer(guardar(e)) == e
    assert leer(guardar(Estado())) == Estado()


@pytest.mark.parametrize("texto", ["", "{", '{"zona": "luna"}', "[]"])
def test_lo_roto_no_se_lee(texto):
    assert leer(texto) is None
