"""/calendario: el mes de una cripto, cada día en verde o en rojo."""

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta

from ..informes.mes import MESES
from ..nucleo.simbolos import a_id

EJEMPLO = "/calendario bitcoin octubre"

# Menos que esto sale como 0,0%, y un 0,0% en rojo parece un error.
IGUAL = 0.05


class CalendarioError(Exception):
    """No se entiende qué mes o qué cripto."""


@dataclass(frozen=True)
class Casilla:
    dia: date
    cambio: float | None  # en %; None si ese día o el anterior no tengo precio
    futuro: bool = False


@dataclass(frozen=True)
class Mes:
    año: int
    mes: int
    casillas: list[Casilla]
    # Del cierre del mes anterior al último día; sin él, desde el primero que tenga.
    cambio: float | None

    @property
    def con_dato(self) -> list[Casilla]:
        return [c for c in self.casillas if c.cambio is not None]

    @property
    def verdes(self) -> int:
        return sum(1 for c in self.con_dato if c.cambio > 0)

    @property
    def rojos(self) -> int:
        return sum(1 for c in self.con_dato if c.cambio < 0)

    @property
    def mejor(self) -> Casilla | None:
        return max(self.con_dato, key=lambda c: c.cambio, default=None)

    @property
    def peor(self) -> Casilla | None:
        return min(self.con_dato, key=lambda c: c.cambio, default=None)


def interpretar(argumento: str, hoy: date) -> tuple[str, int, int | None]:
    """'btc octubre' -> ('bitcoin', año, 10). Sin mes, el de hoy; sin cripto, ''.

    'btc 2025' es el año entero, con None en el mes. Un mes que aún no ha llegado
    este año es el del año pasado, si no dices cuál.
    """
    partes = argumento.lower().split()
    año = mes = None
    if partes and re.fullmatch(r"20\d\d", partes[-1]):
        año = int(partes.pop())
    if partes and partes[-1] in MESES:
        mes = MESES.index(partes.pop()) + 1
    if len(partes) > 1:
        raise CalendarioError(f"Escríbelo así: {EJEMPLO}")
    if año is None:
        mes = mes or hoy.month
        año = hoy.year if mes <= hoy.month else hoy.year - 1
    elif (año, mes or 1) > (hoy.year, hoy.month):
        raise CalendarioError("Eso aún no ha llegado.")
    return (a_id(partes[0]) if partes else ""), año, mes


def vecinos(
    año: int, mes: int | None, primero: date, hoy: date
) -> tuple[tuple[int, int | None] | None, tuple[int, int | None] | None]:
    """(el de antes, el de después), en (año, mes). None si ahí no hay nada que ver."""
    if mes is None:
        antes, despues = (año - 1, None), (año + 1, None)
        return (
            antes if primero.year < año else None,
            despues if año < hoy.year else None,
        )
    antes = (año, mes - 1) if mes > 1 else (año - 1, 12)
    despues = (año, mes + 1) if mes < 12 else (año + 1, 1)
    return (
        antes if (primero.year, primero.month) <= antes else None,
        despues if despues <= (hoy.year, hoy.month) else None,
    )


def calcular(dias: list[tuple[date, float]], año: int, mes: int, hoy: date) -> Mes:
    """dias es el último precio de cada día (sale de por_dias), con el mes anterior."""
    precio = dict(dias)
    total = calendar.monthrange(año, mes)[1]
    casillas = []
    for n in range(1, total + 1):
        dia = date(año, mes, n)
        if dia > hoy:
            casillas.append(Casilla(dia, None, futuro=True))
            continue
        ayer = precio.get(dia - timedelta(days=1))
        cambio = None
        if ayer and dia in precio:
            cambio = (precio[dia] / ayer - 1) * 100
            if abs(cambio) < IGUAL:
                cambio = 0.0
        casillas.append(Casilla(dia, cambio))

    # Desde el cierre del día antes del 1; si no lo tengo, desde el primero del mes.
    inicio = date(año, mes, 1) - timedelta(days=1)
    fin = min(date(año, mes, total), hoy)
    del_mes = sorted((d, p) for d, p in dias if inicio <= d <= fin)
    cambio = None
    if len(del_mes) >= 2 and del_mes[0][1]:
        cambio = (del_mes[-1][1] / del_mes[0][1] - 1) * 100
    return Mes(año, mes, casillas, cambio)


def semanas(m: Mes) -> list[list[Casilla | None]]:
    """Filas de lunes a domingo, con None en los huecos de los bordes."""
    filas: list[list[Casilla | None]] = []
    fila: list[Casilla | None] = [None] * m.casillas[0].dia.weekday()
    for c in m.casillas:
        fila.append(c)
        if len(fila) == 7:
            filas.append(fila)
            fila = []
    if fila:
        filas.append(fila + [None] * (7 - len(fila)))
    return filas


@dataclass(frozen=True)
class Año:
    año: int
    meses: list[Mes]  # los doce, también los que faltan por llegar
    # Desde el cierre del año anterior; sin él, desde el primer día que tenga.
    cambio: float | None

    @property
    def casillas(self) -> list[Casilla]:
        return [c for m in self.meses for c in m.casillas]

    @property
    def con_dato(self) -> list[Casilla]:
        return [c for c in self.casillas if c.cambio is not None]

    @property
    def verdes(self) -> int:
        return sum(m.verdes for m in self.meses)

    @property
    def rojos(self) -> int:
        return sum(m.rojos for m in self.meses)

    @property
    def mejor(self) -> Casilla | None:
        return max(self.con_dato, key=lambda c: c.cambio, default=None)

    @property
    def peor(self) -> Casilla | None:
        return min(self.con_dato, key=lambda c: c.cambio, default=None)

    @property
    def con_cambio(self) -> list[Mes]:
        return [m for m in self.meses if m.cambio is not None]


def calcular_año(dias: list[tuple[date, float]], año: int, hoy: date) -> Año:
    """Como calcular, con los doce meses. dias trae también el 31 de diciembre."""
    inicio, fin = date(año - 1, 12, 31), min(date(año, 12, 31), hoy)
    del_año = sorted((d, p) for d, p in dias if inicio <= d <= fin)
    cambio = None
    if len(del_año) >= 2 and del_año[0][1]:
        cambio = (del_año[-1][1] / del_año[0][1] - 1) * 100
    return Año(año, [calcular(dias, año, mes, hoy) for mes in range(1, 13)], cambio)
