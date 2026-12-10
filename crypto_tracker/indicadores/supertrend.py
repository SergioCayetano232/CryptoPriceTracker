"""/supertrend: una línea que sigue al precio y se da la vuelta cuando la cruza."""

from dataclasses import dataclass
from datetime import date

from .atr import _rango
from .estocastico import Vela

# Los de TradingView y casi todas las webs: ATR de 10 días y la línea a 3 veces.
PERIODO = 10
VECES = 3.0
MINIMO = PERIODO + 2
HORAS = 90 * 24


@dataclass(frozen=True)
class Supertrend:
    linea: float
    sube: bool
    ahora: float
    giro: date | None  # el día que se dio la vuelta; None si no lo ha hecho
    desde: date  # el primer día con línea
    dias: int

    @property
    def distancia(self) -> float:
        """Lo que le falta al precio para tocar la línea, en %."""
        return (self.linea / self.ahora - 1) * 100


def calcular(lista: list[Vela]) -> Supertrend | None:
    """None si no hay MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None

    rangos = [_rango(v, a.cierre) for a, v in zip(lista, lista[1:], strict=False)]
    atr = sum(rangos[:PERIODO]) / PERIODO
    arriba = abajo = None
    sube, giro = True, None
    # La vela i + 1 va con el rango i: el primer ATR sale de las PERIODO primeras.
    for i in range(PERIODO - 1, len(rangos)):
        if i >= PERIODO:
            atr = (atr * (PERIODO - 1) + rangos[i]) / PERIODO
        antes, v = lista[i], lista[i + 1]
        medio = (v.alto + v.bajo) / 2
        nuevo_arriba, nuevo_abajo = medio + VECES * atr, medio - VECES * atr
        # Cada banda solo se mueve a favor, salvo que el precio la haya roto.
        if arriba is None or nuevo_arriba < arriba or antes.cierre > arriba:
            arriba = nuevo_arriba
        if abajo is None or nuevo_abajo > abajo or antes.cierre < abajo:
            abajo = nuevo_abajo
        if i == PERIODO - 1:
            sube = v.cierre >= medio
        elif sube and v.cierre < abajo:
            sube, giro = False, v.dia
        elif not sube and v.cierre > arriba:
            sube, giro = True, v.dia

    return Supertrend(
        abajo if sube else arriba,
        sube,
        lista[-1].cierre,
        giro,
        lista[PERIODO].dia,
        len(lista),
    )
