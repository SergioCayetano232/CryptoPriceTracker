"""/aroon: cuánto hace del último máximo y del último mínimo."""

from dataclasses import dataclass
from datetime import date

from .estocastico import Vela

# El de Chande, el que trae casi todo el mundo.
PERIODO = 25
# Hoy y los 25 de antes, y uno de margen por la hora.
HORAS = (PERIODO + 2) * 24
MINIMO = PERIODO + 1
# Por encima de esto, el máximo (o el mínimo) es reciente; por debajo de 30, viejo.
RECIENTE, VIEJO = 70, 30


@dataclass(frozen=True)
class Aroon:
    desde_maximo: int  # días
    desde_minimo: int
    maximo: float
    minimo: float
    dia_maximo: date
    dia_minimo: date

    @property
    def arriba(self) -> float:
        return (PERIODO - self.desde_maximo) / PERIODO * 100

    @property
    def abajo(self) -> float:
        return (PERIODO - self.desde_minimo) / PERIODO * 100

    @property
    def lectura(self) -> str:
        """sube, baja, quieta (ninguno reciente) o mixta."""
        if self.arriba >= RECIENTE and self.abajo <= VIEJO:
            return "sube"
        if self.abajo >= RECIENTE and self.arriba <= VIEJO:
            return "baja"
        if self.arriba < 50 and self.abajo < 50:
            return "quieta"
        return "mixta"


def calcular(lista: list[Vela]) -> Aroon | None:
    """Con hoy y los PERIODO días de antes. None sin MINIMO días seguidos."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:][-MINIMO:]
    if len(lista) < MINIMO:
        return None
    # Con un empate me quedo con el más reciente: es el que acaba de pasar.
    alto = max(reversed(lista), key=lambda v: v.alto)
    bajo = min(reversed(lista), key=lambda v: v.bajo)
    hoy = lista[-1].dia
    return Aroon(
        (hoy - alto.dia).days,
        (hoy - bajo.dia).days,
        alto.alto,
        bajo.bajo,
        alto.dia,
        bajo.dia,
    )
