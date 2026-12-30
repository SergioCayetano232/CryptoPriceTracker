"""/caidas: todas las caídas fuertes y lo que tardó en recuperarse de cada una."""

import re
from dataclasses import dataclass
from datetime import date
from statistics import median

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

EJEMPLO = "/caidas bitcoin 10%"

CAIDA = 10.0
MINIMO, MAXIMO = 2, 90

_PORCENTAJE = re.compile(r"-?(\d+(?:[.,]\d+)?)%?")


@dataclass(frozen=True)
class Bajada:
    pico: date
    valle: date
    hondo: float  # en %, negativo
    vuelta: date | None  # None si aún no ha vuelto al pico

    @property
    def tardo(self) -> int | None:
        """Días desde el pico hasta volver a él."""
        return None if self.vuelta is None else (self.vuelta - self.pico).days


@dataclass(frozen=True)
class Caidas:
    minimo: float
    lista: list[Bajada]  # de la más vieja a la más nueva
    desde: date
    ahora: float  # lo que está por debajo de su último pico, en %

    @property
    def tipico(self) -> float | None:
        """La mediana de lo que tardó. None si no se ha recuperado de ninguna."""
        dias = [b.tardo for b in self.lista if b.tardo is not None]
        return median(dias) if dias else None

    @property
    def abierta(self) -> Bajada | None:
        """La última, si aún no se ha recuperado."""
        return self.lista[-1] if self.lista and not self.lista[-1].vuelta else None


def interpretar(argumento: str) -> tuple[str, float, float | None]:
    """'bitcoin 10% 90d' -> ('bitcoin', 10, 2160). Sin tramo (None) va con todo lo
    guardado y sin cripto, ''."""
    minimo, horas, resto = CAIDA, None, []
    for parte in argumento.split():
        numero = _PORCENTAJE.fullmatch(parte)
        # Un "30d" es el tramo; un "5" a secas, el porcentaje.
        if numero:
            minimo = float(numero[1].replace(",", "."))
            if not MINIMO <= minimo <= MAXIMO:
                raise PeriodoError(f"Entre un {MINIMO}% y un {MAXIMO}%: {EJEMPLO}")
        elif es_tramo(parte):
            horas = leer(parte)
        else:
            resto.append(parte)
    if len(resto) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    return (a_id(resto[0]) if resto else ""), minimo, horas


def calcular(dias: list[tuple[date, float]], minimo: float) -> Caidas | None:
    """dias es el precio al final de cada día. None con menos de dos."""
    dias = [(dia, p) for dia, p in dias if p > 0]
    if len(dias) < 2:
        return None

    lista = []
    pico = valle = dias[0]

    def cerrar(vuelta: date | None) -> None:
        hondo = (valle[1] / pico[1] - 1) * 100
        # Redondeado, que un -10 % justo sale -9,999999.
        if round(hondo, 6) <= -minimo:
            lista.append(Bajada(pico[0], valle[0], hondo, vuelta))

    for dia, precio in dias[1:]:
        # Hasta que no vuelve al pico es la misma caída, aunque rebote por medio.
        if precio >= pico[1]:
            cerrar(dia)
            pico = valle = (dia, precio)
        elif precio < valle[1]:
            valle = (dia, precio)
    cerrar(None)
    return Caidas(minimo, lista, dias[0][0], (dias[-1][1] / pico[1] - 1) * 100)
