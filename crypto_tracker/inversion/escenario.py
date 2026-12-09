"""/escenario: lo que haría tu cartera si bitcoin cae (o sube) un tanto."""

from dataclasses import dataclass

from ..avisos.estables import ESTABLES
from ..nucleo.simbolos import a_id
from .cartera import Valor

BITCOIN = "bitcoin"
EJEMPLO = "/escenario -30%"
# Más allá de esto ya no es un escenario, es ciencia ficción.
TOPE = 500


class EscenarioError(Exception):
    pass


@dataclass(frozen=True)
class Fila:
    coin_id: str
    valor: float
    beta: float | None  # None: sin días bastantes, cuenta como bitcoin

    def cambio(self, movimiento: float) -> float:
        """El % que se movería. Nada cae más de un 100%."""
        return max(-100.0, (1.0 if self.beta is None else self.beta) * movimiento)

    def despues(self, movimiento: float) -> float:
        return self.valor * (1 + self.cambio(movimiento) / 100)


@dataclass(frozen=True)
class Escenario:
    movimiento: float  # lo que se mueve bitcoin, en %
    filas: list[Fila]

    @property
    def antes(self) -> float:
        return sum(f.valor for f in self.filas)

    @property
    def despues(self) -> float:
        return sum(f.despues(self.movimiento) for f in self.filas)

    @property
    def porcentaje(self) -> float:
        return (self.despues / self.antes - 1) * 100

    @property
    def sin_datos(self) -> list[str]:
        return [f.coin_id for f in self.filas if f.beta is None]


def interpretar(argumento: str) -> float:
    """'btc -30%' o '-30' -> -30. Solo contra bitcoin, que es el que manda."""
    partes = argumento.replace("%", " ").split()
    if len(partes) == 2:
        if a_id(partes[0]) != BITCOIN:
            raise EscenarioError(
                f"Va solo con bitcoin, que es el que arrastra al resto. Así: {EJEMPLO}"
            )
        partes.pop(0)
    if len(partes) != 1:
        raise EscenarioError(f"Dime cuánto se mueve bitcoin. Así: {EJEMPLO}")
    try:
        valor = float(partes[0].replace(",", "."))
    except ValueError:
        raise EscenarioError(f"No entiendo «{partes[0]}». Así: {EJEMPLO}") from None
    if not valor or valor <= -100 or valor > TOPE:
        raise EscenarioError(
            f"Ponme algo entre -99% y +{TOPE}%, sin el cero. Así: {EJEMPLO}"
        )
    return valor


def calcular(
    valores: list[Valor], betas: dict[str, float | None], movimiento: float
) -> Escenario | None:
    """None si la cartera no vale nada. Bitcoin va con 1 y las estables con 0."""
    filas = []
    for v in valores:
        if v.valor <= 0:
            continue
        if v.coin_id == BITCOIN:
            b = 1.0
        elif v.coin_id in ESTABLES:
            b = 0.0
        else:
            b = betas.get(v.coin_id)
        filas.append(Fila(v.coin_id, v.valor, b))
    if not filas:
        return None
    # Primero las que más dinero mueven, que son las que hay que mirar.
    filas.sort(key=lambda f: abs(f.despues(movimiento) - f.valor), reverse=True)
    return Escenario(movimiento, filas)
