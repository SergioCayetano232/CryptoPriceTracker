"""Tests de /roscon."""

from datetime import date

from crypto_tracker.avisos.alerts import formatear_roscon
from crypto_tracker.equivalencias.roscon import Roscon, reyes

DICIEMBRE = date(2026, 12, 22)


def test_cuantos():
    assert Roscon(1_000, DICIEMBRE).roscones == 40
    assert Roscon(25, DICIEMBRE).roscones == 1
    assert Roscon(24.99, DICIEMBRE).roscones == 0


def test_reyes_cae_el_año_que_viene_si_ya_ha_pasado():
    assert reyes(DICIEMBRE) == date(2027, 1, 6)
    assert reyes(date(2027, 1, 6)) == date(2027, 1, 6)
    assert reyes(date(2027, 1, 7)) == date(2028, 1, 6)


def test_faltan():
    assert Roscon(0, DICIEMBRE).faltan == 15
    assert Roscon(0, date(2027, 1, 5)).faltan == 1


def test_formatear():
    texto = formatear_roscon(Roscon(1_000, DICIEMBRE), "eur")

    assert "👑 <b>Faltan 15 días para Reyes</b>" in texto
    assert "Tu cartera vale €1.000,00" in texto
    assert "Te da para <b>40 roscones de Reyes</b>" in texto
    assert "<i>A unos €25 el roscón, de pastelería y con nata</i>" in texto


def test_formatear_uno_y_ninguno():
    assert "<b>1 roscón</b>, y al que le toque el haba" in formatear_roscon(
        Roscon(30, DICIEMBRE), "eur"
    )
    assert "No te da ni para un roscón 😅" in formatear_roscon(
        Roscon(10, DICIEMBRE), "eur"
    )


def test_formatear_la_vispera_y_el_dia():
    texto = formatear_roscon(Roscon(1_000, date(2027, 1, 5)), "eur")
    assert "🐫 <b>Esta noche vienen los Reyes</b>" in texto

    texto = formatear_roscon(Roscon(1_000, date(2027, 1, 6)), "eur")
    assert "👑 <b>¡Feliz día de Reyes!</b>" in texto
    assert "Faltan" not in texto
