"""Tests de /divergencia."""

from datetime import date, timedelta

import pytest

from crypto_tracker.avisos.alerts import formatear_divergencia
from crypto_tracker.indicadores.divergencia import Par, Pico, calcular

HOY = date(2026, 12, 13)


def _dias(precios, hoy=HOY):
    """Un precio por día, el último es hoy."""
    return [
        (hoy - timedelta(days=len(precios) - 1 - i), p) for i, p in enumerate(precios)
    ]


def _tramos(*puntos):
    """[(100, 0), (130, 10)] -> diez días subiendo en línea recta de 100 a 130."""
    precios = [puntos[0][0]]
    for (a, _), (b, n) in zip(puntos, puntos[1:], strict=False):
        precios += [a + (b - a) * (i + 1) / n for i in range(n)]
    return precios


# Sube con fuerza hasta 140, cae y vuelve a subir a trompicones hasta 141.
TECHO = [
    *_tramos((100, 0), (102, 8), (98, 8), (140, 10), (120, 6)),
    *[126, 123, 130, 126, 134, 130, 138, 134, 141, 138],
]
# Lo mismo del revés.
SUELO = [240 - p for p in TECHO]


def test_maximo_mas_alto_con_menos_rsi():
    par = calcular(_dias(TECHO)).par

    assert par.maximos
    assert (par.antes.precio, par.ahora.precio) == (140, 141)
    assert par.ahora.rsi < par.antes.rsi - 2


def test_minimo_mas_bajo_con_mas_rsi():
    par = calcular(_dias(SUELO)).par

    assert not par.maximos
    assert (par.antes.precio, par.ahora.precio) == (100, 99)
    assert par.ahora.rsi > par.antes.rsi + 2


def test_si_los_dos_suben_no_hay_divergencia():
    # El segundo tirón, más fuerte que el primero.
    precios = _tramos((100, 0), (98, 16), (105, 10), (100, 5), (160, 8), (150, 2))
    d = calcular(_dias(precios))

    assert d.par is None
    assert d.pares and not any(p.diverge for p in d.pares)


def test_un_maximo_mas_bajo_no_cuenta():
    par = Par(Pico(HOY, 140, 80), Pico(HOY, 139, 60), True)

    assert not par.diverge


def test_dos_puntos_de_rsi_es_lo_minimo():
    antes = Pico(HOY, 140, 70)

    assert Par(antes, Pico(HOY, 141, 68), True).diverge
    assert not Par(antes, Pico(HOY, 141, 69), True).diverge


def test_un_pico_de_hace_semanas_ya_no_vale():
    precios = [*TECHO, *_tramos((138, 0), (120, 20))[1:]]

    assert not any(p.maximos for p in calcular(_dias(precios)).pares)


def test_plano_no_tiene_picos():
    d = calcular(_dias([100.0] * 40))

    assert d.pares == ()
    assert d.par is None


@pytest.mark.parametrize("dias", [[], _dias(TECHO)[-29:]])
def test_con_pocos_dias(dias):
    assert calcular(dias) is None


def test_un_hueco_corta():
    dias = _dias(TECHO)
    del dias[-20]

    assert calcular(dias) is None


def test_formatear_la_del_techo():
    texto = formatear_divergencia("bitcoin", calcular(_dias(TECHO)), "eur")

    assert "⚠️ <b>Divergencia a la baja</b>" in texto
    assert "€140,00" in texto and "€141,00" in texto
    # El máximo es de ayer: si mañana sube más, deja de ser este.
    assert "aún puede cambiar" in texto


def test_formatear_la_del_suelo():
    texto = formatear_divergencia("bitcoin", calcular(_dias(SUELO)), "eur")

    assert "🌱 <b>Divergencia al alza</b>" in texto


def test_formatear_sin_divergencia_ni_picos():
    texto = formatear_divergencia("bitcoin", calcular(_dias([100.0] * 40)), "eur")

    assert "no hay dos máximos ni dos mínimos" in texto
