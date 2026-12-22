"""Tests de /mfi."""

from datetime import date, datetime, timedelta, timezone

import pytest

from crypto_tracker.indicadores import mfi
from crypto_tracker.indicadores.mfi import Dia

DIA = date(2026, 12, 1)


def _dias(cierres, volumenes):
    # Sin mecha: alto, bajo y cierre iguales, así el típico es el cierre.
    return [
        Dia(DIA + timedelta(days=i), c, c, c, v)
        for i, (c, v) in enumerate(zip(cierres, volumenes, strict=True))
    ]


def test_cuenta_mas_el_dinero_de_los_dias_con_volumen():
    # Sube y baja lo mismo cada vez, pero los días de subida mueven el triple.
    cierres = [100 if i % 2 == 0 else 101 for i in range(16)]
    volumenes = [100 if i % 2 == 0 else 300 for i in range(16)]

    r = mfi.calcular(_dias(cierres, volumenes))

    # De los 14 últimos, 7 suben (101 * 300) y 7 bajan (100 * 100).
    assert r.valor == pytest.approx(101 * 300 / (101 * 300 + 100 * 100) * 100)
    assert r.zona == "media"


def test_solo_subiendo_es_sobrecompra():
    r = mfi.calcular(_dias(list(range(100, 116)), [10] * 16))

    assert r.valor == 100
    assert r.zona == "alta"


def test_sale_de_la_sobreventa():
    # Baja quince días y el último pega un tirón con mucho volumen.
    cierres = list(range(130, 115, -1)) + [140]
    r = mfi.calcular(_dias(cierres, [10] * 15 + [200]))

    assert r.ayer == 0
    assert r.valor > mfi.SOBREVENTA
    assert r.sale == "de_baja"


def test_sin_moverse_queda_en_medio():
    assert mfi.calcular(_dias([100] * 16, [10] * 16)).valor == 50


def test_hace_falta_un_tramo_seguido():
    dias = _dias(list(range(100, 116)), [10] * 16)
    # Con un hueco por medio solo cuenta lo de después.
    despues = [
        Dia(d.dia + timedelta(days=1), d.alto, d.bajo, d.cierre, d.volumen)
        for d in dias[5:]
    ]
    con_hueco = dias[:5] + despues

    assert mfi.calcular(dias[:-1]) is None
    assert mfi.calcular(con_hueco) is None


def test_junta_las_velas_con_el_volumen_de_su_dia():
    def a(dia, hora):
        return datetime(2026, 12, dia, hora, tzinfo=timezone.utc).astimezone()

    serie = [(a(1, 9), 100.0), (a(1, 15), 110.0), (a(1, 20), 105.0), (a(2, 12), 120.0)]
    volumenes = [(a(1, 20), 500.0), (a(2, 12), 0.0)]

    lista = mfi.dias(serie, volumenes)

    assert len(lista) == 1
    assert (lista[0].alto, lista[0].bajo, lista[0].cierre) == (110, 100, 105)
    assert lista[0].volumen == 500
    assert lista[0].tipico == pytest.approx(105)
