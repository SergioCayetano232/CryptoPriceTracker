"""Tests de /fractales."""

from datetime import date, timedelta

from crypto_tracker.indicadores import fractales
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(cierres):
    return [
        Vela(DIA + timedelta(days=i), c + 1, c - 1, c) for i, c in enumerate(cierres)
    ]


def test_quieto_no_hay_ni_techos_ni_suelos():
    f = fractales.calcular(_velas([100.0] * 20))

    assert f.techo is None
    assert f.suelo is None
    assert f.rotura is None


def test_un_pico_y_un_valle_entre_medias():
    f = fractales.calcular(_velas([100, 102, 108, 103, 101, 97, 92, 96, 99, 100]))

    assert f.techo == fractales.Punto(DIA + timedelta(days=2), 109)
    assert f.suelo == fractales.Punto(DIA + timedelta(days=6), 91)
    assert f.rotura is None


def test_los_dos_ultimos_dias_no_cuentan_aun():
    f = fractales.calcular(_velas([100, 100, 100, 100, 100, 100, 110, 105]))

    assert f.techo is None


def test_pasar_el_ultimo_techo_es_rotura_hacia_arriba():
    f = fractales.calcular(_velas([100, 102, 108, 103, 101, 104, 109, 112]))

    assert f.techo.precio == 109
    assert f.rotura == "sube"


def test_perder_el_ultimo_suelo_es_rotura_hacia_abajo():
    f = fractales.calcular(_velas([100, 97, 92, 96, 99, 95, 90]))

    assert f.suelo.precio == 91
    assert f.rotura == "baja"


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100.0] * 10)

    assert fractales.MINIMO == 5
    assert fractales.calcular(velas[:4]) is None
    assert fractales.calcular(velas[:5]) is not None
    assert fractales.calcular(velas[:6] + velas[7:]) is None
