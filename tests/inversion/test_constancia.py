"""Tests de /constancia."""

from datetime import date, datetime

from crypto_tracker.avisos import alerts
from crypto_tracker.inversion import constancia
from crypto_tracker.inversion.movimientos import Movimiento

HOY = date(2027, 2, 10)


def _en(*meses, tipo="compra"):
    return [
        Movimiento(i, "bitcoin", tipo, 1, 10, None, datetime(a, m, 15, 12).astimezone())
        for i, (a, m) in enumerate(meses)
    ]


def test_los_meses_van_seguidos_y_pasan_de_año():
    c = constancia.calcular(_en((2026, 11), (2026, 12), (2026, 12), (2027, 2)), HOY)

    assert c.meses == [
        (date(2026, 11, 1), 1),
        (date(2026, 12, 1), 2),
        (date(2027, 1, 1), 0),
        (date(2027, 2, 1), 1),
    ]
    assert (c.con, c.contados, c.ahora) == (3, 4, 1)
    assert c.mejor == constancia.Racha(date(2026, 11, 1), date(2026, 12, 1), 2)


def test_el_mes_de_ahora_sin_comprar_no_corta_la_racha():
    c = constancia.calcular(_en((2026, 12), (2027, 1)), HOY)

    assert not c.este
    assert (c.con, c.contados, c.ahora) == (2, 2, 2)


def test_con_un_mes_en_blanco_antes_la_racha_es_cero():
    c = constancia.calcular(_en((2026, 11), (2026, 12)), HOY)

    assert (c.ahora, c.mejor.meses, c.contados) == (0, 2, 3)


def test_con_empate_la_mejor_es_la_ultima():
    c = constancia.calcular(_en((2026, 9), (2026, 11)), HOY)

    assert c.mejor.desde == date(2026, 11, 1)


def test_solo_cuentan_las_compras():
    assert constancia.calcular(_en((2026, 9), tipo="recompensa"), HOY) is None
    # Con fecha de un mes que aún no ha llegado.
    assert constancia.calcular(_en((2027, 5)), HOY) is None


def test_el_mensaje_con_sus_cuadros():
    c = constancia.calcular(_en((2026, 11), (2026, 12)), HOY)

    texto = alerts.formatear_constancia(c, HOY, None)

    assert "2026 " + "▫️" * 10 + "🟩" * 2 + "\n" in texto
    assert "2027 ⬜⬜" + "▫️" * 10 + "\n" in texto
    assert "<b>2 de 3 meses</b>, un 67%" in texto
    assert "<b>2 meses</b>, de noviembre de 2026 a diciembre de 2026" in texto
    assert "Ahora llevas" not in texto
    assert "Este mes aún no has comprado" in texto
