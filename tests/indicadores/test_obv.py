"""Tests de /obv."""

from datetime import date, datetime, timedelta, timezone

from crypto_tracker.indicadores import obv
from crypto_tracker.indicadores.obv import Dia

DIA = date(2026, 9, 1)


def _dias(cierres, volumenes):
    return [
        Dia(DIA + timedelta(days=i), c, v)
        for i, (c, v) in enumerate(zip(cierres, volumenes, strict=True))
    ]


def test_sube_con_el_volumen_en_los_dias_buenos():
    # Sube 2 y baja 1, y los días de subida mueven el triple.
    cierres = [100 + i // 2 + (2 if i % 2 else 0) for i in range(21)]
    volumenes = [300 if i % 2 else 100 for i in range(21)]

    r = obv.calcular(_dias(cierres, volumenes))

    assert r.cambio > 0
    assert (r.sube, r.baja) == (10, 10)
    assert r.compra == 75.0
    assert r.lado == "compra"
    assert r.lectura == "acompaña"
    assert r.obv[:3] == [0.0, 300.0, 200.0]
    assert len(r.obv) == 21


def test_cada_lectura():
    def con(cambio, compra):
        return obv.Obv(cambio, compra, 10, 10, [0.0]).lectura

    assert con(5, 70) == "acompaña"
    assert con(-5, 30) == "acompaña"
    assert con(5, 30) == "sin_fuerza"
    assert con(-5, 70) == "aguanta"
    assert con(5, 52) == "igual"


def test_solo_cuentan_los_ultimos_dias():
    cierres = [100 - i for i in range(10)] + [90 + i for i in range(21)]
    r = obv.calcular(_dias(cierres, [100] * 31))

    assert r.baja == 0 and r.sube == 20


def test_sin_dias_bastantes_con_hueco_o_quieto():
    assert obv.calcular(_dias(range(100, 120), [1] * 20)) is None
    lista = _dias(range(100, 130), [1] * 30)
    hueco = lista[:15] + [
        Dia(d.dia + timedelta(days=1), d.cierre, 1) for d in lista[15:]
    ]
    assert obv.calcular(hueco) is None
    assert obv.calcular(_dias([100] * 21, [5] * 21)) is None


def test_dias_con_el_ultimo_precio_y_volumen_de_cada_uno():
    t = datetime(2026, 9, 1, 10, tzinfo=timezone.utc)
    precios = [(t, 1.0), (t + timedelta(hours=1), 2.0), (t + timedelta(days=1), 3.0)]
    volumenes = [(t, 10.0), (t + timedelta(hours=1), 0.0), (t + timedelta(days=2), 9.0)]

    lista = obv.dias(precios, volumenes)

    # El segundo día no tiene volumen y el tercero no tiene precio: no salen.
    assert lista == [Dia(t.astimezone().date(), 2.0, 10.0)]
