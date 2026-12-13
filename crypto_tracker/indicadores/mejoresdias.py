"""/mejoresdias: lo que habría hecho sin sus mejores días, por esperar fuera."""

from dataclasses import dataclass
from datetime import date
from math import prod

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id
from .mejor import Dia

POR_DEFECTO = 365 * 24

EJEMPLO = "/mejoresdias bitcoin 365d"

CUANTOS = 5
# Con menos, quitar cinco es quitar medio tramo y no dice nada.
MINIMO = 30


@dataclass(frozen=True)
class MejoresDias:
    total: float  # el % de todo el tramo
    sin_mejores: float
    sin_peores: float
    mejores: tuple[Dia, ...]  # de más a menos
    dias: int


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 90d' -> ('bitcoin', 2160). Sin tramo, un año; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    if horas < MINIMO * 24:
        raise PeriodoError(f"De {MINIMO} días en adelante. Por ejemplo: {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def calcular(dias: list[tuple[date, float]]) -> MejoresDias | None:
    """dias es el último precio de cada día. None si no hay 30 que comparar."""
    cambios = [
        Dia(dia, anterior, precio)
        for (ayer, anterior), (dia, precio) in zip(dias, dias[1:], strict=False)
        # Un salto de varios días con el bot parado no es un día bueno.
        if anterior > 0 and (dia - ayer).days == 1
    ]
    if len(cambios) < MINIMO or dias[0][1] <= 0:
        return None

    orden = sorted(cambios, key=lambda d: d.cambio, reverse=True)
    mejores = tuple(d for d in orden[:CUANTOS] if d.cambio > 0)
    peores = [d for d in orden[-CUANTOS:] if d.cambio < 0]
    total = dias[-1][1] / dias[0][1]
    return MejoresDias(
        (total - 1) * 100,
        (total / _juntos(mejores) - 1) * 100,
        (total / _juntos(peores) - 1) * 100,
        mejores,
        len(cambios),
    )


def _juntos(dias) -> float:
    return prod(d.precio / d.antes for d in dias)
