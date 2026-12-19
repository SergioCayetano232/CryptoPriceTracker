"""/corregir: cambiar una compra o venta antigua y rehacer las que van detrás."""

import math
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone

from ..avisos.puntuales import numero
from ..indicadores.dia import DiaError, leer_fecha
from ..nucleo.config import Posicion
from .confecha import momento
from .movimientos import (
    Movimiento,
    MovimientoError,
    comprar,
    en_orden,
    traspasar,
    vender,
)

EJEMPLO = "/corregir 12 cantidad 0.02 o /corregir 12 importe 700"

CANTIDAD = "cantidad"
IMPORTE = "importe"
FECHA = "fecha"
NOTA = "nota"
CAMPOS = {
    "cantidad": CANTIDAD,
    "importe": IMPORTE,
    "coste": IMPORTE,
    "fecha": FECHA,
    "dia": FECHA,
    "día": FECHA,
    "nota": NOTA,
}


@dataclass(frozen=True)
class Correccion:
    antes: Movimiento  # como estaba
    despues: Movimiento
    campo: str
    historia: list[Movimiento]  # todos los de esa cripto, ya rehechos
    final: Posicion | None
    rehechos: int  # cuántos van detrás del corregido


def interpretar(argumento: str) -> tuple[int, str, str]:
    """'12 importe 700' -> (12, 'importe', '700')."""
    partes = argumento.split()
    # La nota es lo único que lleva más de una palabra.
    if len(partes) > 3 and CAMPOS.get(partes[1].lower()) == NOTA:
        partes[2:] = [" ".join(partes[2:])]
    # '12 fecha el 01/12' es lo que sale solo, como en /compra.
    if len(partes) == 4 and partes[2].lower() == "el":
        del partes[2]
    if len(partes) != 3 or not partes[0].lstrip("#").isdecimal():
        raise MovimientoError(
            f"Escríbelo así: {EJEMPLO}. El número sale en /movimientos."
        )
    campo = CAMPOS.get(partes[1].lower())
    if campo is None:
        raise MovimientoError(
            f"Puedo cambiar la cantidad, el importe, la fecha o la nota: {EJEMPLO}"
        )
    return int(partes[0].lstrip("#")), campo, partes[2]


def calcular(
    historia: list[Movimiento],
    numero_mov: int,
    campo: str,
    texto: str,
    actual: Posicion | None,
) -> Correccion:
    """historia son todos los de esa cripto. MovimientoError si no se puede hacer."""
    orden = en_orden(historia)
    _comprobar(orden, actual)

    original = next(m for m in orden if m.id == numero_mov)
    nuevo = _con_cambio(original, campo, texto)
    if nuevo == original:
        raise MovimientoError("Ya está así, no cambio nada.")

    # Con otra fecha puede cambiar de sitio.
    cambiada = en_orden([nuevo if m.id == numero_mov else m for m in orden])
    rehecha, final = _rehacer(cambiada, orden[0].antes)
    despues = next(m for m in rehecha if m.id == numero_mov)
    primero = min(orden.index(original), cambiada.index(nuevo))
    rehechos = len(orden) - 1 - primero
    return Correccion(original, despues, campo, rehecha, final, rehechos)


def en_fecha(
    historia: list[Movimiento], cuando: datetime, actual: Posicion | None
) -> Posicion | None:
    """Lo que tenías de esa cripto en ese momento."""
    despues = [m for m in en_orden(historia) if m.cuando > cuando]
    return despues[0].antes if despues else actual


def meter(
    historia: list[Movimiento], nuevo: Movimiento, actual: Posicion | None
) -> tuple[list[Movimiento], Posicion | None]:
    """Los que van detrás de nuevo, rehechos, y cómo queda la cripto."""
    orden = en_orden(historia)
    _comprobar(orden, actual)
    despues = [m for m in orden if m.cuando > nuevo.cuando]
    return _rehacer(despues, _aplicar(nuevo.antes, nuevo))


def quitar(
    historia: list[Movimiento], numero_mov: int, actual: Posicion | None
) -> tuple[list[Movimiento], Posicion | None]:
    """Los que iban detrás, como si ese no hubiera estado, y cómo queda la cripto."""
    orden = en_orden(historia)
    _comprobar(orden, actual)
    i = next(i for i, m in enumerate(orden) if m.id == numero_mov)
    return _rehacer(orden[i + 1 :], orden[i].antes)


def _comprobar(orden: list[Movimiento], actual: Posicion | None) -> None:
    # Sin esto, rehacer pisaría cualquier cosa que no venga de los movimientos.
    if not _cuadra(orden, actual):
        raise MovimientoError(
            "Lo apuntado de esa cripto no cuadra con lo que tienes ahora, así que "
            "prefiero no tocarlo. Mira /movimientos y /cartera"
        )


def _con_cambio(m: Movimiento, campo: str, texto: str) -> Movimiento:
    if campo == FECHA:
        return _con_fecha(m, texto, date.today())
    if campo == IMPORTE and m.tipo == "traspaso":
        raise MovimientoError("Un traspaso no lleva importe, solo la cantidad.")
    por_unidad = texto.startswith("@")
    valor = numero(texto.removeprefix("@"))
    if valor is None or (campo == CANTIDAD and por_unidad):
        raise MovimientoError(f"'{texto}' no me vale. Ejemplo: {EJEMPLO}")
    if campo == CANTIDAD:
        if valor <= 0:
            raise MovimientoError("La cantidad tiene que ser mayor que 0.")
        return replace(m, cantidad=valor)
    if valor < 0:
        raise MovimientoError("El importe no puede ser negativo.")
    return replace(m, coste=valor * m.cantidad if por_unidad else valor)


def _con_fecha(m: Movimiento, texto: str, hoy: date) -> Movimiento:
    try:
        fecha = leer_fecha(texto, hoy)
    except DiaError as e:
        raise MovimientoError(f"{e}.") from None
    if fecha is None:
        raise MovimientoError(
            f"'{texto}' no es una fecha. Ejemplo: /corregir {m.id} fecha 01/12"
        )
    if fecha > hoy:
        raise MovimientoError("Ese día todavía no ha llegado.")
    # El mismo día se queda con su hora, que es más de fiar que el mediodía.
    if fecha == m.cuando.astimezone().date():
        return m
    return replace(m, cuando=momento(fecha, hoy) or datetime.now(timezone.utc))


def _aplicar(posicion: Posicion | None, m: Movimiento) -> Posicion | None:
    if m.tipo == "venta":
        try:
            return vender(posicion, m.coin_id, m.cantidad)
        except MovimientoError:
            raise MovimientoError(
                f"Así no cuadra: la venta del {m.cuando.astimezone():%d/%m/%Y} sería "
                "de más de lo que tendrías entonces."
            ) from None
    if m.tipo == "traspaso":
        return traspasar(posicion, m.coin_id, m.cantidad)
    # Las más viejas pueden no decir lo que costaron.
    if m.coste is None:
        tenias = posicion.cantidad if posicion else 0.0
        return Posicion(m.coin_id, tenias + m.cantidad, None)
    return comprar(posicion, m.coin_id, m.cantidad, m.coste)


def _rehacer(
    orden: list[Movimiento], posicion: Posicion | None
) -> tuple[list[Movimiento], Posicion | None]:
    """posicion es lo que tenías antes del primero."""
    rehecha = []
    for m in orden:
        rehecha.append(replace(m, antes=posicion))
        posicion = _aplicar(posicion, m)
    return rehecha, posicion


def _cuadra(orden: list[Movimiento], actual: Posicion | None) -> bool:
    try:
        rehecha, final = _rehacer(orden, orden[0].antes)
    except MovimientoError:
        return False
    return _igual(final, actual) and all(
        _igual(a.antes, b.antes) for a, b in zip(orden, rehecha, strict=True)
    )


def _igual(a: Posicion | None, b: Posicion | None) -> bool:
    if a is None or b is None:
        return a is b
    if (a.invertido is None) != (b.invertido is None):
        return False
    return _cerca(a.cantidad, b.cantidad) and (
        a.invertido is None or _cerca(a.invertido, b.invertido)
    )


def _cerca(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
