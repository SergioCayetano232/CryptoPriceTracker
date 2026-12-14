"""Tests de /patron."""

from datetime import datetime, timedelta

import pytest

from crypto_tracker.avisos.alerts import formatear_patrones
from crypto_tracker.indicadores.patron import (
    MIRAR,
    PatronError,
    calcular,
    de_ayer,
    interpretar,
)
from crypto_tracker.indicadores.velas import Vela

DIA = datetime(2026, 12, 1).astimezone()

# Cuatro días de 10 en 10 para un lado y para el otro: (apertura, alto, bajo, cierre)
BAJANDO = [(140, 141, 129, 130), (130, 131, 119, 120), (120, 121, 109, 110)]
BAJANDO += [(110, 111, 99, 100)]
SUBIENDO = [(60, 71, 59, 70), (70, 81, 69, 80), (80, 91, 79, 90), (90, 101, 89, 100)]


def _velas(*cuatros, cada=24):
    return [
        Vela(DIA + timedelta(hours=cada * i), a, alto, bajo, c)
        for i, (a, alto, bajo, c) in enumerate(cuatros)
    ]


def _claves(velas, ahora=None):
    p = calcular(velas, 24, ahora or velas[-1].inicio + timedelta(hours=24))
    return [x.clave for x in p.lista]


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("btc", ("bitcoin", 24)),
        ("btc 4h", ("bitcoin", 4)),
        ("ETH 1D", ("ethereum", 24)),
        ("4h", ("", 4)),
        ("", ("", 24)),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize("argumento", ["btc eth", "btc 7d"])
def test_interpretar_mal(argumento):
    with pytest.raises(PatronError, match="Escríbelo así"):
        interpretar(argumento)


@pytest.mark.parametrize(
    "antes,vela,clave",
    [
        # Mecha larga por abajo: según de dónde venga, una cosa o la otra.
        (BAJANDO, (100, 103.5, 90, 103), "martillo"),
        (SUBIENDO, (100, 103.5, 90, 103), "colgado"),
        # Y por arriba.
        (BAJANDO, (100, 113, 99.5, 103), "martillo_invertido"),
        (SUBIENDO, (100, 113, 99.5, 103), "fugaz"),
        (SUBIENDO, (100, 106, 94, 100.5), "doji"),
        (BAJANDO, (100, 113, 99, 112), "envolvente_alza"),
        (SUBIENDO, (100, 101, 87, 88), "envolvente_baja"),
    ],
)
def test_cada_patron(antes, vela, clave):
    assert _claves(_velas(*antes, vela)) == [clave]


@pytest.mark.parametrize(
    "antes,vela",
    [
        (SUBIENDO, (100, 111, 99, 110)),  # una más, como las de antes
        (SUBIENDO, (100, 101, 91, 92)),  # baja, pero sin tapar la anterior
        (SUBIENDO, (100, 101, 99, 100)),  # doji, pero diminuta
        (SUBIENDO, (100, 100, 100, 100)),  # un solo precio en todo el día
    ],
)
def test_sin_patron(antes, vela):
    assert _claves(_velas(*antes, vela)) == []


def test_la_de_hoy_a_medias_no_cuenta():
    velas = _velas(*BAJANDO, (100, 111, 99, 110), (110, 116, 104, 110.5))
    a_medias = velas[-1].inicio + timedelta(hours=10)

    assert "doji" not in _claves(velas, a_medias)
    assert "doji" in _claves(velas)


def test_con_dias_por_medio_no_se_mira():
    velas = _velas(*BAJANDO, (100, 100, 100, 100), (100, 103.5, 90, 103))
    del velas[4]

    assert calcular(velas, 24, velas[-1].inicio + timedelta(days=1)) is None


def test_solo_las_diez_ultimas():
    velas = _velas(*BAJANDO, *[(100, 106, 94, 100.5)] * 20)
    p = calcular(velas, 24, velas[-1].inicio + timedelta(days=1))

    assert p.miradas == len(p.lista) == MIRAR
    assert p.lista[0].vela == velas[-1]


def test_con_pocas_velas():
    assert calcular([], 24, DIA) is None
    assert calcular(_velas(*BAJANDO), 24, DIA + timedelta(days=9)) is None


def test_formatear():
    velas = _velas(*BAJANDO, (100, 103.5, 90, 103), (103, 114, 102, 113.3))
    p = calcular(velas, 24, velas[-1].inicio + timedelta(hours=3))
    texto = formatear_patrones("bitcoin", p, 24)

    assert "🔨 <b>Martillo</b> · 05/12" in texto
    assert "Desde entonces: 🔺 +10,0%" in texto


def test_formatear_sin_ninguno_y_de_4_horas():
    velas = _velas(*SUBIENDO, (100, 111, 99, 110), cada=4)
    p = calcular(velas, 4, velas[-1].inicio + timedelta(hours=4))
    texto = formatear_patrones("bitcoin", p, 4)

    assert "velas de 4 horas" in texto
    assert "Nada en la última cerrada" in texto


def test_de_ayer_sin_contar_la_de_hoy():
    ayer = (100, 103.5, 90, 103)
    velas = _velas(*BAJANDO, ayer, (103, 104, 102, 103.5))
    hoy = velas[-1].inicio.date()

    assert de_ayer(velas, hoy).clave == "martillo"
    # Recién pasada la medianoche aún no hay ningún precio de hoy.
    assert de_ayer(velas[:-1], hoy).clave == "martillo"


def test_de_ayer_solo_vale_la_de_ayer():
    martillo = (100, 103.5, 90, 103)
    velas = _velas(*BAJANDO, martillo, (103, 114, 102, 113))
    hoy = velas[-1].inicio.date() + timedelta(days=1)

    # El martillo fue anteayer, y con el bot parado ayer no hay vela.
    assert de_ayer(velas, hoy) is None
    assert de_ayer(velas[:-1], hoy) is None
    assert de_ayer([], hoy) is None
