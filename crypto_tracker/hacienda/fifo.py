"""FIFO: lo primero que compraste es lo primero que vendes, como cuenta Hacienda."""

import math
from collections import deque
from dataclasses import dataclass
from datetime import datetime

from ..inversion.movimientos import RESTO, Movimiento, en_orden
from ..nucleo.config import Posicion


@dataclass(frozen=True)
class Lote:
    cantidad: float
    coste: float | None  # None si no dice lo que costó
    cuando: datetime | None = None  # None: lo del .env, que no lleva fecha


def ventas(movimientos: list[Movimiento]) -> list[tuple[Movimiento, float | None]]:
    """Cada venta con lo que costó lo vendido. None si no se puede saber."""
    return [(m, coste) for m, coste, _ in _repasar(movimientos)[0]]


def ventas_con_dias(
    movimientos: list[Movimiento],
) -> list[tuple[Movimiento, float | None, float | None]]:
    """Lo mismo, y los días que llevaba comprado lo que se vendió."""
    return _repasar(movimientos)[0]


def coste_de_vender(
    historia: list[Movimiento], antes: Posicion, vendido: float
) -> float | None:
    """Lo que costaría lo que vendes ahora, con los lotes que te quedan."""
    cola = _repasar(historia)[1].get(antes.coin_id, deque())
    _cuadrar(cola, antes)
    return _sacar(cola, vendido)


def lotes(
    movimientos: list[Movimiento], cartera: tuple[Posicion, ...]
) -> dict[str, list[Lote]]:
    """Los lotes que te quedan de cada cripto, el más viejo primero."""
    colas = _repasar(movimientos)[1]
    resultado = {}
    for posicion in cartera:
        cola = colas.get(posicion.coin_id, deque())
        _cuadrar(cola, posicion)
        resultado[posicion.coin_id] = list(cola)
    return resultado


def _repasar(
    movimientos: list[Movimiento],
) -> tuple[list[tuple[Movimiento, float | None, float | None]], dict[str, deque[Lote]]]:
    lotes: dict[str, deque[Lote]] = {}
    vendidas = []
    for m in en_orden(movimientos):
        cola = lotes.setdefault(m.coin_id, deque())
        _cuadrar(cola, m.antes)
        if m.tipo == "venta":
            dias = _dias(cola, m)
            vendidas.append((m, _sacar(cola, m.cantidad), dias))
        elif m.tipo == "traspaso":
            _gastar(cola, m.cantidad)
        else:
            cola.append(Lote(m.cantidad, m.coste, m.cuando))
    return vendidas, lotes


def _dias(cola: deque[Lote], venta: Movimiento) -> float | None:
    """Si sale de varias compras, la media pesando lo que se saca de cada una."""
    queda, suma = venta.cantidad, 0.0
    for lote in cola:
        if queda <= RESTO:
            break
        if lote.cuando is None:
            return None
        parte = min(lote.cantidad, queda)
        suma += parte * (venta.cuando - lote.cuando).total_seconds() / 86400
        queda -= parte
    return None if queda > RESTO else suma / venta.cantidad


def _cuadrar(cola: deque[Lote], posicion: Posicion | None) -> None:
    # Lo del .env no tiene compras detrás: entra como el lote más viejo, que lo
    # es. Y si lo tocaste a mano a medias, manda lo que había en ese momento.
    tenia = posicion.cantidad if posicion else 0.0
    suma = sum(lote.cantidad for lote in cola)
    if math.isclose(suma, tenia, rel_tol=1e-6, abs_tol=RESTO):
        return
    cola.clear()
    if posicion:
        cola.append(Lote(posicion.cantidad, posicion.invertido))


def _gastar(cola: deque[Lote], cantidad: float) -> None:
    """Lo que se queda la red: sale del más viejo, pero lo que costó se queda."""
    arrastre: float | None = 0.0
    while cola:
        lote = cola.popleft()
        coste = None
        if lote.coste is not None and arrastre is not None:
            coste = lote.coste + arrastre
        if lote.cantidad - cantidad > RESTO:
            cola.appendleft(Lote(lote.cantidad - cantidad, coste, lote.cuando))
            return
        # Un lote diminuto entero: lo que costó pasa al siguiente.
        cantidad -= lote.cantidad
        arrastre = coste


def _sacar(cola: deque[Lote], cantidad: float) -> float | None:
    coste = 0.0
    sin_saber = False
    queda = cantidad
    while cola and queda > RESTO:
        lote = cola.popleft()
        parte = min(lote.cantidad, queda)
        queda -= parte
        coste_parte = None
        if lote.coste is None:
            sin_saber = True
        else:
            coste_parte = lote.coste * parte / lote.cantidad
            coste += coste_parte
        if lote.cantidad - parte > RESTO:
            resto = None if coste_parte is None else lote.coste - coste_parte
            cola.appendleft(Lote(lote.cantidad - parte, resto, lote.cuando))

    # Vender más de lo que había en los lotes no sale de ninguna compra.
    return None if sin_saber or queda > RESTO else coste
