"""/gratis: cuánto vender para recuperar lo que metiste y quedarte el resto."""

import math
from dataclasses import dataclass, replace

from ..hacienda import fifo
from ..hacienda.impuestos import cuota
from ..nucleo.config import Posicion
from .movimientos import RESTO, Movimiento, en_orden

EJEMPLO = "/gratis btc"


@dataclass(frozen=True)
class Gratis:
    coin_id: str
    cantidad: float
    precio: float
    metido: float  # lo que aún no has recuperado vendiendo
    hacienda: float | None = None  # lo de vender justo eso; None si no lo sé
    con_hacienda: float | None = None  # vendiendo también para pagarla

    @property
    def ya(self) -> bool:
        """Con lo que has vendido ya sacaste lo que metiste."""
        return self.metido <= 0

    @property
    def llega(self) -> bool:
        return self.metido <= self.cantidad * self.precio

    @property
    def objetivo(self) -> float:
        """A qué precio daría justo, vendiéndola toda."""
        return self.metido / self.cantidad

    @property
    def falta(self) -> float:
        return (self.objetivo / self.precio - 1) * 100

    @property
    def vender(self) -> float:
        return _redondear(max(0.0, self.metido) / self.precio, self.cantidad)

    @property
    def parte(self) -> float:
        """Qué trozo de lo que tienes habría que vender, en %."""
        return max(0.0, self.metido) / (self.cantidad * self.precio) * 100


def metido(posicion: Posicion, historia: list[Movimiento] | tuple) -> float | None:
    """Lo que has puesto menos lo que ya has sacado. None si no se puede saber.

    No vale lo invertido de la posición: al vender baja en proporción, como si lo
    que ganaste con esa venta no te hubiera devuelto nada.
    """
    historia = en_orden(historia)
    if not historia:
        return posicion.invertido
    neto = 0.0
    for i, m in enumerate(historia):
        if m.antes is None:
            # No te quedaba nada: lo de antes fue otra historia.
            neto = 0.0
        elif i == 0:
            if m.antes.invertido is None:
                return None
            neto = m.antes.invertido
        if m.tipo in ("recompensa", "traspaso"):
            continue
        if m.coste is None:
            return None
        neto += m.coste if m.tipo == "compra" else -m.coste
    return neto


def calcular(
    posicion: Posicion, precio: float, historia: list[Movimiento] | tuple = ()
) -> Gratis | None:
    """None si no se sabe lo que metiste."""
    puesto = metido(posicion, historia)
    if puesto is None or not precio or posicion.cantidad <= RESTO:
        return None
    return Gratis(posicion.coin_id, posicion.cantidad, precio, puesto)


def con_impuestos(
    g: Gratis, posicion: Posicion, historia: list[Movimiento], ya_ganado: float
) -> Gratis:
    """Le añade lo de Hacienda, con FIFO y sobre lo que ya llevas este año."""
    if g.ya or not g.llega:
        return g

    def cuota_de(cantidad: float) -> float | None:
        coste = fifo.coste_de_vender(historia, posicion, cantidad)
        if coste is None:
            return None
        return cuota(ya_ganado + cantidad * g.precio - coste) - cuota(ya_ganado)

    hacienda = cuota_de(g.vender)
    if hacienda is None:
        return g
    g = replace(g, hacienda=hacienda)
    if hacienda <= 0:
        return g

    def limpio(cantidad: float) -> float:
        return cantidad * g.precio - cuota_de(cantidad)

    if limpio(g.cantidad) < g.metido:
        return g
    # Vender más sube también los impuestos, y con los tramos no sale de una
    # fórmula: voy partiendo por la mitad hasta dar con la cantidad.
    poco, mucho = g.vender, g.cantidad
    for _ in range(60):
        medio = (poco + mucho) / 2
        if limpio(medio) < g.metido:
            poco = medio
        else:
            mucho = medio
    return replace(g, con_hacienda=_redondear(mucho, g.cantidad))


def ordenar(lista: list[Gratis]) -> list[Gratis]:
    """La que antes te sale gratis, primero."""
    return sorted(lista, key=lambda g: g.parte)


def _redondear(cantidad: float, tope: float) -> float:
    """Hacia arriba en el octavo decimal: hacia abajo faltaría un céntimo."""
    return min(tope, math.ceil(round(cantidad * 1e8, 3)) / 1e8)
