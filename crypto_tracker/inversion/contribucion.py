"""/contribucion: qué cripto explica lo que ha ganado o perdido tu cartera."""

from dataclasses import dataclass
from datetime import datetime, timedelta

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
