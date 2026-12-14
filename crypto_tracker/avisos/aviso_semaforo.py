"""/semaforo btc avisa: un aviso cuando la luz cambia de color."""

import json
from dataclasses import dataclass, replace
from datetime import date

from ..nucleo.simbolos import a_id
from .recordar import QUITAR

EJEMPLO = "/semaforo btc avisa"
AVISA = {"avisa", "avisame", "avísame"}


class AvisoSemaforoError(Exception):
    """Lo que escribiste en /semaforo ... avisa no se entiende."""


@dataclass(frozen=True)
class AvisoSemaforo:
    coin_id: str
    luz: str | None = None  # la última que te conté, None si aún no la sé
    # Solo cambia al cerrar un día: con mirarla una vez basta.
    mirado: date | None = None


def es_aviso(argumento: str) -> bool:
    return not AVISA.isdisjoint(argumento.lower().split())


def interpretar(argumento: str) -> tuple[str | None, bool]:
    """'btc avisa' -> ('bitcoin', True). Con 'no', False: quitarlo. A secas
    'avisa', (None, True): las que tienes puestas."""
    resto = [p for p in argumento.lower().split() if p not in AVISA]
    poner = QUITAR.isdisjoint(resto)
    cuales = [p for p in resto if p not in QUITAR]
    if len(cuales) > 1 or (not cuales and not poner):
        raise AvisoSemaforoError(f"De una en una. Así: {EJEMPLO}")
    return (a_id(cuales[0]) if cuales else None), poner


def revisar(a: AvisoSemaforo, luz: str | None, hoy: date) -> tuple[bool, AvisoSemaforo]:
    """Si ha cambiado de color, y cómo queda apuntado."""
    # Sin días bastantes no hay luz: me quedo con la de antes.
    if luz is None:
        return False, replace(a, mirado=hoy)
    cambia = a.luz is not None and a.luz != luz
    return cambia, replace(a, luz=luz, mirado=hoy)


def poner(lista: list[AvisoSemaforo], nuevo: AvisoSemaforo) -> list[AvisoSemaforo]:
    return [*sin(lista, nuevo.coin_id), nuevo]


def sin(lista: list[AvisoSemaforo], coin_id: str) -> list[AvisoSemaforo]:
    return [a for a in lista if a.coin_id != coin_id]


def guardar(lista: list[AvisoSemaforo]) -> str:
    return json.dumps(
        [[a.coin_id, a.luz, a.mirado and a.mirado.isoformat()] for a in lista]
    )


def leer(texto: str) -> list[AvisoSemaforo]:
    try:
        filas = json.loads(texto)
    except ValueError:
        return []
    lista = []
    for fila in filas if isinstance(filas, list) else []:
        try:
            coin_id, luz, mirado = fila
            dia = date.fromisoformat(mirado) if mirado else None
        except (ValueError, TypeError):
            continue
        lista.append(AvisoSemaforo(str(coin_id), luz, dia))
    return lista
