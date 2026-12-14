"""/patron btc avisa: un aviso cuando el día cierra con un dibujo conocido."""

import json
from datetime import date

from ..nucleo.simbolos import a_id
from .aviso_semaforo import AVISA
from .recordar import QUITAR

EJEMPLO = "/patron btc avisa"


class AvisoPatronError(Exception):
    """Lo que escribiste en /patron ... avisa no se entiende."""


def es_aviso(argumento: str) -> bool:
    return not AVISA.isdisjoint(argumento.lower().split())


def interpretar(argumento: str) -> tuple[str | None, bool]:
    """'btc avisa' -> ('bitcoin', True). Con 'no', False: quitarlo. A secas
    'avisa', (None, True): las que tienes puestas."""
    resto = [p for p in argumento.lower().split() if p not in AVISA]
    poner = QUITAR.isdisjoint(resto)
    cuales = [p for p in resto if p not in QUITAR and p not in ("1d", "24h")]
    # Seis velas al día darían un aviso cada dos por tres.
    if "4h" in cuales:
        raise AvisoPatronError(f"Solo aviso con las velas de un día. Así: {EJEMPLO}")
    if len(cuales) > 1 or (not cuales and not poner):
        raise AvisoPatronError(f"De una en una. Así: {EJEMPLO}")
    return (a_id(cuales[0]) if cuales else None), poner


def guardar(miradas: dict[str, date]) -> str:
    """El último día que miré cada una."""
    return json.dumps({c: d.isoformat() for c, d in miradas.items()})


def leer(texto: str) -> dict[str, date]:
    try:
        return {str(c): date.fromisoformat(d) for c, d in json.loads(texto).items()}
    except (ValueError, TypeError, AttributeError):
        return {}
