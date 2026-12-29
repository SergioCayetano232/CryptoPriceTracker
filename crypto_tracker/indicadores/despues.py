"""/despues: qué suele hacer en los días siguientes a una caída (o subida) fuerte."""

import re
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import median

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

EJEMPLO = "/despues bitcoin -5%"

CAIDA = -5.0
MINIMO, MAXIMO = 1, 50
PLAZOS = (1, 3, 7)
# Con menos veces, lo que salga es casualidad y hay que decirlo.
POCAS = 5

_PORCENTAJE = re.compile(r"([+-]?)(\d+(?:[.,]\d+)?)%?")


@dataclass(frozen=True)
class Plazo:
    dias: int
    veces: int
    suben: int
    tipico: float  # la mediana, en %: una sola barbaridad movería la media
    normal: float  # lo mismo empezando cualquier otro día


@dataclass(frozen=True)
class Despues:
    cambio: float  # lo que se pidió, en %
    veces: int
    ultima: tuple[date, float]  # el día y lo que se movió
    plazos: list[Plazo]
    desde: date


def interpretar(argumento: str) -> tuple[str, float, float | None]:
    """'bitcoin -5% 90d' -> ('bitcoin', -5, 2160). Sin signo es una caída, sin
    tramo (None) va con todo lo guardado y sin cripto, ''."""
    cambio, horas, resto = CAIDA, None, []
    for parte in argumento.split():
        numero = _PORCENTAJE.fullmatch(parte)
        # Un "30d" es el tramo; un "5" a secas, el porcentaje.
        if numero:
            valor = float(numero[2].replace(",", "."))
            if not MINIMO <= valor <= MAXIMO:
                raise PeriodoError(f"Entre un {MINIMO}% y un {MAXIMO}%: {EJEMPLO}")
            cambio = valor if numero[1] == "+" else -valor
        elif es_tramo(parte):
            horas = leer(parte)
        else:
            resto.append(parte)
    if len(resto) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    return (a_id(resto[0]) if resto else ""), cambio, horas


def calcular(dias: list[tuple[date, float]], cambio: float) -> Despues | None:
    """dias es el cierre de cada día, sin el de hoy, que está a medias. None si no
    se ha movido así ningún día."""
    precios = {dia: p for dia, p in dias if p > 0}
    movidos = {
        dia: (p / precios[ayer] - 1) * 100
        for dia, p in precios.items()
        if (ayer := dia - timedelta(days=1)) in precios
    }

    def llega(movido: float) -> bool:
        # Redondeado, que un -5 % justo sale -4,999999.
        movido = round(movido, 6)
        return movido <= cambio if cambio < 0 else movido >= cambio

    fuertes = [dia for dia, m in movidos.items() if llega(m)]
    if not fuertes:
        return None

    plazos = []
    for n in PLAZOS:
        luego = {
            dia: (precios[fin] / precios[dia] - 1) * 100
            for dia in movidos
            if (fin := dia + timedelta(days=n)) in precios
        }
        suyos = [luego[dia] for dia in fuertes if dia in luego]
        otros = [v for dia, v in luego.items() if not llega(movidos[dia])]
        if suyos and otros:
            suben = sum(v > 0 for v in suyos)
            plazos.append(Plazo(n, len(suyos), suben, median(suyos), median(otros)))
    ultima = fuertes[-1]
    return Despues(
        cambio, len(fuertes), (ultima, movidos[ultima]), plazos, min(precios)
    )
