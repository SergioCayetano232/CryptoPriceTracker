"""/fisher: la transformada de Fisher de Ehlers, que estira los extremos para que
los giros se vean claros."""

import math
from dataclasses import dataclass

from .estocastico import Vela

PERIODO = 10
# Pasado esto, el precio está estirado y suele darse la vuelta pronto.
EXTREMO = 1.5
# Se arrastra a sí misma: los primeros días aún se acuerdan de dónde empezó.
MINIMO = PERIODO + 20
HORAS = 60 * 24
# En el borde el logaritmo se va al infinito: lo dejo justo antes.
TOPE = 0.999
# Moverse menos que esto es quedarse igual: son restos de los decimales.
PLANO = 1e-6


@dataclass(frozen=True)
class Fisher:
    valor: float
    ayer: float  # el disparador: la propia curva un día antes
    anteayer: float

    @property
    def giro(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado la de ayer hacia ese lado."""
        antes, hoy = self.ayer - self.anteayer, self.valor - self.ayer
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None

    @property
    def zona(self) -> str:
        if self.valor >= EXTREMO:
            return "alta"
        return "baja" if self.valor <= -EXTREMO else "media"


def calcular(lista: list[Vela]) -> Fisher | None:
    """None sin MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    medios = [(v.alto + v.bajo) / 2 for v in lista]
    x, curva = 0.0, [0.0]
    for i in range(PERIODO - 1, len(medios)):
        tramo = medios[i - PERIODO + 1 : i + 1]
        techo, suelo = max(tramo), min(tramo)
        # Sin moverse en diez días, en medio.
        donde = (medios[i] - suelo) / (techo - suelo) - 0.5 if techo > suelo else 0
        x = max(-TOPE, min(TOPE, 0.66 * donde + 0.67 * x))
        curva.append(0.5 * math.log((1 + x) / (1 - x)) + 0.5 * curva[-1])
    return Fisher(curva[-1], curva[-2], curva[-3])
