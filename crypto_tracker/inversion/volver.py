"""/volver: lo que valdría tu cartera si cada una volviera a su máximo o a su mínimo."""

from dataclasses import dataclass
from datetime import datetime

from ..avisos.estables import ESTABLES
from .cartera import Valor

POR_DEFECTO = 90 * 24


@dataclass(frozen=True)
class Punto:
    precio: float
    cuando: datetime


@dataclass(frozen=True)
class Vuelta:
    coin_id: str
    cantidad: float
    precio: float
    maximo: Punto
    minimo: Punto

    def cambia(self, a: Punto) -> float:
        """Lo que ganaría (o perdería) lo tuyo si llega ahí."""
        return self.cantidad * (a.precio - self.precio)

    def porcentaje(self, a: Punto) -> float:
        return (a.precio / self.precio - 1) * 100


@dataclass(frozen=True)
class Volver:
    filas: list[Vuelta]
    ahora: float  # la cartera entera, con las que se quedan como están
    quietas: list[str]  # las estables
    sin_precios: list[str]

    @property
    def arriba(self) -> float:
        return self.ahora + sum(f.cambia(f.maximo) for f in self.filas)

    @property
    def abajo(self) -> float:
        return self.ahora + sum(f.cambia(f.minimo) for f in self.filas)


def calcular(
    valores: list[Valor],
    series: dict[str, list[tuple[datetime, float]]],
    ahora: datetime,
) -> Volver | None:
    """None si no hay ninguna que mover."""
    filas, quietas, sin_precios = [], [], []
    for v in valores:
        if not v.precio:
            continue
        if v.coin_id in ESTABLES:
            quietas.append(v.coin_id)
            continue
        puntos = [Punto(p, t) for t, p in series.get(v.coin_id, []) if p > 0]
        if not puntos:
            sin_precios.append(v.coin_id)
            continue
        # El de ahora también cuenta: si está en máximos, su máximo es este.
        puntos.append(Punto(v.precio, ahora))
        filas.append(
            Vuelta(
                v.coin_id,
                v.cantidad,
                v.precio,
                max(puntos, key=lambda p: p.precio),
                min(puntos, key=lambda p: p.precio),
            )
        )
    if not filas:
        return None
    return Volver(filas, sum(v.valor for v in valores), quietas, sin_precios)
