"""Tests de las velas de /historico."""

from datetime import datetime, timedelta

import pytest

from crypto_tracker.indicadores.velas import (
    Vela,
    agrupar,
    donde,
    heikin,
    heikin_pedido,
    pedidas,
    tamaño,
    volumen_pedido,
    volumenes,
)

AQUI = datetime(2026, 11, 20, 0, 0).astimezone()


def _a(horas, minutos=0):
    return AQUI + timedelta(hours=horas, minutes=minutos)


@pytest.mark.parametrize(
    "texto, sale",
    [
        ("btc 7d", (False, "btc 7d")),
        ("btc 7d velas", (True, "btc 7d")),
        ("VELAS btc", (True, "btc")),
        ("velas", (True, "")),
    ],
)
def test_pedidas(texto, sale):
    assert pedidas(texto) == sale


@pytest.mark.parametrize(
    "horas, sale", [(24, 1), (48, 1), (72, 4), (7 * 24, 4), (30 * 24, 24)]
)
def test_tamaño(horas, sale):
    assert tamaño(horas) == sale


def test_agrupar_por_horas():
    serie = [
        (_a(0, 5), 100.0),
        (_a(0, 30), 110.0),
        (_a(0, 55), 95.0),
        (_a(1, 10), 96.0),
        (_a(1, 40), 90.0),
    ]

    a, b = agrupar(serie, 1)

    assert a == Vela(_a(0), 100, 110, 95, 95)
    assert b == Vela(_a(1), 96, 96, 90, 90)
    assert not a.sube


def test_agrupar_de_4_en_4_empieza_en_hora_redonda():
    serie = [(_a(5, 10), 100.0), (_a(7, 50), 120.0), (_a(8, 5), 121.0)]

    a, b = agrupar(serie, 4)

    assert (a.inicio, a.apertura, a.cierre) == (_a(4), 100, 120)
    assert a.sube
    assert b.inicio == _a(8)


def test_agrupar_por_dias_en_la_hora_de_aqui():
    # Ordenadas por hora aunque lleguen desordenadas por día.
    serie = [(_a(23, 50), 10.0), (_a(24, 10), 12.0), (_a(47), 11.0)]

    a, b = agrupar(serie, 24)

    assert a.inicio == AQUI
    assert (b.inicio, b.apertura, b.cierre, b.alto) == (_a(24), 12, 11, 12)


def test_agrupar_nada():
    assert agrupar([], 1) == []


def test_donde_cae_cada_momento():
    # Velas de 4 horas a las 00, 04 y 12: entre las 08 y las 12 no hubo precios.
    velas = [Vela(_a(h), 1, 1, 1, 1) for h in (0, 4, 12)]

    assert donde(velas, 4, _a(0)) == 0
    assert donde(velas, 4, _a(3, 59)) == 0
    assert donde(velas, 4, _a(5)) == 1
    assert donde(velas, 4, _a(13)) == 2
    # En el hueco o fuera del tramo, en ninguna.
    assert donde(velas, 4, _a(9)) is None
    assert donde(velas, 4, _a(-1)) is None


def test_volumen_pedido_este_donde_este():
    assert volumen_pedido("btc 30d Volumen velas") == (True, "btc 30d velas")
    assert volumen_pedido("btc 30d") == (False, "btc 30d")


def test_volumenes_se_queda_con_el_ultimo_de_cada_rato():
    serie = [(_a(1), 5.0), (_a(3), 8.0), (_a(5), 6.0), (_a(6), 0.0)]

    assert volumenes(serie, 4) == {_a(0): 8.0, _a(4): 6.0}


def test_heikin_pedido_este_donde_este():
    assert heikin_pedido("Heikin btc 30d") == (True, "btc 30d")
    assert heikin_pedido("btc 30d velas") == (False, "btc 30d velas")


def test_heikin_sale_de_la_media_de_la_de_antes():
    lista = [Vela(_a(0), 100, 120, 90, 110), Vela(_a(4), 110, 130, 100, 105)]

    primera, segunda = heikin(lista)

    assert primera == Vela(_a(0), 105, 120, 90, 105)
    # Abre a mitad del cuerpo de la de antes y cierra en la media de las cuatro.
    assert (segunda.apertura, segunda.cierre) == (105, 111.25)
    assert (segunda.alto, segunda.bajo) == (130, 100)
    # Para la normal es roja, pero en Heikin sigue subiendo.
    assert not lista[1].sube
    assert segunda.sube


def test_heikin_el_alto_y_el_bajo_tapan_el_cuerpo():
    # Un hueco hacia arriba: la apertura de Heikin queda por debajo del mínimo.
    lista = [Vela(_a(0), 100, 100, 100, 100), Vela(_a(4), 200, 210, 200, 205)]

    segunda = heikin(lista)[1]

    assert segunda.apertura == 100
    assert segunda.bajo == 100
