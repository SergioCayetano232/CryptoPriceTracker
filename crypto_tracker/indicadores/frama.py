"""/frama: la media fractal de Ehlers, que corre cuando el precio va en línea
recta y casi se para cuando va de lado."""

from dataclasses import dataclass
from math import exp, log

from .estocastico import Vela

PERIODO = 16  # par: se parte en dos mitades
MITAD = PERIODO // 2
# Ehlers la deja entre lo de una media de 200 días y seguir al precio sin más.
LENTA = 0.01
# Con menos, la media aún arrastra el primer precio.
MINIMO = 2 * PERIODO
HORAS = 90 * 24
PLANO = 1e-9


@dataclass(frozen=True)
class Frama:
    valor: float
    ayer: float
    ahora: float  # el precio
    ayer_precio: float
    dimension: float  # de 1 (en línea recta) a 2 (de lado, llenándolo todo)
    peso: float  # lo que cuenta el precio de hoy, de LENTA a 1

    @property
    def lado(self) -> str:
        return "sube" if self.valor > self.ayer else "baja"

    @property
    def separado(self) -> float:
        """Lo que el precio se separa de ella, en %."""
        return (self.ahora / self.valor - 1) * 100

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy el precio la ha pasado hacia arriba, 'baja' al revés."""
        antes = self.ayer_precio / self.ayer - 1
        hoy = self.ahora / self.valor - 1
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None


def _ancho(velas: list[Vela]) -> float:
    return (max(v.alto for v in velas) - min(v.bajo for v in velas)) / len(velas)


def _dimension(tramo: list[Vela]) -> float:
    n1 = _ancho(tramo[:MITAD])
    n2 = _ancho(tramo[MITAD:])
    n3 = _ancho(tramo)
    # Sin moverse nada no hay forma que medir: como de lado.
    if n1 + n2 <= 0 or n3 <= 0:
        return 2.0
    return min(2.0, max(1.0, (log(n1 + n2) - log(n3)) / log(2)))


def calcular(lista: list[Vela]) -> Frama | None:
    """None sin MINIMO días seguidos con precio. lista sale de estocastico.velas."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    medias = [lista[PERIODO - 1].cierre]
    dimension, peso = 2.0, LENTA
    for i in range(PERIODO, len(lista)):
        dimension = _dimension(lista[i - PERIODO + 1 : i + 1])
        peso = min(1.0, max(LENTA, exp(-4.6 * (dimension - 1))))
        medias.append(peso * lista[i].cierre + (1 - peso) * medias[-1])
    return Frama(
        medias[-1], medias[-2], lista[-1].cierre, lista[-2].cierre, dimension, peso
    )
