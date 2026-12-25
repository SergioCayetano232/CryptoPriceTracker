"""Tests de /klinger."""

from datetime import date, timedelta

from crypto_tracker.indicadores import klinger
from crypto_tracker.indicadores.mfi import Dia

DIA = date(2026, 9, 1)


def _dias(precios, volumen=lambda i: 100.0):
    # Cada día se mueve un 2 % de arriba abajo, más los días de más volumen.
    return [
        Dia(DIA + timedelta(days=i), p * 1.01, p * 0.99, p, volumen(i))
        for i, p in enumerate(precios)
    ]


def test_subiendo_con_mas_volumen_que_bajando_va_por_encima():
    # Sube tres días con mucho volumen y baja uno con poco.
    precios, p = [], 100.0
    for i in range(90):
        p *= 1.02 if i % 4 else 0.98
        precios.append(p)

    k = klinger.calcular(_dias(precios, lambda i: 300.0 if i % 4 else 50.0))

    assert k.lado == "sube"


def test_bajando_con_volumen_va_por_debajo():
    precios, p = [], 100.0
    for i in range(90):
        p *= 0.98 if i % 4 else 1.02
        precios.append(p)

    k = klinger.calcular(_dias(precios, lambda i: 300.0 if i % 4 else 50.0))

    assert k.lado == "baja"


def test_cruza_la_señal_al_cambiar_el_volumen_de_lado():
    precios, p = [], 100.0
    for i in range(110):
        p *= 1.02 if i % 2 else 0.98
        precios.append(p)
    # Al principio pesa lo que baja; desde el día 80, lo que sube.
    dias = _dias(
        precios,
        lambda i: (
            (300.0 if i % 2 == 0 else 50.0) if i < 80 else (300.0 if i % 2 else 50.0)
        ),
    )

    cruces = [klinger.calcular(dias[:k]).cruce for k in range(80, len(dias) + 1)]

    assert "sube" in cruces


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100 + i for i in range(80)])

    assert klinger.MINIMO == 69
    assert klinger.calcular(dias[: klinger.MINIMO - 1]) is None
    assert klinger.calcular(dias[: klinger.MINIMO]) is not None
    assert klinger.calcular(dias[:40] + dias[41:]) is None
