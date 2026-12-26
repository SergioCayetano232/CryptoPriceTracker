"""/chandelier: un stop que cuelga del máximo de 22 días, a tres veces lo que se
mueve en un día normal."""

from dataclasses import dataclass

from .atr import _rango
from .estocastico import Vela

# Los de LeBeau: 22 días es un mes de bolsa, y a tres ATR no salta con el meneo.
PERIODO = 22
VECES = 3
# Uno más para el cierre de antes del primer rango, y otro para el de ayer.
MINIMO = PERIODO + 2
HORAS = 60 * 24


@dataclass(frozen=True)
class Chandelier:
    largo: float  # el stop de quien tiene: el máximo menos VECES ATR
    corto: float  # el de quien apuesta a la baja: el mínimo más VECES ATR
    ayer_largo: float
    ayer_corto: float
    ahora: float
    ayer_precio: float
    atr: float

    @property
    def distancia(self) -> float:
        """Lo que tendría que caer para tocar el stop, en %. Negativa si ya está
        por debajo."""
        return (1 - self.largo / self.ahora) * 100

    @property
    def lado(self) -> str:
        """'sube' mientras el precio aguanta por encima del stop."""
        return "sube" if self.ahora > self.largo else "baja"

    @property
    def salto(self) -> str | None:
        """'baja' si hoy ha perdido el stop de quien tiene, 'sube' si ha pasado
        el de quien apuesta a la baja. None si nada."""
        if self.ayer_precio > self.ayer_largo and self.ahora <= self.largo:
            return "baja"
        if self.ayer_precio < self.ayer_corto and self.ahora >= self.corto:
            return "sube"
        return None


def _stops(lista: list[Vela]) -> tuple[float, float, float]:
    rangos = [_rango(v, a.cierre) for a, v in zip(lista, lista[1:], strict=False)]
    atr = sum(rangos[:PERIODO]) / PERIODO
    for r in rangos[PERIODO:]:
        atr = (atr * (PERIODO - 1) + r) / PERIODO
    ultimos = lista[-PERIODO:]
    alto = max(v.alto for v in ultimos)
    bajo = min(v.bajo for v in ultimos)
    return alto - VECES * atr, bajo + VECES * atr, atr


def calcular(lista: list[Vela]) -> Chandelier | None:
    """None si no hay MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    largo, corto, atr = _stops(lista)
    ayer_largo, ayer_corto, _ = _stops(lista[:-1])
    return Chandelier(
        largo,
        corto,
        ayer_largo,
        ayer_corto,
        lista[-1].cierre,
        lista[-2].cierre,
        atr,
    )
