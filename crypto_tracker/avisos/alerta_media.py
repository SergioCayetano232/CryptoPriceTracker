"""/alerta btc media200: un aviso cuando el precio cruza la media de esos días."""

import json
import re
from dataclasses import dataclass
from datetime import datetime

from ..nucleo.simbolos import a_id
from .recordar import QUITAR

EJEMPLO = "/alerta btc media200"
# Menos de una semana es ruido; más de un año casi nunca hay días guardados.
MINIMA, MAXIMA = 7, 365
# Unos días de más por si falta alguno suelto.
EXTRA = 10

_MEDIA = re.compile(r"^media(\d+)d?$")


class AlertaMediaError(Exception):
    """Lo que escribiste en /alerta ... media no se entiende."""


@dataclass(frozen=True)
class AlertaMedia:
    coin_id: str
    dias: int
    sube: bool  # True si estaba por debajo y espera a que la pase
    puesta: datetime


def es_media(argumento: str) -> bool:
    return any(_MEDIA.match(p) for p in argumento.lower().split())


def interpretar(argumento: str) -> tuple[str, int, bool]:
    """'btc media200' -> ('bitcoin', 200, False). Con 'no' detrás, True: quitarla."""
    partes = argumento.lower().split()
    quitar = len(partes) == 3 and partes[2] in QUITAR
    if quitar:
        partes = partes[:2]
    encaja = _MEDIA.match(partes[1]) if len(partes) == 2 else None
    if encaja is None:
        raise AlertaMediaError(f"Escríbelo así: {EJEMPLO}")
    dias = int(encaja.group(1))
    if not MINIMA <= dias <= MAXIMA:
        raise AlertaMediaError(
            f"La media va de {MINIMA} a {MAXIMA} días. Por ejemplo: {EJEMPLO}"
        )
    return a_id(partes[0]), dias, quitar


def horas(dias: int) -> float:
    """Cuánta historia pedir para calcularla."""
    return (dias + EXTRA) * 24


def poner(
    coin_id: str, dias: int, precio: float, media: float, cuando: datetime
) -> AlertaMedia:
    return AlertaMedia(coin_id, dias, precio < media, cuando)


def cruzada(a: AlertaMedia, precio: float, media: float) -> bool:
    # Estricto: si al ponerla estaba justo en la media, tiene que cruzarla de verdad.
    return precio > media if a.sube else precio < media


def guardar(lista: list[AlertaMedia]) -> str:
    return json.dumps(
        [[a.coin_id, a.dias, a.sube, a.puesta.isoformat()] for a in lista]
    )


def leer(texto: str) -> list[AlertaMedia]:
    """Lo que no se entienda se tira: mejor sin aviso que con uno loco."""
    try:
        filas = json.loads(texto)
    except ValueError:
        return []
    lista = []
    for fila in filas if isinstance(filas, list) else []:
        try:
            coin_id, dias, sube, puesta = fila
            lista.append(
                AlertaMedia(
                    coin_id, int(dias), bool(sube), datetime.fromisoformat(puesta)
                )
            )
        except (ValueError, TypeError):
            continue
    return lista


def sin(lista: list[AlertaMedia], coin_id: str, dias: int) -> list[AlertaMedia]:
    return [a for a in lista if (a.coin_id, a.dias) != (coin_id, dias)]
