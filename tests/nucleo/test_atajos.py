"""Tests de /atajo."""

import pytest

from crypto_tracker.nucleo.atajos import (
    Atajo,
    AtajoError,
    a_texto,
    con,
    de_texto,
    interpretar,
    para_quitar,
)

REPASO = Atajo("repaso", ("/cartera", "/alertas"))


@pytest.mark.parametrize(
    "argumento",
    [
        "repaso = /cartera + /alertas",
        "repaso /cartera + /alertas",
        "/Repaso= /cartera +/alertas",
    ],
)
def test_interpretar(argumento):
    assert interpretar(argumento) == REPASO


def test_el_mas_de_un_porcentaje_no_separa():
    a = interpretar("sube = /alerta btc +10% + /precio btc")
    assert a.comandos == ("/alerta btc +10%", "/precio btc")


@pytest.mark.parametrize(
    "argumento",
    [
        "",
        "repaso",
        "repaso = cartera",
        "añil = /cartera",
        "n = /a +/a +/a +/a +/a +/a",
    ],
)
def test_interpretar_mal(argumento):
    with pytest.raises(AtajoError):
        interpretar(argumento)


def test_para_quitar():
    assert para_quitar("quitar repaso") == "repaso"
    assert para_quitar("/repaso no") == "repaso"
    assert para_quitar("repaso = /cartera") is None


def test_uno_con_el_mismo_nombre_lo_cambia():
    nuevo = Atajo("repaso", ("/status",))
    assert con([REPASO], nuevo) == [nuevo]


def test_se_guarda_y_se_lee():
    assert de_texto(a_texto([REPASO])) == [REPASO]
    assert de_texto(None) == []
    assert de_texto("[roto") == []
