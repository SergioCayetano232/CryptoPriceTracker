"""/lotes: lo que te queda de cada compra, en el orden en que lo venderías."""

from dataclasses import dataclass
from datetime import datetime

from .fifo import Lote

# Con una compra semanal salen cientos; los que van detrás se resumen.
MAX_LOTES = 10


@dataclass(frozen=True)
class Vivo:
    cantidad: float
    coste: float | None
    cuando: datetime | None
    valor: float | None  # a precio de hoy

    @property
    def precio_compra(self) -> float | None:
        return None if self.coste is None else self.coste / self.cantidad

    @property
    def ganancia(self) -> float | None:
        if self.coste is None or self.valor is None:
            return None
        return self.valor - self.coste

    @property
    def porcentaje(self) -> float | None:
        # Una recompensa a coste cero no tiene % que valga.
        if self.ganancia is None or not self.coste:
            return None
        return self.ganancia / self.coste * 100


@dataclass(frozen=True)
class Lotes:
    coin_id: str
    vivos: list[Vivo]  # el que sale primero, delante
    precio: float | None

    @property
    def verdes(self) -> int:
        return sum(1 for v in self.vivos if (v.ganancia or 0) > 0)

    @property
    def rojos(self) -> int:
        return sum(1 for v in self.vivos if (v.ganancia or 0) < 0)

    @property
    def cantidad(self) -> float:
        return sum(v.cantidad for v in self.vivos)


def calcular(coin_id: str, lotes: list[Lote], precio: float | None) -> Lotes:
    vivos = [
        Vivo(
            lote.cantidad,
            lote.coste,
            lote.cuando,
            None if precio is None else lote.cantidad * precio,
        )
        for lote in lotes
    ]
    return Lotes(coin_id, vivos, precio)
