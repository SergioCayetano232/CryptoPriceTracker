"""/ventas: cuánto aguantas lo que vendes, ganando y perdiendo."""

from dataclasses import dataclass
from datetime import datetime
from statistics import median

from ..hacienda import fifo
from .movimientos import Movimiento

# Con menos de cada no digo si vendes pronto las que ganan: sería casualidad.
MINIMO = 3
# Lo que tienen que durar unas más que otras para que no sea lo mismo.
DIFERENCIA = 1.5


@dataclass(frozen=True)
class Venta:
    coin_id: str
    cuando: datetime
    cobrado: float
    coste: float
    dias: float | None  # None si parte venía del .env, que no lleva fecha

    @property
    def ganancia(self) -> float:
        return self.cobrado - self.coste

    @property
    def porcentaje(self) -> float:
        return self.ganancia / self.coste * 100


@dataclass(frozen=True)
class Grupo:
    ventas: list[Venta]

    @property
    def dias(self) -> float | None:
        """Lo típico, no la media: una guardada tres años lo taparía todo."""
        sabidos = [v.dias for v in self.ventas if v.dias is not None]
        return median(sabidos) if sabidos else None

    @property
    def porcentaje(self) -> float | None:
        return median(v.porcentaje for v in self.ventas) if self.ventas else None


@dataclass(frozen=True)
class Ventas:
    todas: list[Venta]  # la más nueva primero
    sin_datos: int

    @property
    def ganando(self) -> Grupo:
        return Grupo([v for v in self.todas if v.ganancia > 0])

    @property
    def perdiendo(self) -> Grupo:
        return Grupo([v for v in self.todas if v.ganancia < 0])

    @property
    def mejor(self) -> Venta:
        return max(self.todas, key=lambda v: v.porcentaje)

    @property
    def peor(self) -> Venta:
        return min(self.todas, key=lambda v: v.porcentaje)

    @property
    def costumbre(self) -> str | None:
        """«pronto» si sueltas antes las que ganan, «tarde» si las aguantas más,
        «igual» si da lo mismo. None si aún son pocas para decirlo."""
        gana, pierde = self.ganando, self.perdiendo
        for grupo in (gana, pierde):
            if sum(v.dias is not None for v in grupo.ventas) < MINIMO:
                return None
        # Un día de margen: entre vender a las dos horas o a las cuatro no hay nada.
        if pierde.dias + 1 > (gana.dias + 1) * DIFERENCIA:
            return "pronto"
        if gana.dias + 1 > (pierde.dias + 1) * DIFERENCIA:
            return "tarde"
        return "igual"


def calcular(movimientos: list[Movimiento], coin_id: str | None = None) -> Ventas:
    """Con todos los movimientos, que lo que costó cada venta sale de las compras."""
    sabidas, sin_datos = [], 0
    for m, coste, dias in fifo.ventas_con_dias(movimientos):
        if coin_id and m.coin_id != coin_id:
            continue
        # Lo que costó cero (un airdrop) no tiene %.
        if m.coste is None or not coste:
            sin_datos += 1
            continue
        sabidas.append(Venta(m.coin_id, m.cuando, m.coste, coste, dias))
    sabidas.sort(key=lambda v: v.cuando, reverse=True)
    return Ventas(sabidas, sin_datos)
