"""/constancia: en qué meses has comprado y tu mejor racha."""

from dataclasses import dataclass
from datetime import date

from .movimientos import Movimiento

# Más años no caben en un mensaje que se lea de un vistazo.
AÑOS = 10


@dataclass(frozen=True)
class Racha:
    desde: date  # el día 1 del mes
    hasta: date
    meses: int


@dataclass(frozen=True)
class Constancia:
    meses: list[tuple[date, int]]  # del primero a este, con cuántas compras
    mejor: Racha
    ahora: int  # los seguidos que llevas; este mes, si aún no toca, no la corta

    @property
    def este(self) -> bool:
        return self.meses[-1][1] > 0

    @property
    def con(self) -> int:
        return sum(1 for _, n in self.meses if n)

    @property
    def contados(self) -> int:
        """El mes de ahora solo cuenta si ya has comprado: aún no ha acabado."""
        return len(self.meses) if self.este else len(self.meses) - 1


def _siguiente(mes: date) -> date:
    return date(mes.year + mes.month // 12, mes.month % 12 + 1, 1)


def calcular(movimientos: list[Movimiento], hoy: date) -> Constancia | None:
    """None si no has comprado nunca."""
    veces: dict[date, int] = {}
    for m in movimientos:
        if m.tipo == "compra":
            mes = m.cuando.astimezone().date().replace(day=1)
            veces[mes] = veces.get(mes, 0) + 1
    if not veces:
        return None
    meses, mes = [], min(veces)
    while mes <= hoy.replace(day=1):
        meses.append((mes, veces.get(mes, 0)))
        mes = _siguiente(mes)
    # Una apuntada con fecha de otro mes que aún no ha llegado.
    if not meses:
        return None

    mejor, seguidos = None, 0
    for i, (mes, n) in enumerate(meses):
        seguidos = seguidos + 1 if n else 0
        # Con empate, la más reciente.
        if seguidos and (mejor is None or seguidos >= mejor.meses):
            mejor = Racha(meses[i - seguidos + 1][0], mes, seguidos)
    ahora = 0
    for _, n in reversed(meses if meses[-1][1] else meses[:-1]):
        if not n:
            break
        ahora += 1
    return Constancia(meses, mejor, ahora)
