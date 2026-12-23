"""/elder: la fuerza de los que compran y de los que venden, contra la media de 13."""

from dataclasses import dataclass

from .estocastico import Vela
from .macd import _media

PERIODO = 13
# Con el doble la media ya no depende de por dónde empezó.
MINIMO = PERIODO * 2
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Elder:
    toros: float  # lo que sube el máximo del día sobre la media, en % de la media
    osos: float  # lo que baja el mínimo bajo la media (negativo si queda debajo)
    ayer_toros: float
    ayer_osos: float
    media_sube: bool

    @property
    def lectura(self) -> str:
        # Lo que buscaba Elder: la media a favor y el otro lado perdiendo fuelle.
        if self.media_sube and self.osos < 0 and self.osos > self.ayer_osos:
            return "compra"
        if not self.media_sube and self.toros > 0 and self.toros < self.ayer_toros:
            return "venta"
        return "sube" if self.media_sube else "baja"


def calcular(lista: list[Vela]) -> Elder | None:
    """None sin MINIMO días seguidos con precio, o con uno solo cada día."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    # Con un precio al día el máximo y el mínimo son el cierre y los dos lados
    # dicen lo mismo.
    if all(v.alto == v.bajo for v in lista[-PERIODO:]):
        return None
    medias = _media([v.cierre for v in lista], PERIODO)
    hoy, ayer = lista[-1], lista[-2]

    def pct(x: float, media: float) -> float:
        return (x / media - 1) * 100

    return Elder(
        toros=pct(hoy.alto, medias[-1]),
        osos=pct(hoy.bajo, medias[-1]),
        ayer_toros=pct(ayer.alto, medias[-2]),
        ayer_osos=pct(ayer.bajo, medias[-2]),
        media_sube=medias[-1] > medias[-2],
    )
