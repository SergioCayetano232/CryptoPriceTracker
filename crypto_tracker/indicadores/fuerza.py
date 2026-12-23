"""/fuerza: el índice de fuerza de Elder, lo que se mueve el precio por lo negociado."""

from dataclasses import dataclass

from .macd import _media
from .mfi import Dia

LARGA = 13
CORTA = 2
# Con el doble la media ya no depende de por dónde empezó; uno más para el
# primer cambio.
MINIMO = LARGA * 2 + 1
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Fuerza:
    # Lo que cambia al día de media, en %, pesando cada día por lo negociado. Es el
    # índice de Elder dividido por el volumen medio, que en dinero no se lee.
    larga: float
    corta: float

    @property
    def lectura(self) -> str:
        if self.larga > 0:
            return "sube" if self.corta >= 0 else "respiro"
        return "baja" if self.corta <= 0 else "rebote"


def _empuje(tramo: list[Dia], n: int) -> float:
    fuerzas = [
        (d.cierre / antes.cierre - 1) * 100 * d.volumen
        for antes, d in zip(tramo, tramo[1:], strict=False)
    ]
    volumenes = [d.volumen for d in tramo[1:]]
    return _media(fuerzas, n)[-1] / _media(volumenes, n)[-1]


def calcular(lista: list[Dia]) -> Fuerza | None:
    """None sin MINIMO días seguidos con precio y volumen."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    tramo = lista[inicio:]
    if len(tramo) < MINIMO:
        return None
    return Fuerza(_empuje(tramo, LARGA), _empuje(tramo, CORTA))
