"""/lateral: si va de lado o con tendencia, con el índice de choppiness."""

from dataclasses import dataclass
from math import log10

from .atr import _rango
from .estocastico import Vela

PERIODO = 14
# Los cortes de siempre, sacados de Fibonacci: 61,8 y 38,2.
LADO = 61.8
TENDENCIA = 38.2
# Uno más para el rango del primer día, que mira el cierre de antes.
MINIMO = PERIODO + 1
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Lateral:
    valor: float  # de 0 (todo en una dirección) a 100 (ida y vuelta sin llegar a nada)
    cambio: float  # % del precio en esos días, para decir hacia dónde va

    @property
    def zona(self) -> str:
        if self.valor >= LADO:
            return "lado"
        return "tendencia" if self.valor <= TENDENCIA else "medio"

    @property
    def hacia(self) -> str:
        return "sube" if self.cambio >= 0 else "baja"


def calcular(lista: list[Vela]) -> Lateral | None:
    """None sin MINIMO días seguidos con precio, o con uno solo cada día."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    tramo = lista[-MINIMO:]
    dias = tramo[1:]
    # Con un precio al día no hay recorrido dentro de cada día: no dice nada.
    if all(v.alto == v.bajo for v in dias):
        return None
    recorrido = sum(
        _rango(v, antes.cierre) for antes, v in zip(tramo, dias, strict=False)
    )
    ancho = max(v.alto for v in dias) - min(v.bajo for v in dias)
    # Lo que anda cada día contra lo que llega en total: si es lo mismo, ha ido
    # siempre hacia el mismo lado y sale 0.
    valor = 100 * log10(recorrido / ancho) / log10(PERIODO)
    cambio = (dias[-1].cierre / tramo[0].cierre - 1) * 100
    return Lateral(min(max(valor, 0.0), 100.0), cambio)
