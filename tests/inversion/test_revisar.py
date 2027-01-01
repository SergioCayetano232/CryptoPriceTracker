from datetime import date, datetime, timedelta

from crypto_tracker.inversion import revisar
from crypto_tracker.inversion.movimientos import Movimiento

DIA = datetime(2026, 12, 1, 12).astimezone()
PRECIOS = {("bitcoin", date(2026, 12, 1)): 60000.0}


def _mov(id_, cantidad=0.01, coste=600.0, tipo="compra", horas=0.0, coin="bitcoin"):
    return Movimiento(
        id_, coin_id=coin, tipo=tipo, cantidad=cantidad, coste=coste, antes=None,
        cuando=DIA + timedelta(hours=horas),
    )  # fmt: skip


def _motivos(lista, precios=PRECIOS):
    return [(d.movimiento.id, d.motivo) for d in revisar.calcular(lista, precios).dudas]


def test_todo_bien():
    r = revisar.calcular([_mov(1), _mov(2, 0.02, 1210, horas=1)], PRECIOS)

    assert r.dudas == []
    assert (r.mirados, r.sin_comparar) == (2, 0)


def test_un_cero_de_mas():
    [duda] = revisar.calcular([_mov(1, coste=6000)], PRECIOS).dudas

    assert duda.motivo == revisar.PRECIO
    assert duda.veces == 10


def test_repetida_el_mismo_dia():
    assert _motivos([_mov(1), _mov(2, horas=5)]) == [(2, revisar.REPETIDA)]
    # Otro día con lo mismo es una compra de cada mes, no un error.
    assert _motivos([_mov(1), _mov(2, horas=24)]) == []
    assert _motivos([_mov(1), _mov(2, tipo="venta", horas=1)]) == []


def test_repetida_a_la_vez_con_otro_importe():
    assert _motivos([_mov(1), _mov(2, coste=601, horas=0.1)]) == [(2, revisar.REPETIDA)]


def test_sin_importe_solo_compras_y_ventas():
    lista = [
        _mov(1, coste=None),
        _mov(2, 0.02, None, "recompensa"),
        _mov(3, 0.03, None, "traspaso"),
    ]
    assert _motivos(lista) == [(1, revisar.SIN_IMPORTE)]
    # Con el precio de ese día ya puedo decir lo que fue.
    assert revisar.calcular(lista, PRECIOS).dudas[0].precio == 60000


def test_sin_precio_de_ese_dia():
    r = revisar.calcular([_mov(1, coste=6000)], {})

    assert r.dudas == []
    assert r.sin_comparar == 1


def test_a_pedir_solo_lo_que_falta_y_hasta_un_año():
    lista = [
        _mov(1),
        _mov(2, coin="solana"),
        _mov(3, coin="solana", horas=-240),
        _mov(4, coin="ethereum", horas=-24 * 400),
        _mov(5, coste=None, coin="cardano"),
    ]
    assert revisar.a_pedir(lista, PRECIOS, date(2026, 12, 11)) == {"solana": 21}
