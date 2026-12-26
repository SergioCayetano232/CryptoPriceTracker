"""/nvi: el índice de volumen negativo, lo que hace el precio los días que se
negocia menos que el anterior."""

from dataclasses import dataclass

from .macd import _media
from .obv import Dia

DIAS = 60
# Fosback lo compara con su media de un año; con lo que guarda el bot, de 30 días.
MEDIA = 30
HORAS = (DIAS + 2) * 24
BASE = 1000.0


@dataclass(frozen=True)
class Nvi:
    nvi: float
    media: float
    cambio: float  # el precio en los DIAS días, en %
    tranquilos: float  # el precio contando solo los días de menos volumen, en %
    movidos: float  # y solo los de más, que es el índice de volumen positivo
    dias_tranquilos: int

    @property
    def encima(self) -> bool:
        return self.nvi > self.media


def calcular(lista: list[Dia], n: int = DIAS) -> Nvi | None:
    """None si no hay n + 1 días seguidos con precio y volumen."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:][-(n + 1) :]
    if len(lista) < n + 1:
        return None
    nvi, pvi = [BASE], BASE
    tranquilos = 0
    for antes, d in zip(lista, lista[1:], strict=False):
        dia = d.cierre / antes.cierre
        # Con el mismo volumen no cuenta en ninguno, como en el de Fosback.
        if d.volumen < antes.volumen:
            nvi.append(nvi[-1] * dia)
            tranquilos += 1
        else:
            nvi.append(nvi[-1])
            if d.volumen > antes.volumen:
                pvi *= dia
    return Nvi(
        nvi[-1],
        _media(nvi, MEDIA)[-1],
        (lista[-1].cierre / lista[0].cierre - 1) * 100,
        (nvi[-1] / BASE - 1) * 100,
        (pvi / BASE - 1) * 100,
        tranquilos,
    )
