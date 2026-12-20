"""Tests de /meta."""

import pytest

from crypto_tracker.avisos.alerts import formatear_meta, formatear_meta_cripto
from crypto_tracker.inversion.meta import (
    Meta,
    MetaCripto,
    MetaError,
    criptos_a_texto,
    criptos_de_texto,
    de_cripto,
    interpretar,
)


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("10000", 10000),
        ("10k", 10000),
        ("10.000", 10000),
        ("10.000 €", 10000),
        ("2500,50€", 2500.5),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize("argumento", ["", "mucho", "0", "-5", "10 20"])
def test_interpretar_mal(argumento):
    with pytest.raises(MetaError, match="/meta 10000"):
        interpretar(argumento)


def test_cuentas():
    m = Meta(2500, 10000)

    assert m.falta == 7500
    assert m.cambio == pytest.approx(300)
    assert m.veces == 4
    assert m.hecho == 25


def test_pasada_la_meta_la_barra_no_se_sale():
    assert Meta(12000, 10000).hecho == 100


def test_formatear():
    texto = formatear_meta(Meta(2500, 10000), "eur")

    assert "🏁 <b>Tu cartera hacia €10.000,00</b>" in texto
    assert "Vale €2.500,00" in texto
    assert "25% del camino" in texto
    assert "Te faltan <b>€7.500,00</b>: tiene que subir un <b>+300.00%</b>" in texto
    assert "multiplicarse por 4,0" in texto


def test_formatear_cerca_no_dice_lo_de_multiplicar():
    texto = formatear_meta(Meta(9000, 10000), "eur")

    assert "+11.11%" in texto
    assert "multiplicarse" not in texto


def test_formatear_ya_llegaste():
    texto = formatear_meta(Meta(12000, 10000), "eur")

    assert "🎉 Ya está: vale €12.000,00, €2.000,00 por encima" in texto
    assert "faltan" not in texto


def test_guardada_ida_y_vuelta():
    from crypto_tracker.inversion.meta import Guardada, a_texto, de_texto

    for g in (Guardada(10000.0), Guardada(2500.5, avisada=True)):
        assert de_texto(a_texto(g)) == g
    assert de_texto(None) is None
    assert de_texto("roto") is None
    assert de_texto("mucho|0") is None


def test_avisa_una_vez_al_llegar():
    from dataclasses import replace

    from crypto_tracker.inversion.meta import nueva, toca

    g = nueva(10000, 9000)

    assert not toca(9999, g)
    assert toca(10000, g)
    assert not toca(12000, replace(g, avisada=True))
    assert not toca(12000, None)


def test_si_ya_estas_por_encima_no_avisa():
    from crypto_tracker.inversion.meta import nueva, toca

    assert nueva(10000, 10500).avisada
    assert not toca(11000, nueva(10000, 10500))


@pytest.mark.parametrize("argumento", ["no", " NO ", "quitar", "off"])
def test_para_quitar(argumento):
    from crypto_tracker.inversion.meta import para_quitar

    assert para_quitar(argumento)


def test_una_cifra_no_es_para_quitar():
    from crypto_tracker.inversion.meta import para_quitar

    assert not para_quitar("10000")
    assert not para_quitar("")


def test_de_cripto():
    assert de_cripto("btc 0.1") == ("bitcoin", 0.1)
    assert de_cripto("ETH 1,5") == ("ethereum", 1.5)
    assert de_cripto("btc no") == ("bitcoin", None)


@pytest.mark.parametrize("argumento", ["", "10000", "10.000 €", "no", "10 20", "€ 100"])
def test_de_cripto_las_de_dinero_no_son_suyas(argumento):
    assert de_cripto(argumento) is None


@pytest.mark.parametrize("argumento", ["btc mucho", "btc 0", "btc -1"])
def test_de_cripto_mal(argumento):
    with pytest.raises(MetaError, match="/meta btc 0.1"):
        de_cripto(argumento)


def test_de_cripto_llega_aunque_bailen_los_decimales():
    assert MetaCripto("bitcoin", 0.3).llega(0.1 + 0.2)
    assert MetaCripto("bitcoin", 0.8).llega(sum([0.1] * 8))
    assert not MetaCripto("bitcoin", 0.1).llega(0.0999)


def test_de_cripto_se_guarda_y_se_lee():
    metas = [MetaCripto("bitcoin", 0.1), MetaCripto("solana", 10.0, True)]
    assert criptos_de_texto(criptos_a_texto(metas)) == metas
    assert criptos_de_texto(None) == criptos_de_texto("[roto") == []


def test_formatear_de_cripto():
    texto = formatear_meta_cripto(MetaCripto("bitcoin", 0.1), 0.025, 80000.0, "eur")

    assert "🏁 <b>0,1 de Bitcoin</b>" in texto
    assert "25% del camino" in texto
    assert "Te faltan <b>0,075</b>, unos €6.000,00" in texto


def test_formatear_de_cripto_ya_llegaste():
    texto = formatear_meta_cripto(MetaCripto("bitcoin", 0.1), 0.12, None, "eur")
    assert "Ya está: tienes 0,12" in texto
