"""/puesto sol avisa 10: un aviso cuando una cripto entra en el top 10 o sale de él."""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..nucleo.simbolos import a_id
from .puntuales import numero

# El puesto se mueve despacio: cada 6 horas, todas en una consulta, unas 120 al mes.
CADA = timedelta(hours=6)
# CoinGecko da puesto a miles, pero más allá ya no dice nada.
MAXIMO = 1000

AVISA = {"avisa", "avisame", "avísame"}
NO = {"no", "quitar", "off"}
EJEMPLO = "/puesto solana avisa 10"


class AvisoPuestoError(Exception):
    """Lo que escribiste en /puesto no se entiende."""


@dataclass(frozen=True)
class AvisoPuesto:
    coin_id: str
    tope: int  # el top que vigila: 10 es el top 10
    entra: bool  # True si estaba fuera y espera a que entre
    puesta: datetime


def interpretar(argumento: str) -> tuple[str | None, int | bool | None]:
    """'' -> (None, None): las puestas. 'sol' -> ('solana', None): su puesto.
    'sol avisa 10' -> ('solana', 10). 'sol avisa no' -> ('solana', False)."""
    palabras = argumento.lower().split()
    if not palabras:
        return None, None
    coin_id = a_id(palabras[0])
    resto = palabras[1:]
    if not resto:
        return coin_id, None
    if resto[0] not in AVISA | NO:
        raise AvisoPuestoError(f"No te entiendo. Así: {EJEMPLO}")
    resto = [p for p in resto if p not in AVISA]
    if any(p in NO for p in resto):
        return coin_id, False
    tope = numero(resto[0].lstrip("#")) if len(resto) == 1 else None
    if tope is None or tope != int(tope) or not 1 <= tope <= MAXIMO:
        raise AvisoPuestoError(f"Dime el top, de 1 a {MAXIMO}. Así: {EJEMPLO}")
    return coin_id, int(tope)


def poner(
    lista: list[AvisoPuesto], coin_id: str, tope: int, puesto: int, ahora: datetime
) -> list[AvisoPuesto]:
    """Hacia dónde esperar según dónde está, como en /alerta. Una por cripto."""
    nuevo = AvisoPuesto(coin_id, tope, puesto > tope, ahora)
    return [a for a in lista if a.coin_id != coin_id] + [nuevo]


def sin(lista: list[AvisoPuesto], coin_id: str) -> list[AvisoPuesto]:
    return [a for a in lista if a.coin_id != coin_id]


def salta(a: AvisoPuesto, puesto: int | None) -> bool:
    if puesto is None:
        return False
    return puesto <= a.tope if a.entra else puesto > a.tope


def toca_mirar(mirado: datetime | None, ahora: datetime) -> bool:
    return mirado is None or ahora - mirado >= CADA


def a_texto(lista: list[AvisoPuesto], mirado: datetime | None) -> str:
    return json.dumps(
        {
            "mirado": mirado.isoformat() if mirado else None,
            "avisos": [
                [a.coin_id, a.tope, a.entra, a.puesta.isoformat()] for a in lista
            ],
        }
    )


def de_texto(texto: str) -> tuple[list[AvisoPuesto], datetime | None]:
    """Lo roto se queda fuera: mejor sin aviso que con uno loco."""
    try:
        d = json.loads(texto)
        mirado = datetime.fromisoformat(d["mirado"]) if d.get("mirado") else None
        filas = d["avisos"]
    except (ValueError, TypeError, KeyError, AttributeError):
        return [], None
    lista = []
    for fila in filas if isinstance(filas, list) else []:
        try:
            coin_id, tope, entra, puesta = fila
            lista.append(
                AvisoPuesto(
                    str(coin_id), int(tope), bool(entra), datetime.fromisoformat(puesta)
                )
            )
        except (ValueError, TypeError):
            continue
    return lista, mirado
