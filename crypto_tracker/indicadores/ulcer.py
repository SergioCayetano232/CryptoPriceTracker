"""/ulcer: cuánto duelen las caídas, contando lo hondas y lo largas que son."""

import math
from dataclasses import dataclass
from datetime import date, datetime

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

POR_DEFECTO = 90 * 24
EJEMPLO = "/ulcer bitcoin 90d"
MINIMO = 7
# Por debajo de 5 apenas se nota; por encima de 15 es para no mirar.
TRANQUILA = 5
DURA = 15


@dataclass(frozen=True)
class Ulcer:
    indice: float
    peor: float  # la caída más honda desde el máximo de antes, en %
    abajo: float  # % de los días que cerró por debajo de su máximo
    dias: int

    @property
    def nivel(self) -> str:
        if self.indice < TRANQUILA:
            return "tranquila"
        return "dura" if self.indice > DURA else "normal"


def interpretar(argumento: str) -> tuple[str, float]:
    """'cartera 30d' -> ('cartera', 720). Sin tramo, 90 días; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    if horas < MINIMO * 24:
        raise PeriodoError(f"Como poco {MINIMO} días, por ejemplo {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def cierres(serie: list[tuple[datetime, float]]) -> list[float]:
    """El último valor de cada día. Con todos, el día que más se guardó pesaría más."""
    por_dia: dict[date, float] = {}
    for cuando, valor in serie:
        por_dia[cuando.astimezone().date()] = valor
    return [por_dia[d] for d in sorted(por_dia)]


def calcular(lista: list[float]) -> Ulcer | None:
    """None con menos de MINIMO días."""
    if len(lista) < MINIMO:
        return None
    maximo, caidas = lista[0], []
    for valor in lista:
        maximo = max(maximo, valor)
        caidas.append((valor / maximo - 1) * 100)
    indice = math.sqrt(sum(c * c for c in caidas) / len(caidas))
    abajo = sum(1 for c in caidas if c < 0) / len(caidas) * 100
    return Ulcer(indice, min(caidas), abajo, len(lista))
