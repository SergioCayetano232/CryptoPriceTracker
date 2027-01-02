"""/zonas: a qué precios ha pasado más días una cripto."""

import math
from dataclasses import dataclass
from datetime import date

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

POR_DEFECTO = 90 * 24
# Con menos días, las barras no dicen nada.
MINIMO = 7
# Las que se leen de un vistazo en el móvil.
TOPE = 8

EJEMPLO = "/zonas bitcoin 90d"


@dataclass(frozen=True)
class Zona:
    desde: float
    hasta: float  # sin llegar: el justo ya es de la siguiente
    dias: int


@dataclass(frozen=True)
class Zonas:
    zonas: list[Zona]  # de la más barata a la más cara, con las vacías de en medio
    contados: int
    primero: date
    ahora: float
    debajo: int  # días que cerró más barata que ahora

    @property
    def mayor(self) -> Zona:
        # Con empate, la más cercana al precio de ahora.
        return max(
            self.zonas,
            key=lambda z: (z.dias, -abs((z.desde + z.hasta) / 2 - self.ahora)),
        )

    def es_la_de_ahora(self, z: Zona) -> bool:
        return z.desde <= self.ahora < z.hasta


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 30d' -> ('bitcoin', 720). Sin tramo, 90 días; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    if horas < MINIMO * 24:
        raise PeriodoError(f"Como poco {MINIMO} días. Ej: {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def _tramo(precio: float, paso: float) -> int:
    # Lo que se suma es por los decimales: 0,3 / 0,1 da 2,9999.
    return math.floor(precio / paso + 1e-9)


def _paso(bajo: float, alto: float) -> float:
    """El número redondo más pequeño con el que salen TOPE zonas o menos."""
    # Si no se ha movido nada, como una estable, un 1 % de lo que vale.
    grado = math.floor(math.log10((alto - bajo) / TOPE or alto / 100))
    while True:
        for redondo in (1, 2, 2.5, 5):
            paso = redondo * 10.0**grado
            if _tramo(alto, paso) - _tramo(bajo, paso) < TOPE:
                return paso
        grado += 1


def calcular(dias: list[tuple[date, float]], ahora: float) -> Zonas | None:
    """dias es el cierre de cada día, sin el de hoy. None si hay muy pocos."""
    if len(dias) < MINIMO:
        return None
    precios = [p for _, p in dias]
    paso = _paso(min(precios), max(precios))
    tramos = [_tramo(p, paso) for p in precios]
    return Zonas(
        zonas=[
            Zona(i * paso, (i + 1) * paso, tramos.count(i))
            for i in range(min(tramos), max(tramos) + 1)
        ],
        contados=len(dias),
        primero=dias[0][0],
        ahora=ahora,
        debajo=sum(p < ahora for p in precios),
    )
