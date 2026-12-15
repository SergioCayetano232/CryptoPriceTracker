"""/impuestos: lo que le tocaría a Hacienda de lo que has ganado vendiendo."""

from dataclasses import dataclass

from ..inversion.movimientos import Movimiento, recibido
from . import fifo

# Base del ahorro del IRPF desde 2025: hasta dónde llega cada tramo y su tipo.
TRAMOS = [
    (6_000, 19),
    (50_000, 21),
    (200_000, 23),
    (300_000, 27),
    (float("inf"), 30),
]


# Lo que pierdes un año se puede restar en los cuatro siguientes.
AÑOS_PARA_RESTAR = 4


class ImpuestosError(Exception):
    """El año no se entiende."""


@dataclass(frozen=True)
class Impuestos:
    año: int
    ganancia: float
    tramos: list[tuple[int, float, float]]  # (tipo, lo que cae en él, lo que pagas)
    sin_datos: int  # ventas que no se pueden contar
    ventas: int
    # (año, lo que queda por restar) de los cuatro de antes, el más viejo primero.
    de_antes: tuple[tuple[int, float], ...] = ()

    @property
    def pendiente(self) -> float:
        return sum(p for _, p in self.de_antes)

    @property
    def neta(self) -> float:
        """La ganancia menos todo lo pendiente: negativa si sobra por restar."""
        return self.ganancia - self.pendiente

    @property
    def restado(self) -> float:
        return min(self.pendiente, max(self.ganancia, 0.0))

    @property
    def total(self) -> float:
        return sum(c for _, _, c in self.tramos)

    @property
    def tipo_medio(self) -> float:
        return self.total / self.ganancia * 100 if self.ganancia > 0 else 0


def interpretar(argumento: str, este_año: int) -> int:
    texto = argumento.strip()
    if not texto:
        return este_año
    if not texto.isdigit() or not 2009 <= int(texto) <= este_año:
        raise ImpuestosError(
            f"Dime un año entre 2009 y {este_año}, como /impuestos 2025"
        )
    return int(texto)


def por_tramos(ganancia: float) -> list[tuple[int, float, float]]:
    tramos, desde = [], 0.0
    for hasta, tipo in TRAMOS:
        if ganancia <= desde:
            break
        base = min(ganancia, hasta) - desde
        tramos.append((tipo, base, base * tipo / 100))
        desde = hasta
    return tramos


def cuota(ganancia: float) -> float:
    return sum(c for _, _, c in por_tramos(ganancia))


def recompensas_de(movimientos: list[Movimiento], año: int) -> float:
    return recibido([m for m in movimientos if m.cuando.year == año])


def calcular(movimientos: list[Movimiento], año: int) -> Impuestos:
    """movimientos son todos, de cualquier año: el coste sale de compras viejas."""
    ventas = fifo.ventas(movimientos)
    del_año = [(v, c) for v, c in ventas if v.cuando.year == año]
    total = _ganancia(del_año)
    sin_datos = sum(v.coste is None or c is None for v, c in del_año)
    de_antes = _por_restar(ventas, año)
    neta = total - sum(p for _, p in de_antes)
    return Impuestos(
        año, total, por_tramos(neta), sin_datos, len(del_año), tuple(de_antes)
    )


def _ganancia(ventas: list[tuple[Movimiento, float | None]]) -> float:
    return sum(
        v.coste - coste
        for v, coste in ventas
        if v.coste is not None and coste is not None
    )


def _por_restar(
    ventas: list[tuple[Movimiento, float | None]], año: int
) -> list[tuple[int, float]]:
    """Las pérdidas que llegan a ese año sin gastar ni caducar."""
    quedan: list[tuple[int, float]] = []
    for otro in sorted({v.cuando.year for v, _ in ventas if v.cuando.year < año}):
        quedan = _vivas(quedan, otro)
        ganancia = _ganancia([(v, c) for v, c in ventas if v.cuando.year == otro])
        if ganancia < 0:
            quedan.append((otro, -ganancia))
        else:
            quedan = gastar(quedan, ganancia)
    return _vivas(quedan, año)


def _vivas(quedan: list[tuple[int, float]], año: int) -> list[tuple[int, float]]:
    return [(a, p) for a, p in quedan if año - a <= AÑOS_PARA_RESTAR]


def gastar(
    quedan: list[tuple[int, float]] | tuple, ganancia: float
) -> list[tuple[int, float]]:
    """Lo que sobra tras restarlas de una ganancia. Primero la que antes caduca."""
    sobran = []
    for año, perdida in quedan:
        usado = min(perdida, max(ganancia, 0.0))
        ganancia -= usado
        # Los decimales dejan restos que no son una pérdida por restar.
        if perdida - usado >= 0.01:
            sobran.append((año, perdida - usado))
    return sobran
