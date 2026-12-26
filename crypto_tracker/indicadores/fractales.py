"""/fractales: los últimos techos y suelos de Bill Williams, y si el precio los ha
roto."""

from dataclasses import dataclass
from datetime import date

from .estocastico import Vela

# Un techo es el día más alto entre los dos de antes y los dos de después.
LADO = 2
MINIMO = 2 * LADO + 1
HORAS = 60 * 24


@dataclass(frozen=True)
class Punto:
    dia: date
    precio: float


@dataclass(frozen=True)
class Fractales:
    techo: Punto | None  # el último
    suelo: Punto | None
    ahora: float
    hoy: date
    techos: int  # cuántos ha habido en lo guardado
    suelos: int

    @property
    def rotura(self) -> str | None:
        """'sube' si va por encima del último techo, 'baja' si por debajo del
        último suelo. None si sigue entre los dos."""
        if self.techo and self.ahora > self.techo.precio:
            return "sube"
        if self.suelo and self.ahora < self.suelo.precio:
            return "baja"
        return None


def calcular(lista: list[Vela]) -> Fractales | None:
    """None si no hay MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    techos: list[Punto] = []
    suelos: list[Punto] = []
    # Los dos últimos días aún no tienen dos después: no pueden serlo todavía.
    for i in range(LADO, len(lista) - LADO):
        v = lista[i]
        vecinos = lista[i - LADO : i] + lista[i + 1 : i + LADO + 1]
        # Estricto: con el precio plano, todos los días serían techo y suelo.
        if all(v.alto > o.alto for o in vecinos):
            techos.append(Punto(v.dia, v.alto))
        if all(v.bajo < o.bajo for o in vecinos):
            suelos.append(Punto(v.dia, v.bajo))
    return Fractales(
        techos[-1] if techos else None,
        suelos[-1] if suelos else None,
        lista[-1].cierre,
        lista[-1].dia,
        len(techos),
        len(suelos),
    )
