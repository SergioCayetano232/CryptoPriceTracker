"""Tests de /miedo avisa."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.aviso_miedo import (
    AvisoMiedoError,
    Estado,
    guardar,
    interpretar,
    leer,
    revisar,
    toca_mirar,
)

AHORA = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("", None),
        ("avisa", Estado(20, 80)),
        ("AVISA 25 75", Estado(25, 75)),
        ("avísame 10", Estado(10, 90)),
        ("avisa 15 85", Estado(15, 85)),
        ("avisa no", False),
        ("no", False),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize(
    "argumento",
    ["hola", "avisa mucho", "avisa 80 20", "avisa 0 80", "avisa 20 100", "avisa 1 2 3"],
)
def test_interpretar_mal_escrito(argumento):
    with pytest.raises(AvisoMiedoError):
        interpretar(argumento)


def test_avisa_al_entrar_en_miedo_y_no_repite():
    e = Estado(20, 80)

    zona, e = revisar(e, 18)
    assert zona == "miedo"
    zona, e = revisar(e, 12)
    assert zona is None
    # Un 21 justo al borde no cuenta como salir: si no, el 20 de mañana repetiría.
    zona, e = revisar(e, 21)
    zona, e = revisar(e, 20)
    assert zona is None


def test_vuelve_a_avisar_si_sale_de_verdad_y_vuelve():
    _, e = revisar(Estado(20, 80), 15)

    _, e = revisar(e, 40)
    zona, _ = revisar(e, 19)

    assert e.zona is None
    assert zona == "miedo"


def test_de_miedo_a_codicia_avisa_las_dos():
    _, e = revisar(Estado(20, 80), 15)

    zona, e = revisar(e, 85)

    assert (zona, e.zona) == ("codicia", "codicia")


def test_en_medio_no_avisa():
    assert revisar(Estado(20, 80), 50) == (None, Estado(20, 80))


def test_mira_como_mucho_cada_hora():
    assert toca_mirar(Estado(), AHORA)
    e = Estado(mirado=AHORA)
    assert not toca_mirar(e, AHORA + timedelta(minutes=59))
    assert toca_mirar(e, AHORA + timedelta(hours=1))


def test_guardar_y_leer():
    e = Estado(25, 75, "miedo", AHORA)

    assert leer(guardar(e)) == e
    assert leer(guardar(Estado())) == Estado()


@pytest.mark.parametrize("texto", ["", "{", '{"abajo": "x"}', "[]"])
def test_leer_algo_roto(texto):
    assert leer(texto) is None
