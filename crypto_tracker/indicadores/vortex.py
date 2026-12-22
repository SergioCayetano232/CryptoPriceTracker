"""/vortex: si hay tendencia y hacia dónde, con cuánto empuja cada lado."""

from dataclasses import dataclass

from .atr import _rango
from .estocastico import Vela

PERIODO = 14
# A menos de esto, las dos líneas van juntas y no manda ninguna.
EMPATE = 0.05
# Uno para el primer rango y otro para saber cómo estaba ayer.
MINIMO = PERIODO + 2
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Vortex:
    mas: float  # VI+: lo que empuja hacia arriba
    menos: float  # VI-: lo que empuja hacia abajo
    ayer_mas: float
    ayer_menos: float

    @property
    def lado(self) -> str:
        if abs(self.mas - self.menos) < EMPATE:
            return "ninguno"
        return "sube" if self.mas > self.menos else "baja"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha pasado a mandar ese lado; None si no."""
        if (self.ayer_mas > self.ayer_menos) == (self.mas > self.menos):
            return None
        return "sube" if self.mas > self.menos else "baja"


def _lineas(tramo: list[Vela]) -> tuple[float, float]:
    """VI+ y VI- de tramo[1:], cada vela contra la de antes."""
    arriba = abajo = rango = 0.0
    for antes, v in zip(tramo, tramo[1:], strict=False):
        arriba += abs(v.alto - antes.bajo)
        abajo += abs(v.bajo - antes.alto)
        rango += _rango(v, antes.cierre)
    # Sin moverse nada en dos semanas, los dos lados empatan.
    if not rango:
        return 1.0, 1.0
    return arriba / rango, abajo / rango


def calcular(lista: list[Vela]) -> Vortex | None:
    """None sin MINIMO días seguidos con precio, o con uno solo cada día."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    # Con un precio al día, máximo, mínimo y cierre son lo mismo y las dos líneas
    # salen siempre 1: no dice nada.
    if all(v.alto == v.bajo for v in lista[-MINIMO:]):
        return None
    mas, menos = _lineas(lista[-PERIODO - 1 :])
    ayer_mas, ayer_menos = _lineas(lista[-PERIODO - 2 : -1])
    return Vortex(mas, menos, ayer_mas, ayer_menos)
