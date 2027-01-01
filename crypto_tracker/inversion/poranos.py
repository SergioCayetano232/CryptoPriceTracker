"""/poranos: lo que metiste, sacaste y ganaste vendiendo cada año."""

from dataclasses import dataclass

from .ganancias import de_venta
from .movimientos import Movimiento


@dataclass(frozen=True)
class Año:
    año: int
    metido: float
    sacado: float
    ganado: float | None  # con lo que vendiste; None si no vendiste o no se sabe
    recibido: float  # lo que valían las recompensas al llegar
    compras: int
    ventas: int


@dataclass(frozen=True)
class PorAños:
    años: list[Año]  # del más nuevo al más viejo
    sin_importe: int  # compras y ventas que no dicen cuánto fue
    sin_coste: int  # ventas con importe, pero de algo que no se sabe lo que costó

    @property
    def metido(self) -> float:
        return sum(a.metido for a in self.años)

    @property
    def sacado(self) -> float:
        return sum(a.sacado for a in self.años)

    @property
    def ganado(self) -> float | None:
        lista = [a.ganado for a in self.años if a.ganado is not None]
        return sum(lista) if lista else None


def calcular(lista: list[Movimiento]) -> PorAños | None:
    """None si no hay nada con importe."""
    por_año: dict[int, list[Movimiento]] = {}
    sin_importe = sin_coste = 0
    for m in lista:
        # Lo que se queda la red no es dinero que metas ni que saques.
        if m.tipo == "traspaso":
            continue
        if m.coste is None:
            sin_importe += m.tipo != "recompensa"
            continue
        por_año.setdefault(m.cuando.astimezone().year, []).append(m)

    años = []
    for año in sorted(por_año, reverse=True):
        suyos = por_año[año]
        compras = [m for m in suyos if m.tipo == "compra"]
        ventas = [m for m in suyos if m.tipo == "venta"]
        # Al precio medio, como /ganancias, para que cuadren.
        ganancias = [de_venta(v.antes, v.cantidad, v.coste) for v in ventas]
        sabidas = [g for g in ganancias if g is not None]
        sin_coste += len(ganancias) - len(sabidas)
        años.append(
            Año(
                año=año,
                metido=sum(m.coste for m in compras),
                sacado=sum(m.coste for m in ventas),
                ganado=sum(sabidas) if sabidas else None,
                recibido=sum(m.coste for m in suyos if m.tipo == "recompensa"),
                compras=len(compras),
                ventas=len(ventas),
            )
        )
    return PorAños(años, sin_importe, sin_coste) if años else None
