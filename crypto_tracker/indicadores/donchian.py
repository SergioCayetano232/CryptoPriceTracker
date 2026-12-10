"""/donchian: el canal entre lo más alto y lo más bajo de 20 días, y si lo rompe."""

from dataclasses import dataclass

from .estocastico import Vela

DIAS = 20
# Los 20 de antes, el de hoy y uno de margen por la hora.
HORAS = (DIAS + 2) * 24
MINIMO = DIAS + 1


@dataclass(frozen=True)
class Donchian:
    techo: float
    suelo: float
    ahora: float

    @property
    def rompe(self) -> str | None:
        if self.ahora > self.techo:
            return "arriba"
        if self.ahora < self.suelo:
            return "abajo"
        return None

    @property
    def posicion(self) -> float:
        """De 0 en el suelo a 100 en el techo. Fuera del canal pasa de ahí."""
        if self.techo == self.suelo:
            return 50.0
        return (self.ahora - self.suelo) / (self.techo - self.suelo) * 100

    @property
    def ancho(self) -> float:
        """Lo que va del suelo al techo, en % del suelo."""
        return (self.techo / self.suelo - 1) * 100


def calcular(lista: list[Vela]) -> Donchian | None:
    """El canal de los DIAS días de antes de hoy, sin contar hoy: si contara,
    el precio nunca podría salirse. None sin MINIMO días seguidos."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    antes = lista[-(DIAS + 1) : -1]
    return Donchian(
        max(v.alto for v in antes), min(v.bajo for v in antes), lista[-1].cierre
    )
