"""/vwma: la media de 20 días pesando cada día por lo que se negoció, junto a la
normal, para ver si el volumen va con las subidas o con las bajadas."""

from dataclasses import dataclass

from .obv import Dia

PERIODO = 20
# Uno más para saber cómo estaba ayer.
MINIMO = PERIODO + 1
HORAS = 90 * 24
# Por debajo de esto, las dos medias van juntas y el volumen no dice nada.
JUNTAS = 0.25
PLANO = 1e-9


@dataclass(frozen=True)
class Vwma:
    valor: float
    ayer: float
    normal: float  # la simple de los mismos días
    ahora: float
    ayer_precio: float

    @property
    def diferencia(self) -> float:
        """Lo que va la de volumen por encima de la normal, en %."""
        return (self.valor / self.normal - 1) * 100

    @property
    def volumen(self) -> str:
        """'subidas' si se negocia más cuando está caro; 'bajadas', al revés."""
        if self.diferencia >= JUNTAS:
            return "subidas"
        return "bajadas" if self.diferencia <= -JUNTAS else "igual"

    @property
    def separado(self) -> float:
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


def _vwma(tramo: list[Dia]) -> float:
    total = sum(d.volumen for d in tramo)
    return sum(d.cierre * d.volumen for d in tramo) / total


def calcular(lista: list[Dia]) -> Vwma | None:
    """None sin MINIMO días seguidos con precio y volumen. lista sale de obv.dias."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    hoy = lista[-PERIODO:]
    return Vwma(
        _vwma(hoy),
        _vwma(lista[-PERIODO - 1 : -1]),
        sum(d.cierre for d in hoy) / PERIODO,
        lista[-1].cierre,
        lista[-2].cierre,
    )
