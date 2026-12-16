"""/supertrend btc avisa: un aviso cuando la tendencia se da la vuelta."""

import json
from dataclasses import dataclass, replace
from datetime import date

from ..indicadores.supertrend import Supertrend
from ..nucleo.simbolos import a_id
from .aviso_semaforo import AVISA
from .recordar import QUITAR

EJEMPLO = "/supertrend btc avisa"


class AvisoSupertrendError(Exception):
    """Lo que escribiste en /supertrend ... avisa no se entiende."""


@dataclass(frozen=True)
class AvisoSupertrend:
    coin_id: str
    sube: bool  # hacia dónde iba la última vez que lo miré
    # Solo cuentan los días cerrados: con mirarlo una vez al día basta.
    mirado: date


def es_aviso(argumento: str) -> bool:
    return not AVISA.isdisjoint(argumento.lower().split())


def interpretar(argumento: str) -> tuple[str | None, bool]:
    """'btc avisa' -> ('bitcoin', True). Con 'no', False: quitarlo. A secas
    'avisa', (None, True): las que tienes puestas."""
    resto = [p for p in argumento.lower().split() if p not in AVISA]
    poner = QUITAR.isdisjoint(resto)
    cuales = [p for p in resto if p not in QUITAR]
    if len(cuales) > 1 or (not cuales and not poner):
        raise AvisoSupertrendError(f"De una en una. Así: {EJEMPLO}")
    return (a_id(cuales[0]) if cuales else None), poner


def revisar(
    a: AvisoSupertrend, s: Supertrend | None, hoy: date
) -> tuple[bool, AvisoSupertrend]:
    """Si se ha dado la vuelta, y cómo queda apuntado."""
    # Si faltan días no sé hacia dónde va: me quedo con lo de antes.
    if s is None:
        return False, replace(a, mirado=hoy)
    return s.sube != a.sube, replace(a, sube=s.sube, mirado=hoy)


def poner(lista: list[AvisoSupertrend], nuevo: AvisoSupertrend) -> list:
    return [*sin(lista, nuevo.coin_id), nuevo]


def sin(lista: list[AvisoSupertrend], coin_id: str) -> list[AvisoSupertrend]:
    return [a for a in lista if a.coin_id != coin_id]


def guardar(lista: list[AvisoSupertrend]) -> str:
    return json.dumps([[a.coin_id, a.sube, a.mirado.isoformat()] for a in lista])


def leer(texto: str) -> list[AvisoSupertrend]:
    """Lo que no se entienda se tira: mejor sin aviso que con uno loco."""
    try:
        filas = json.loads(texto)
    except ValueError:
        return []
    lista = []
    for fila in filas if isinstance(filas, list) else []:
        try:
            coin_id, sube, mirado = fila
            dia = date.fromisoformat(mirado)
        except (ValueError, TypeError):
            continue
        lista.append(AvisoSupertrend(str(coin_id), bool(sube), dia))
    return lista
