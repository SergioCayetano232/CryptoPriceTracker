"""/luego: el aviso te pilla ocupado y quieres que te lo repita en un rato."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from ..nucleo.config import ConfigError, parse_duracion
from ..nucleo.simbolos import a_id
from .avisados import Aviso
from .recordar import QUITAR

EJEMPLO = "/luego btc 1h"
RATO = "1h"
# Más allá de una semana ya no es "luego": para eso está /cada.
MAXIMO = timedelta(days=7)

# Un aviso de hace más ya no es el que estás posponiendo.
RECIENTE = timedelta(hours=24)


class LuegoError(Exception):
    """Lo que escribiste en /luego no se entiende."""


@dataclass(frozen=True)
class Luego:
    coin_id: str
    toca: datetime
    desde: datetime  # cuándo valía ese precio
    precio: float

    def cambio(self, precio: float) -> float:
        return (precio / self.precio - 1) * 100


def interpretar(argumento: str) -> tuple[list[str], timedelta | None]:
    """'btc eth 2h' -> (['bitcoin', 'ethereum'], 2 h). Con 'no', None: olvidarlas."""
    partes = argumento.split()
    if not partes:
        raise LuegoError(f"Escríbelo así: {EJEMPLO}")

    plazo = parse_duracion(RATO)
    if partes[-1].lower() in QUITAR:
        plazo = None
        partes.pop()
    elif partes[-1][0].isdigit() and len(partes) > 1:
        # Con una sola palabra es la cripto, aunque empiece por número (1inch).
        try:
            plazo = parse_duracion(partes.pop())
        except ConfigError as e:
            raise LuegoError(str(e)) from None
    if not partes:
        raise LuegoError(f"¿De cuál? Escríbelo así: {EJEMPLO}")

    ids = list(dict.fromkeys(a_id(p) for p in partes))
    if plazo is None:
        return ids, None
    if timedelta(minutes=plazo) > MAXIMO:
        raise LuegoError("Como mucho una semana. Para algo fijo, mira /cada")
    return ids, timedelta(minutes=plazo)


def reciente(aviso: Aviso | None, ahora: datetime) -> bool:
    """Si vale para comparar, que entonces no hace falta pedir el precio."""
    return aviso is not None and ahora - aviso.cuando <= RECIENTE


def tocan(lista: list[Luego], ahora: datetime) -> list[Luego]:
    return [x for x in lista if ahora >= x.toca]


def a_texto(x: Luego) -> str:
    """Como va en la tabla de ajustes: 'toca|desde|precio'."""
    toca = x.toca.isoformat(timespec="seconds")
    return f"{toca}|{x.desde.isoformat(timespec='seconds')}|{x.precio!r}"


def de_texto(coin_id: str, texto: str) -> Luego | None:
    try:
        toca, desde, precio = texto.split("|")
        return Luego(
            coin_id,
            datetime.fromisoformat(toca),
            datetime.fromisoformat(desde),
            float(precio),
        )
    except ValueError:
        return None
