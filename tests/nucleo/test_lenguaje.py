"""Tests de las frases sueltas que se pasan a un comando."""

import pytest

from crypto_tracker.nucleo.comandos import interpretar
from crypto_tracker.nucleo.lenguaje import (
    criptos_del_aviso,
    entender,
    normalizar,
    respuesta_a,
)


def test_normalizar():
    assert normalizar("  ¿Cuánto   VALE BTC? ") == "cuanto vale btc"
    assert normalizar("Avísame si baja.") == "avisame si baja"


@pytest.mark.parametrize(
    "frase, sale",
    [
        ("avísame si btc baja de 60000", ("alerta", "btc 60000")),
        ("Avísame cuando bitcoin llegue a 70.000€", ("alerta", "bitcoin 70.000")),
        ("avísame cuando btc baje de 60000", ("alerta", "btc 60000")),
        ("avísame cuando eth suba un 5%", ("alerta", "eth +5%")),
        ("avísame cuando sol caiga un 5%", ("alerta", "sol -5%")),
        ("avisame si eth sube a 4000 euros", ("alerta", "eth 4000")),
        ("dime si sol pasa de 200", ("alerta", "sol 200")),
        ("avísame si btc supera los 100k", ("alerta", "btc 100k")),
        ("avísame si btc baja de 60 mil", ("alerta", "btc 60k")),
        ("avísame si eth sube un 10%", ("alerta", "eth +10%")),
        ("avísame si eth cae un 7,5 %", ("alerta", "eth -7,5%")),
        ("avísame si mi cartera baja de 5000", ("alerta", "cartera 5000")),
        ("avísame si eth llega a un 10%", None),  # ¿subiendo o bajando?
        ("avísame siempre que btc llegue a 70000", ("alerta", "btc 70000 siempre")),
        ("avísame cada vez que eth baje de 3000", ("alerta", "eth 3000 siempre")),
        ("avísame siempre si sol sube un 5%", ("alerta", "sol +5% siempre")),
        ("dime siempre cuando btc pase de 100k", ("alerta", "btc 100k siempre")),
        ("¿cuánto vale btc?", ("precio", "btc")),
        ("a cuánto está el ethereum ahora", ("precio", "ethereum")),
        ("precio de sol", ("precio", "sol")),
        ("cómo va mi cartera", ("cartera", "")),
        ("¿cuánto vale mi cartera?", ("cartera", "")),
        ("como voy hoy", ("cartera", "")),
        ("cállate", ("mute", "")),
        ("cállate 2 horas", ("mute", "2h")),
        ("silencio una hora", ("mute", "1h")),
        ("no me avises durante media hora", ("mute", "30m")),
        ("cállate 20 minutos", ("mute", "20m")),
        ("¿qué sabes hacer?", ("ayuda", "")),
        ("hola", None),
        ("cómprame bitcoin", None),
        ("he comprado 0.01 btc por 600", None),  # lo que apunta, nunca
        ("", None),
    ],
)
def test_entender(frase, sale):
    assert entender(frase) == sale


def test_interpretar_pasa_las_frases():
    assert interpretar("avísame si btc baja de 60000") == ("alerta", "btc 60000")
    # Las criptos a secas siguen yendo a /precio.
    assert interpretar("btc eth") == ("precio", "btc eth")
    assert interpretar("hola") is None


@pytest.mark.parametrize(
    "frase,esperado",
    [
        (
            "Avísame si btc baja de 60000 y el miedo está por debajo de 20",
            ("alerta", "btc 60000 si miedo<20"),
        ),
        (
            "avísame cuando eth suba un 10% y el RSI esté por encima de 70",
            ("alerta", "eth +10% si rsi>70"),
        ),
        (
            "avísame siempre que btc baje de 60000 y el miedo esté por debajo de 20",
            ("alerta", "btc 60000 siempre si miedo<20"),
        ),
    ],
)
def test_alerta_con_condicion(frase, esperado):
    assert entender(frase) == esperado


@pytest.mark.parametrize(
    "frase",
    [
        "avísame si btc baja de 60000 y el miedo mucho",
        "cómo está btc y el miedo por debajo de 20",
    ],
)
def test_condicion_que_no_cuadra(frase):
    assert entender(frase) is None


def _aviso(*datos, texto=""):
    botones = [[{"text": "x", "callback_data": d} for d in datos]]
    return {"text": texto, "reply_markup": {"inline_keyboard": botones}}


def test_criptos_del_aviso_por_los_botones():
    aviso = _aviso("/historico kaspa", "/alerta kaspa 0,1", "/luego kaspa 1h")
    assert criptos_del_aviso(aviso) == ["kaspa"]
    varias = _aviso("/historico bitcoin", "/historico solana", "/mute 1h")
    assert criptos_del_aviso(varias) == ["bitcoin", "solana"]
    assert criptos_del_aviso(_aviso("/cartera", "/mute 1h")) == ["cartera"]


def test_criptos_del_aviso_sin_botones_mira_el_texto():
    assert criptos_del_aviso({"text": "Bitcoin ha subido"}) == ["bitcoin"]
    assert criptos_del_aviso({"caption": "Ethereum Classic · 7 días"}) == [
        "ethereum-classic"
    ]
    assert criptos_del_aviso({"text": "Hecho, quitada."}) == []


@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("gráfica", "/historico bitcoin"),
        ("Gráfica de 7 días", "/historico bitcoin 7d"),
        ("luego", "/luego bitcoin 1h"),
        ("luego 2h", "/luego bitcoin 2h"),
        ("más tarde en 30 minutos", "/luego bitcoin 30m"),
        ("cállate 4 horas", "/mute bitcoin 4h"),
        ("¿cómo va?", "/precio bitcoin"),
        ("70.000", "/alerta bitcoin 70.000"),
        ("avísame a 70k", "/alerta bitcoin 70k"),
        ("+5%", "/alerta bitcoin +5%"),
        ("/rsi", "/rsi bitcoin"),
    ],
)
def test_respuesta_a(texto, esperado):
    assert respuesta_a(texto, ["bitcoin"]) == [("bitcoin", esperado)]


@pytest.mark.parametrize("texto", ["gracias", "5%", "/cartera", "/rsi eth", ""])
def test_respuesta_que_no_va_del_aviso(texto):
    assert respuesta_a(texto, ["bitcoin"]) == []


def test_respuesta_a_varias():
    dos = ["bitcoin", "solana"]
    assert respuesta_a("luego", dos) == [("bitcoin solana", "/luego bitcoin solana 1h")]
    assert respuesta_a("gráfica", dos) == [
        ("bitcoin", "/historico bitcoin"),
        ("solana", "/historico solana"),
    ]


def test_respuesta_a_uno_de_la_cartera():
    assert respuesta_a("gráfica 30d", ["cartera"]) == [("cartera", "/cartera 30d")]
    assert respuesta_a("luego", ["cartera"]) == []
