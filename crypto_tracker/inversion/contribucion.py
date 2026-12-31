"""/contribucion y /sin: qué cripto mueve tu cartera, y cómo te iría sin ella."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id
from .cartera import Valor, total

EJEMPLO_SIN = "/sin sol 30d"

POR_DEFECTO = 30 * 24
# Con menos, son dos consultas seguidas y todo sale a cero.
MINIMO = timedelta(hours=1)


@dataclass(frozen=True)
class Parte:
    coin_id: str
    antes: float
    ahora: float

    @property
    def cambio(self) -> float:
        return self.ahora - self.antes


@dataclass(frozen=True)
class Contribucion:
    desde: datetime
    partes: list[Parte]  # primero las que empujan hacia donde ha ido la cartera

    @property
    def antes(self) -> float:
        return sum(p.antes for p in self.partes)

    @property
    def cambio(self) -> float:
        return sum(p.cambio for p in self.partes)

    @property
    def porcentaje(self) -> float:
        return self.cambio / self.antes * 100

    def puntos(self, p: Parte) -> float:
        """Lo que pone esa en el % de la cartera: los puntos suman el total."""
        return p.cambio / self.antes * 100

    @property
    def manda(self) -> tuple[Parte, float] | None:
        """La que más empuja hacia donde ha ido la cartera, y qué parte pone.

        None si se ha quedado igual o si ninguna va hacia ese lado.
        """
        if not self.cambio:
            return None
        lado = [p for p in self.partes if p.cambio * self.cambio > 0]
        if not lado:
            return None
        mayor = max(lado, key=lambda p: abs(p.cambio))
        # Con unas que suben y otras que bajan, puede pasar del 100%: lo dejo así,
        # que es verdad que ella sola ha hecho más que la cartera entera.
        return mayor, mayor.cambio / self.cambio * 100


def calcular(
    serie: list[tuple[datetime, dict[str, float]]],
) -> Contribucion | None:
    """serie es la de cartera.serie_por_cripto. None si no llega a MINIMO."""
    if len(serie) < 2:
        return None
    desde, primero = serie[0]
    hasta, ultimo = serie[-1]
    if hasta - desde < MINIMO or not sum(primero.values()):
        return None
    partes = [Parte(c, primero[c], ultimo[c]) for c in ultimo]
    baja = sum(p.cambio for p in partes) < 0
    partes.sort(key=lambda p: p.cambio, reverse=not baja)
    return Contribucion(desde, partes)


@dataclass(frozen=True)
class Sin:
    """La cartera con todas y quitando una, en %."""

    coin_id: str
    desde: datetime
    con: float
    sin: float
    mueve_con: float | None = None  # lo que se mueve al día de media
    mueve_sin: float | None = None
    # (con, sin) sobre lo que metiste. None si de alguna no se sabe lo que costó.
    compra: tuple[float, float] | None = None

    @property
    def aporta(self) -> float:
        """Los puntos que suma tenerla; en negativo, los que resta."""
        return self.con - self.sin


def interpretar_sin(argumento: str) -> tuple[str | None, float]:
    """'sol 30d' -> ('solana', 720). Sin cripto, todas; sin tramo, 30 días."""
    partes = argumento.split()
    horas = leer(partes.pop()) if partes and es_tramo(partes[-1]) else POR_DEFECTO
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO_SIN}")
    return a_id(partes[0]) if partes else None, horas


def sin_ella(
    serie: list[tuple[datetime, dict[str, float]]],
    coin_id: str,
    valores: list[Valor],
    mueve: Callable[[list[tuple[datetime, float]]], float | None],
) -> Sin | None:
    """mueve da lo que se mueve al día una serie. None si no queda con qué comparar."""
    con = [(t, sum(v.values())) for t, v in serie]
    sin = [(t, sum(x for c, x in v.items() if c != coin_id)) for t, v in serie]
    if len(serie) < 2 or serie[-1][0] - serie[0][0] < MINIMO or not sin[0][1]:
        return None
    todas = total(valores).porcentaje
    resto = total([v for v in valores if v.coin_id != coin_id]).porcentaje
    return Sin(
        coin_id,
        serie[0][0],
        (con[-1][1] / con[0][1] - 1) * 100,
        (sin[-1][1] / sin[0][1] - 1) * 100,
        mueve(con),
        mueve(sin),
        None if todas is None or resto is None else (todas, resto),
    )
