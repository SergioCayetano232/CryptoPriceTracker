"""/vsbtc: tu cartera contra haber metido lo mismo en bitcoin, en las mismas fechas."""

from bisect import bisect_left
from dataclasses import dataclass
from datetime import datetime, timedelta

from .movimientos import RESTO, Movimiento, en_orden

BITCOIN = "bitcoin"

# El bot guarda cada pocos minutos; si lo más cercano está más lejos que esto,
# estaba parado y prefiero no contar esa compra a un precio inventado.
MARGEN = timedelta(hours=12)


@dataclass(frozen=True)
class Contra:
    real: float  # lo que vale hoy lo que compraste y aún tienes
    btc: float  # lo que valdría si todo hubiera ido a bitcoin
    sats: float  # los bitcoin que tendrías
    contados: int
    fuera: int  # los que no he podido contar: sin precio o sin bitcoin de ese día
    desde: datetime

    @property
    def diferencia(self) -> float:
        return self.real - self.btc

    @property
    def ventaja(self) -> float | None:
        if self.btc <= 0:
            return None
        return (self.real / self.btc - 1) * 100


# Los que mueven dinero tuyo; las recompensas y los traspasos, no.
CON_DINERO = ("compra", "venta")


def precio_en(serie: list[tuple[datetime, float]], cuando: datetime) -> float | None:
    """El precio guardado más cercano a cuando, si está a menos de MARGEN."""
    if not serie:
        return None
    i = bisect_left(serie, cuando, key=lambda p: p[0])
    cerca = [serie[j] for j in (i - 1, i) if 0 <= j < len(serie)]
    fecha, precio = min(cerca, key=lambda p: abs(p[0] - cuando))
    return precio if abs(fecha - cuando) <= MARGEN else None


def a_contar(
    lista: list[Movimiento], serie_btc: list[tuple[datetime, float]]
) -> list[tuple[Movimiento, float]]:
    """Los que se pueden comparar, con el bitcoin de ese momento, por orden."""
    contables = []
    for m in en_orden(lista):
        precio = precio_en(serie_btc, m.cuando)
        if (m.coste is not None or m.tipo == "traspaso") and precio:
            contables.append((m, precio))
    # Solo con recompensas no has metido nada que comparar.
    return contables if any(m.tipo in CON_DINERO for m, _ in contables) else []


def contados(contables: list[tuple[Movimiento, float]]) -> list[Movimiento]:
    """Los que se enseñan: un traspaso cambia lo que tienes, pero no es una compra."""
    return [m for m, _ in contables if m.tipo != "traspaso"]


def cantidades(contables: list[tuple[Movimiento, float]]) -> dict[str, float]:
    """Lo que te queda de cada una, contando solo esos movimientos."""
    tienes: dict[str, float] = {}
    for m, _ in contables:
        if m.tipo == "traspaso":
            tienes[m.coin_id] = max(tienes.get(m.coin_id, 0.0) - m.cantidad, 0.0)
            continue
        signo = -1 if m.tipo == "venta" else 1
        tienes[m.coin_id] = tienes.get(m.coin_id, 0.0) + signo * m.cantidad
    # Una venta de algo que venía del .env dejaría la cuenta en negativo.
    return {c: q for c, q in tienes.items() if q > RESTO}


def calcular(
    lista: list[Movimiento],
    serie_btc: list[tuple[datetime, float]],
    precios: dict[str, float],
) -> Contra | None:
    """None si no hay nada que comparar o falta el precio de hoy de alguna."""
    contables = a_contar(lista, serie_btc)
    if not contables or BITCOIN not in precios:
        return None

    sats = 0.0
    for m, precio in contables:
        # Con bitcoin no la habrías cobrado: suma en lo real y aquí no.
        if m.tipo not in CON_DINERO:
            continue
        # Al vender sacas el mismo dinero de los dos lados: la comparación es justa.
        signo = 1 if m.tipo == "compra" else -1
        sats += signo * m.coste / precio
    sats = max(sats, 0.0)

    tienes = cantidades(contables)
    if any(c not in precios for c in tienes):
        return None
    real = sum(q * precios[c] for c, q in tienes.items())

    return Contra(
        real=real,
        btc=sats * precios[BITCOIN],
        sats=sats,
        contados=len(contados(contables)),
        fuera=sum(m.tipo != "traspaso" for m in lista) - len(contados(contables)),
        desde=contados(contables)[0].cuando,
    )
