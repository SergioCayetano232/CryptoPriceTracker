"""/sivendo y /neto: lo que ganarías y lo que le tocaría a Hacienda, antes de vender."""

import math
from dataclasses import dataclass

from ..avisos.puntuales import numero
from ..inversion.movimientos import (
    RESTO,
    Movimiento,
    MovimientoError,
    cobrado,
    interpretar_venta,
)
from ..nucleo.config import Posicion
from ..nucleo.simbolos import a_id
from . import fifo
from .impuestos import Impuestos, cuota

EJEMPLO = (
    "/sivendo bitcoin 0.005, /sivendo bitcoin todo o /sivendo bitcoin 0.005 @80000"
)

EJEMPLO_NETO = "/neto 1000 btc o /neto 1000 btc @80000"


@dataclass(frozen=True)
class Simulacion:
    coin_id: str
    vendido: float
    cobrado: float
    coste: float | None  # None si no sabes lo que te costó
    queda: float
    ya_ganado: float  # lo de este año, antes de esta venta
    sin_datos: int  # ventas de este año que no se pueden contar
    pendiente: float = 0.0  # pérdidas de otros años por restar

    @property
    def ganancia(self) -> float | None:
        return None if self.coste is None else self.cobrado - self.coste

    @property
    def porcentaje(self) -> float | None:
        return self.ganancia / self.coste * 100 if self.coste else None

    @property
    def hacienda(self) -> float | None:
        """Lo que sube la cuenta del año. Negativo si esta venta la baja."""
        if self.ganancia is None:
            return None
        # Sobre lo que ya llevas: vender poco puede caer ya en un tramo más caro.
        llevas = self.ya_ganado - self.pendiente
        return cuota(llevas + self.ganancia) - cuota(llevas)

    @property
    def limpio(self) -> float | None:
        """Lo que te queda después de Hacienda."""
        if self.hacienda is None:
            return None
        # Lo que te ahorras con una pérdida no te lo dan al vender: no cuenta.
        return self.cobrado - max(0.0, self.hacienda)


def interpretar(argumento: str) -> tuple[str, float | None, str | None]:
    """Lo mismo que /venta, pero que el error no te mande a apuntar una."""
    try:
        coin_id, cantidad, precio = interpretar_venta(argumento)
        if precio:
            cobrado(precio, 1)
    except MovimientoError:
        raise MovimientoError(f"Escríbelo así: {EJEMPLO}") from None
    return coin_id, cantidad, precio


def calcular(
    antes: Posicion,
    vendido: float,
    dinero: float,
    queda: Posicion | None,
    este_año: Impuestos,
    historia: list[Movimiento] | tuple = (),
) -> Simulacion:
    """historia son los movimientos de esa cripto. Sin ellos, todo es un lote."""
    return Simulacion(
        antes.coin_id,
        vendido,
        dinero,
        fifo.coste_de_vender(list(historia), antes, vendido),
        queda.cantidad if queda else 0,
        este_año.ganancia,
        este_año.sin_datos,
        este_año.pendiente,
    )


def interpretar_neto(argumento: str) -> tuple[float, str | None, float | None]:
    """'1000 btc @80000' -> (1000, 'bitcoin', 80000). Vale 'btc 1000'."""
    partes = argumento.replace("@ ", "@").replace("€", "").split()
    precio = None
    if partes and partes[-1].startswith("@"):
        precio = numero(partes.pop()[1:])
        if precio is None or precio <= 0:
            raise MovimientoError(f"Escríbelo así: {EJEMPLO_NETO}")
    if len(partes) == 2 and numero(partes[0]) is None:
        partes.reverse()
    quieres = numero(partes[0]) if len(partes) in (1, 2) else None
    if quieres is None or quieres <= 0:
        raise MovimientoError(f"Escríbelo así: {EJEMPLO_NETO}")
    return quieres, a_id(partes[1]) if len(partes) == 2 else None, precio


def para_neto(
    antes: Posicion,
    quieres: float,
    precio: float,
    este_año: Impuestos,
    historia: list[Movimiento] | tuple = (),
) -> Simulacion:
    """La venta que te deja eso limpio. Si no llega, la de venderlo todo."""

    def vender(cantidad: float) -> Simulacion:
        queda = antes.cantidad - cantidad
        return calcular(
            antes,
            cantidad,
            cantidad * precio,
            Posicion(antes.coin_id, queda) if queda > RESTO else None,
            este_año,
            historia,
        )

    # Con FIFO y los tramos no sale de una fórmula, como en /gratis: a mitades.
    poco, mucho = 0.0, antes.cantidad
    for _ in range(60):
        medio = (poco + mucho) / 2
        limpio = vender(medio).limpio
        # Sin saber lo que costó un lote, a partir de ahí ya no puedo contar.
        if limpio is not None and limpio < quieres:
            poco = medio
        else:
            mucho = medio
    # Hacia arriba en el octavo decimal, que hacia abajo faltaría un céntimo.
    return vender(min(antes.cantidad, math.ceil(round(mucho * 1e8, 3)) / 1e8))
