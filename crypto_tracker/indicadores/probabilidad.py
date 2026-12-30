"""/probabilidad: qué opciones tiene una cripto de tocar un precio antes de un plazo."""

import math
from dataclasses import dataclass
from datetime import date
from statistics import stdev

from ..avisos.puntuales import numero
from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

EJEMPLO = "/probabilidad bitcoin 70000 30d"

DIAS = 30
# Se mide con lo que se ha movido en estos días.
HORAS = 90 * 24
# Con menos cambios de un día a otro, lo que se mueve es casi azar.
MIN_CAMBIOS = 14
# Para enseñar cómo cambia con más o menos tiempo.
PLAZOS = (7, 30, 90, 365)


class ProbabilidadError(Exception):
    """Lo que escribiste en /probabilidad no se entiende o no se puede calcular."""


@dataclass(frozen=True)
class Probabilidad:
    ahora: float
    objetivo: float
    dias: float
    toca: float  # de 0 a 1: que pase por ahí en algún momento del plazo
    al_dia: float  # lo que se mueve en un día, en %
    contados: int
    otros: list[tuple[int, float]]  # lo mismo con otros plazos

    @property
    def falta(self) -> float:
        return (self.objetivo / self.ahora - 1) * 100

    @property
    def acaba(self) -> float:
        """Que el último día siga ahí o más allá: de las que llegan, la mitad vuelve."""
        return self.toca / 2


def interpretar(argumento: str) -> tuple[str, float, float]:
    """'btc 70k 7d' -> ('bitcoin', 70000, 7). Sin plazo, 30 días."""
    partes = [p for p in argumento.lower().split() if p not in {"€", "$", "£", "a"}]
    if not 2 <= len(partes) <= 3:
        raise ProbabilidadError(f"Escríbelo así: {EJEMPLO}")
    precio = numero(partes[1])
    if precio is None or precio <= 0:
        raise ProbabilidadError(f"'{partes[1]}' no es un precio. Ej: {EJEMPLO}")
    dias: float = DIAS
    if len(partes) == 3:
        if not es_tramo(partes[2]):
            raise ProbabilidadError(f"'{partes[2]}' no es un plazo. Ej: {EJEMPLO}")
        try:
            dias = leer(partes[2]) / 24
        except PeriodoError as e:
            raise ProbabilidadError(str(e)) from None
        if dias < 1:
            raise ProbabilidadError(f"De un día para arriba, como {EJEMPLO}")
    return a_id(partes[0]), precio, dias


def calcular(
    ahora: float, dias: list[tuple[date, float]], objetivo: float, plazo: float
) -> Probabilidad | None:
    """dias es el precio al final de cada día. None sin MIN_CAMBIOS cambios
    seguidos o si no se ha movido nada."""
    cambios = [
        math.log(hoy / ayer)
        for (d1, ayer), (d2, hoy) in zip(dias, dias[1:], strict=False)
        if ayer > 0 and hoy > 0 and (d2 - d1).days == 1
    ]
    if len(cambios) < MIN_CAMBIOS or not (al_dia := stdev(cambios)):
        return None

    # Tocar es el doble de fácil que acabar ahí: por cada vez que llega y sigue hay
    # otra en la que llega y se vuelve. Sin tendencia, como /futuro.
    def toca(cuantos: float) -> float:
        lejos = abs(math.log(objetivo / ahora)) / (al_dia * math.sqrt(cuantos))
        return math.erfc(lejos / math.sqrt(2))

    return Probabilidad(
        ahora=ahora,
        objetivo=objetivo,
        dias=plazo,
        toca=toca(plazo),
        al_dia=al_dia * 100,
        contados=len(cambios),
        otros=[(p, toca(p)) for p in PLAZOS if p != plazo],
    )
