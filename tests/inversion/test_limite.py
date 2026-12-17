"""Tests de /limite."""

from dataclasses import replace
from datetime import date, datetime

import pytest

from crypto_tracker.avisos.alerts import formatear_limite, linea_limite
from crypto_tracker.inversion.limite import (
    PONER,
    QUITAR,
    VER,
    Limite,
    LimiteError,
    gastado,
    interpretar,
)
from crypto_tracker.inversion.movimientos import Movimiento

HOY = date(2026, 11, 11)


def _mov(dia, coste=100.0, tipo="compra"):
    cuando = datetime(dia.year, dia.month, dia.day, 12).astimezone()
    return Movimiento(1, "bitcoin", tipo, 0.01, coste, None, cuando)


def test_gastado_solo_este_mes_y_solo_compras():
    movs = [
        _mov(date(2026, 11, 1), 100),
        _mov(date(2026, 11, 10), 50),
        _mov(date(2026, 10, 31), 500),  # el mes pasado
        _mov(date(2025, 11, 5), 500),  # noviembre, pero de otro año
        _mov(date(2026, 11, 5), 300, "venta"),
        _mov(date(2026, 11, 5), 20, "recompensa"),
        _mov(date(2026, 11, 5), None),
    ]

    assert gastado(movs, HOY) == 150


def test_limite():
    assert Limite(300, 150).falta == 150
    assert not Limite(300, 150).cerca
    assert Limite(300, 250).cerca
    assert not Limite(300, 300).pasado
    assert Limite(300, 301).pasado
    assert not Limite(300, 301).cerca


@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("", (VER, None)),
        ("no", (QUITAR, None)),
        ("quitar", (QUITAR, None)),
        ("300", (PONER, 300)),
        ("1k", (PONER, 1000)),
        ("300 €", (PONER, 300)),
    ],
)
def test_interpretar(texto, esperado):
    assert interpretar(texto) == esperado


@pytest.mark.parametrize("texto", ["mucho", "0", "-5", "300 400"])
def test_interpretar_mal(texto):
    with pytest.raises(LimiteError):
        interpretar(texto)


def test_linea_al_pasarte():
    linea = linea_limite(Limite(300, 350), "eur")

    assert linea == (
        "⚠️ Con esta, este mes llevas <b>€350,00</b> en compras: €50,00 por "
        "encima de tu límite de €300,00"
    )


def test_linea_cerca():
    linea = linea_limite(Limite(300, 250), "eur")

    assert linea == "🧮 Llevas €250,00 de tus €300,00 de este mes: te quedan €50,00"


def test_linea_lejos_no_dice_nada():
    assert linea_limite(Limite(300, 100), "eur") is None


def test_formatear():
    texto = formatear_limite(Limite(300, 150), "eur", HOY)

    assert texto.startswith("🧮 <b>Tu límite: €300,00 al mes</b>\n")
    assert "En noviembre llevas €150,00 en compras" in texto
    assert "<code>▓▓▓▓▓░░░░░</code> 50%" in texto
    assert "Te quedan €150,00 hasta fin de mes" in texto


def test_formatear_pasado_y_recien_puesto():
    texto = formatear_limite(Limite(300, 450), "eur", HOY, puesto=True)

    assert texto.startswith("✅ Hecho, te aviso al comprar si te pasas\n\n")
    assert "<code>▓▓▓▓▓▓▓▓▓▓</code> 100%" in texto
    assert "⚠️ Te has pasado €150,00" in texto


def test_racha_de_meses_seguidos_comprando():
    from crypto_tracker.inversion.limite import racha_meses

    movs = [_mov(date(2026, 9, 3)), _mov(date(2026, 10, 30)), _mov(date(2026, 11, 2))]

    assert racha_meses(movs, HOY) == 3


def test_la_racha_cruza_el_cambio_de_año():
    from crypto_tracker.inversion.limite import racha_meses

    movs = [_mov(date(2025, 12, 5)), _mov(date(2026, 1, 5)), _mov(date(2026, 2, 5))]

    assert racha_meses(movs, date(2026, 2, 20)) == 3


def test_un_mes_sin_comprar_corta_la_racha():
    from crypto_tracker.inversion.limite import racha_meses

    movs = [_mov(date(2026, 8, 3)), _mov(date(2026, 10, 3)), _mov(date(2026, 11, 3))]

    assert racha_meses(movs, HOY) == 2


def test_las_ventas_y_las_recompensas_no_hacen_racha():
    from crypto_tracker.inversion.limite import racha_meses

    movs = [
        _mov(date(2026, 9, 3), tipo="venta"),
        _mov(date(2026, 10, 3), tipo="recompensa"),
        _mov(date(2026, 11, 3)),
    ]

    assert racha_meses(movs, HOY) == 1
    assert racha_meses([_mov(date(2026, 10, 3))], HOY) == 0


def test_solo_la_primera_compra_del_mes_cuenta_la_racha():
    from crypto_tracker.inversion.limite import primera_del_mes

    vieja = replace(_mov(date(2026, 10, 3)), id=1)
    primera = replace(_mov(date(2026, 11, 3)), id=2)
    segunda = replace(_mov(date(2026, 11, 9)), id=3)

    assert primera_del_mes([vieja, primera], 2, HOY)
    assert not primera_del_mes([vieja, primera, segunda], 3, HOY)
