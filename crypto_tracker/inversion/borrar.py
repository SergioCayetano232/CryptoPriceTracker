"""/borrar: quitar un movimiento antiguo, por su número."""

from dataclasses import dataclass

from ..nucleo.config import Posicion
from . import corregir
from .movimientos import Movimiento, MovimientoError

EJEMPLO = "/borrar 12"

# Lo que lleva el botón. A mano también vale.
SI = ("si", "sí")
NO = ("no",)


@dataclass(frozen=True)
class Borrado:
    movimiento: Movimiento
    detras: list[Movimiento]  # los que iban detrás, ya rehechos
    tenias: Posicion | None
    final: Posicion | None


def interpretar(argumento: str) -> tuple[int, bool | None]:
    """'12' -> (12, None), que es preguntar. '12 si' -> (12, True)."""
    partes = argumento.lower().split()
    if len(partes) in (1, 2) and partes[0].removeprefix("#").isdecimal():
        numero = int(partes[0].removeprefix("#"))
        if len(partes) == 1:
            return numero, None
        if partes[1] in SI + NO:
            return numero, partes[1] in SI
    raise MovimientoError(
        f"Escríbelo así: {EJEMPLO}, de uno en uno. El número sale en /movimientos."
    )


def calcular(
    historia: list[Movimiento], numero: int, actual: Posicion | None
) -> Borrado:
    """historia son todos los de esa cripto. MovimientoError si no se puede."""
    detras, final = corregir.quitar(historia, numero, actual)
    suyo = next(m for m in historia if m.id == numero)
    return Borrado(suyo, detras, actual, final)


def para_volver(m: Movimiento) -> str | None:
    """El comando que lo apunta otra vez. None si no quedaría igual."""
    # /recompensa no lleva fecha: se apuntaría con la de hoy.
    if m.tipo == "recompensa":
        return None
    partes = [f"/{m.tipo}", m.coin_id, _plano(m.cantidad)]
    if m.tipo != "traspaso":
        if m.coste is None:
            return None
        partes.append(_plano(m.coste))
    partes.append(f"el {m.cuando.astimezone():%d/%m/%Y}")
    if m.nota:
        partes.append(m.nota)
    return " ".join(partes)


def _plano(valor: float) -> str:
    return f"{valor:.8f}".rstrip("0").rstrip(".")
