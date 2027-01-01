"""/revisar: lo que has apuntado y tiene pinta de estar mal."""

from dataclasses import dataclass
from datetime import date

from .movimientos import Movimiento, descuadre, en_orden, repetida

# Las recompensas y los traspasos pueden ir sin importe y están bien así.
CON_IMPORTE = ("compra", "venta")

# Lo que da CoinGecko gratis hacia atrás.
MAXIMO_DIAS = 365

REPETIDA = "repetida"
PRECIO = "precio"
SIN_IMPORTE = "sin importe"


@dataclass(frozen=True)
class Duda:
    movimiento: Movimiento
    motivo: str
    otra: Movimiento | None = None  # a la que se parece, si está repetida
    precio: float | None = None  # el de aquel día, si lo tengo

    @property
    def veces(self) -> float | None:
        """Cuántas veces el precio de ese día: 10 es un cero de más."""
        if not self.precio or not self.movimiento.coste:
            return None
        m = self.movimiento
        return m.coste / m.cantidad / self.precio


@dataclass(frozen=True)
class Revision:
    dudas: list[Duda]
    mirados: int
    sin_comparar: int  # con importe, pero sin el precio de aquel día


def _dia(m: Movimiento) -> date:
    return m.cuando.astimezone().date()


def _igual(lista: list[Movimiento], m: Movimiento) -> Movimiento | None:
    if (otra := repetida(lista, m.id)) is not None:
        return otra
    # Con el mismo importe no hace falta que sea a la vez, basta el mismo día.
    for otra in lista:
        if (
            otra.id < m.id
            and m.coste
            and (otra.coin_id, otra.tipo, otra.coste) == (m.coin_id, m.tipo, m.coste)
            and abs(otra.cantidad - m.cantidad) < 1e-12
            and _dia(otra) == _dia(m)
        ):
            return otra
    return None


def _se_compara(m: Movimiento) -> bool:
    return m.tipo in CON_IMPORTE and bool(m.coste) and m.cantidad > 0


def a_pedir(
    lista: list[Movimiento], precios: dict[tuple[str, date], float], hoy: date
) -> dict[str, int]:
    """{cripto: días hacia atrás} de las que no tengo el precio y CoinGecko sí."""
    faltan: dict[str, int] = {}
    for m in lista:
        hace = (hoy - _dia(m)).days
        if (
            _se_compara(m)
            and (m.coin_id, _dia(m)) not in precios
            and hace < MAXIMO_DIAS
        ):
            faltan[m.coin_id] = max(faltan.get(m.coin_id, 0), hace + 1)
    return faltan


def calcular(
    lista: list[Movimiento], precios: dict[tuple[str, date], float]
) -> Revision:
    """precios es el de cada cripto cada día. Las dudas, las nuevas primero."""
    dudas, sin_comparar = [], 0
    for m in reversed(en_orden(lista)):
        if otra := _igual(lista, m):
            dudas.append(Duda(m, REPETIDA, otra=otra))
        if m.tipo in CON_IMPORTE and not m.coste:
            dudas.append(Duda(m, SIN_IMPORTE, precio=precios.get((m.coin_id, _dia(m)))))
        if not _se_compara(m):
            continue
        precio = precios.get((m.coin_id, _dia(m)))
        if not precio:
            sin_comparar += 1
        elif descuadre(m.cantidad, m.coste, precio) is not None:
            dudas.append(Duda(m, PRECIO, precio=precio))
    return Revision(dudas, len(lista), sin_comparar)
