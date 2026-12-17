"""/altseason avisa: un aviso cuando empieza la temporada de altcoins o de bitcoin."""

import json
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from ..indicadores.altseason import ALTCOINS, BITCOIN

# Mira 30 días de cambio: de un día para otro se mueve poco. Una vez al día son
# unas 30 consultas al mes.
CADA = timedelta(days=1)
# Para dar por acabada una temporada tiene que alejarse esto, como en /miedo avisa.
MARGEN = 5

AVISA = {"avisa", "avisame", "avísame"}
NO = {"no", "quitar", "off"}
EJEMPLO = "/altseason avisa"


class AvisoAltseasonError(Exception):
    """Lo que escribiste en /altseason avisa no se entiende."""


@dataclass(frozen=True)
class Estado:
    zona: str | None = None  # "altcoins" o "bitcoin" si ya avisé y sigue ahí
    mirado: datetime | None = None


def interpretar(argumento: str) -> bool | None:
    """'' -> None (solo el índice). 'avisa' -> True. 'avisa no' -> False."""
    palabras = argumento.lower().split()
    if not palabras:
        return None
    resto = palabras[1:]
    # Los umbrales son los del índice, 75 y 25: aquí no se eligen.
    if palabras[0] not in AVISA | NO or resto not in ([], ["no"], ["quitar"], ["off"]):
        raise AvisoAltseasonError(f"No te entiendo. Así: {EJEMPLO}, o {EJEMPLO} no")
    return palabras[0] in AVISA and not resto


def zona(indice: int) -> str | None:
    if indice >= ALTCOINS:
        return "altcoins"
    return "bitcoin" if indice <= BITCOIN else None


def revisar(e: Estado, indice: int) -> tuple[str | None, Estado]:
    """(la temporada de la que avisar o None, cómo queda el estado)."""
    ahora = zona(indice)
    if ahora and ahora != e.zona:
        return ahora, replace(e, zona=ahora)
    salido = (e.zona == "altcoins" and indice < ALTCOINS - MARGEN) or (
        e.zona == "bitcoin" and indice > BITCOIN + MARGEN
    )
    return None, replace(e, zona=None) if salido else e


def toca_mirar(e: Estado, ahora: datetime) -> bool:
    return e.mirado is None or ahora - e.mirado >= CADA


def guardar(e: Estado) -> str:
    return json.dumps(
        {"zona": e.zona, "mirado": e.mirado.isoformat() if e.mirado else None}
    )


def leer(texto: str) -> Estado | None:
    """None si lo guardado está roto: mejor sin aviso que con uno loco."""
    try:
        d = json.loads(texto)
        mirado = datetime.fromisoformat(d["mirado"]) if d.get("mirado") else None
        zona_ = d.get("zona")
        if zona_ not in (None, "altcoins", "bitcoin"):
            return None
        return Estado(zona_, mirado)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
