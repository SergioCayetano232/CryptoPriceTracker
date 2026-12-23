"""/masa: el índice de masa, que avisa de un giro cuando el rango se ensancha."""

from dataclasses import dataclass

from .estocastico import Vela
from .macd import _media

MEDIA = 9
SUMA = 25
# El «bulto» de Dorsey: pasa de 27 y luego vuelve por debajo de 26,5.
ALTO = 27
VUELTA = 26.5
# Si el bulto acabó hace más de esto, ya no lo cuento como reciente.
RECIENTE = 10
# Las dos medias se comen MEDIA - 1 días cada una, y luego van los 25 de la suma.
MINIMO = 2 * (MEDIA - 1) + SUMA
HORAS = (MINIMO + RECIENTE + 2) * 24


@dataclass(frozen=True)
class Masa:
    valor: float
    maximo: float  # lo más alto de los últimos RECIENTE días
    giro_hace: int | None  # días desde que se completó el bulto; None si no hay
    cambio: float  # % del precio en los SUMA días, para saber qué se daría la vuelta

    @property
    def estado(self) -> str:
        if self.giro_hace is not None:
            return "giro"
        return "alerta" if self.valor > ALTO else "normal"


def _serie(lista: list[Vela]) -> list[float]:
    rangos = [v.alto - v.bajo for v in lista]
    una = _media(rangos, MEDIA)
    dos = _media(una, MEDIA)
    # Sin rango en un día cualquiera la división no vale; lo cuento como 1.
    cocientes = [
        u / d if d else 1.0 for u, d in zip(una[MEDIA - 1 :], dos, strict=True)
    ]
    return [
        sum(cocientes[i - SUMA + 1 : i + 1]) for i in range(SUMA - 1, len(cocientes))
    ]


def _giro(serie: list[float]) -> int | None:
    """Días desde la última vez que bajó de VUELTA después de pasar de ALTO."""
    arriba = False
    giro = None
    for i, v in enumerate(serie):
        if v > ALTO:
            arriba = True
        elif arriba and v < VUELTA:
            arriba = False
            giro = i
    if giro is None or len(serie) - 1 - giro > RECIENTE:
        return None
    return len(serie) - 1 - giro


def calcular(lista: list[Vela]) -> Masa | None:
    """None sin MINIMO días seguidos con precio, o con uno solo cada día."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    if all(v.alto == v.bajo for v in lista[-MINIMO:]):
        return None
    serie = _serie(lista)
    cambio = (lista[-1].cierre / lista[-SUMA].cierre - 1) * 100
    return Masa(serie[-1], max(serie[-RECIENTE:]), _giro(serie), cambio)
