from datetime import date, datetime, timedelta

import pytest

from crypto_tracker.inversion import habito
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.mensajes.cartera import formatear_habito

LUNES = date(2026, 11, 2)


def _compra(n, dia, hora=21, minuto=30, precio=100.0, tipo="compra"):
    cuando = datetime(dia.year, dia.month, dia.day, hora, minuto).astimezone()
    coste = None if precio is None else precio * 2
    return Movimiento(n, "bitcoin", tipo, 2, coste, None, cuando, None, None, None)


def _lunes(cuantos, **resto):
    return [_compra(i, LUNES + timedelta(weeks=i), **resto) for i in range(cuantos)]


def _precios(semanas=10, precio=100.0):
    dias = range(semanas * 7)
    return {("bitcoin", LUNES + timedelta(days=i)): precio for i in dias}


def test_el_dia_y_la_hora_de_siempre():
    lista = [*_lunes(4, precio=103.0), _compra(9, LUNES + timedelta(days=2), 9)]

    h = habito.calcular(lista, _precios())

    assert [(g.nombre, g.compras) for g in h.dias] == [("lunes", 4), ("miércoles", 1)]
    assert [(g.nombre, g.compras) for g in h.horas] == [("mañana", 1), ("noche", 4)]
    assert h.dia.nombre == "lunes" and h.hora.nombre == "noche"
    assert h.dia.desvio == pytest.approx(3)
    texto = formatear_habito(h, None)
    assert "🔺 Comprando los lunes pagas un <b>3,0% más</b> que la media" in texto
    assert "La hora, sobre todo <b>por la noche</b>" in texto


def test_las_apuntadas_con_fecha_no_dicen_la_hora():
    h = habito.calcular(_lunes(5, hora=12, minuto=0), {})

    assert h.horas == [] and h.hora is None
    assert h.sin_hora == 5
    assert h.dia.nombre == "lunes"


def test_con_pocas_o_empatadas_no_hay_costumbre():
    assert habito.calcular(_lunes(4), {}).dia is None
    martes = [_compra(10 + i, LUNES + timedelta(days=1 + 7 * i)) for i in range(3)]
    empate = habito.calcular([*_lunes(3), *martes], {})
    assert empate.dia is None
    assert "No tienes un día fijo" in formatear_habito(empate, "bitcoin")


def test_sin_precios_de_la_semana_no_se_compara():
    pocos = {("bitcoin", LUNES + timedelta(days=i)): 100.0 for i in range(3)}

    h = habito.calcular([_compra(1, LUNES), _compra(2, LUNES, precio=None)], pocos)

    assert h.sin_comparar == 2
    assert h.dias[0].desvio is None


def test_solo_cuentan_las_compras():
    assert habito.calcular([_compra(1, LUNES, tipo="venta")], {}) is None
