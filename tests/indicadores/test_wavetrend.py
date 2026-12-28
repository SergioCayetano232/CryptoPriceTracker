"""Tests de /wavetrend."""

from datetime import date, timedelta

from crypto_tracker.indicadores import wavetrend
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(precios):
    return [
        Vela(DIA + timedelta(days=i), p * 1.01, p * 0.99, p)
        for i, p in enumerate(precios)
    ]


def test_sin_dias_suficientes():
    assert wavetrend.MINIMO == 43
    assert wavetrend.calcular(_velas([100.0] * 42)) is None
    assert wavetrend.calcular(_velas([100.0] * 43)) is not None


def test_quieto_es_cero_y_sin_cruce():
    w = wavetrend.calcular(_velas([100.0] * 60))

    assert w.valor == 0
    assert w.senal == 0
    assert w.zona == "media"
    assert w.cruce is None
    assert w.aviso is None


def test_subiendo_sin_parar_se_va_arriba():
    w = wavetrend.calcular(_velas([100.0 * 1.02**i for i in range(80)]))

    assert w.valor > wavetrend.SOBRECOMPRA
    assert w.zona == "alta"


def test_bajando_sin_parar_se_va_abajo():
    w = wavetrend.calcular(_velas([100.0 * 0.98**i for i in range(80)]))

    assert w.zona == "baja"


def test_rebote_tras_una_caida_es_compra():
    caida = [100.0 * 0.97**i for i in range(60)]
    # El último empujón hacia abajo deja la rápida por debajo de la señal.
    caida.append(caida[-1] * 0.9)
    w = wavetrend.calcular(_velas(caida + [caida[-1] * 1.08]))

    assert w.cruce == "sube"
    assert w.valor < wavetrend.SENAL_ABAJO
    assert w.aviso == "compra"


def test_tropiezo_tras_una_subida_es_venta():
    subida = [100.0 * 1.03**i for i in range(60)]
    subida.append(subida[-1] * 1.1)
    w = wavetrend.calcular(_velas(subida + [subida[-1] * 0.92]))

    assert w.cruce == "baja"
    assert w.aviso == "venta"


def test_un_hueco_corta_el_tramo():
    velas = _velas([100.0] * 60)
    velas = velas[:10] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[10:]
    ]

    # Quedan 50 seguidos, de sobra.
    assert wavetrend.calcular(velas) is not None
    assert wavetrend.calcular(velas[:-10]) is None
