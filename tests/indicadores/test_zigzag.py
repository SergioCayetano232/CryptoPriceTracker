"""Tests de /zigzag."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import zigzag
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 10, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_sube_baja_y_vuelve_a_subir():
    # De 100 a 120, a 90 y otra vez a 110, de punta a punta en línea recta.
    precios = [100 + 2 * i for i in range(11)]
    precios += [120 - 3 * i for i in range(1, 11)]
    precios += [90 + 2 * i for i in range(1, 11)]

    z = zigzag.calcular(_dias(precios))

    assert [(g.tipo, g.precio) for g in z.giros] == [
        ("suelo", 100),
        ("techo", 120),
        ("suelo", 90),
    ]
    assert z.extremo == zigzag.Giro(DIA + timedelta(days=30), 110, "techo")
    assert [round(t.pct, 1) for t in z.tramos] == [20.0, -25.0, 22.2]
    assert z.media(sube=True) == pytest.approx(((20 + 22.22) / 2, 10), rel=1e-3)
    assert z.media(sube=False) == pytest.approx((-25, 10))
    assert z.desde_extremo == 0
    assert z.para_girar == pytest.approx(110 * 0.95)


def test_los_tirones_pequenos_no_cuentan():
    # Un 3 % arriba y abajo con una subida de fondo: con un 5 % solo hay un tramo.
    precios = [100 * 1.01**i * (1.03 if i % 2 else 1) for i in range(30)]

    z = zigzag.calcular(_dias(precios), umbral=5)

    assert [g.tipo for g in z.giros] == ["suelo"]
    assert z.extremo.tipo == "techo"
    assert len(z.tramos) == 1
    assert z.media(sube=False) is None

    # Con un 1 %, cada tirón es un giro.
    assert len(zigzag.calcular(_dias(precios), umbral=1).giros) > 20


def test_bajando_despues_del_techo():
    # Un 4 % por debajo del techo: aún no es un giro.
    precios = [100 + 3 * i for i in range(10)] + [124, 122]

    z = zigzag.calcular(_dias(precios))

    assert z.extremo.tipo == "techo"
    assert z.extremo.precio == 127
    assert z.desde_extremo == pytest.approx((122 / 127 - 1) * 100)


def test_sin_dias_o_quieto_no_hay_zigzag():
    assert zigzag.calcular(_dias([100] * 5)) is None
    assert zigzag.calcular(_dias([100, 101, 102, 101] * 5)) is None


def test_interpretar():
    assert zigzag.interpretar("btc 30d 8%") == ("bitcoin", 720, 8)
    assert zigzag.interpretar("eth 2,5%") == ("ethereum", zigzag.POR_DEFECTO, 2.5)
    assert zigzag.interpretar("") == ("", zigzag.POR_DEFECTO, zigzag.UMBRAL)
    with pytest.raises(PeriodoError, match="entre un 1 % y un 50 %"):
        zigzag.interpretar("btc 80%")
    with pytest.raises(PeriodoError, match="Escríbelo así"):
        zigzag.interpretar("btc eth")
