"""/riesgo: cuánto depende tu cartera de una sola cripto y cuánto se mueve."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from statistics import quantiles
from typing import TYPE_CHECKING

from ..nucleo.config import Posicion
from .cartera import Valor

# Solo el tipo: volatilidad importa alerts, y alerts importa este.
if TYPE_CHECKING:
    from ..indicadores.volatilidad import Volatilidad

HORAS = 30 * 24

# La caída con la que se explica el peso: un 20% en cripto pasa cada dos por tres.
CAIDA = 20

# Lo que se mueve al día de media, en %. En cripto un 2% es un día normal.
TRANQUILA, MOVIDA = 1.5, 3.5

# Si se parecen tanto, decir que una se mueve más es hilar demasiado fino.
PARECIDO = 0.1

# Para el día malo hacen falta más días que para lo demás: en 30 solo entra uno.
DIAS_MALO = 90
# Con menos, el peor de cada 20 lo decide un solo día.
MIN_MALO = 40


@dataclass(frozen=True)
class DiaMalo:
    """Lo que pierdes en el peor de cada 20 días (el VaR al 95 %)."""

    cambio: float  # en %, negativo
    de_media: float  # lo que se pierde de media cuando toca uno así
    dias: int


@dataclass(frozen=True)
class Riesgo:
    total: float
    mayor: str
    peso: float  # el % que es la mayor
    equivalentes: float  # a cuántas criptos a partes iguales equivale el reparto
    cuantas: int
    movimiento: Volatilidad | None  # el de la cartera; None sin dos días de precios
    btc: float | None  # lo que se mueve bitcoin al día en el mismo tramo
    malo: DiaMalo | None = None  # None sin días bastantes

    @property
    def si_cae(self) -> float:
        """Lo que caería la cartera si la mayor cae CAIDA."""
        return self.peso * CAIDA / 100

    @property
    def si_es_malo(self) -> float | None:
        """Lo que perderías en dinero un día de esos, en positivo."""
        return None if self.malo is None else -self.total * self.malo.cambio / 100

    @property
    def al_dia(self) -> float | None:
        if self.movimiento is None:
            return None
        return self.total * self.movimiento.media / 100

    @property
    def nivel(self) -> str | None:
        if self.movimiento is None:
            return None
        if self.movimiento.media < TRANQUILA:
            return "bajo"
        return "medio" if self.movimiento.media < MOVIDA else "alto"

    @property
    def contra_btc(self) -> str | None:
        """'más', 'menos' o 'igual' que bitcoin. None si no hay con qué comparar."""
        if self.movimiento is None or not self.btc:
            return None
        # Si solo tienes bitcoin, compararte con bitcoin no dice nada.
        if self.cuantas == 1 and self.mayor == "bitcoin":
            return None
        relacion = self.movimiento.media / self.btc
        if abs(relacion - 1) < PARECIDO:
            return "igual"
        return "más" if relacion > 1 else "menos"


def calcular(
    valores: list[Valor],
    movimiento: Volatilidad | None,
    btc: float | None,
    malo: DiaMalo | None = None,
) -> Riesgo | None:
    """None si la cartera no vale nada."""
    con_valor = [v for v in valores if v.valor > 0]
    total = sum(v.valor for v in con_valor)
    if not total:
        return None

    pesos = [v.valor / total for v in con_valor]
    mayor = max(con_valor, key=lambda v: v.valor)
    # El inverso de la suma de los pesos al cuadrado: con 3 al 33% sale 3; con
    # 80-10-10, 1,5. Dice mejor que "tienes 3" lo repartido que está de verdad.
    equivalentes = 1 / sum(p * p for p in pesos)
    return Riesgo(
        total=total,
        mayor=mayor.coin_id,
        peso=mayor.valor / total * 100,
        equivalentes=equivalentes,
        cuantas=len(con_valor),
        movimiento=movimiento,
        btc=btc,
        malo=malo,
    )


def dia_malo(
    posiciones: list[Posicion], cierres: list[tuple[date, str, float]], hoy: date
) -> DiaMalo | None:
    """Con lo que tienes ahora y los cierres de cada día. None si hay pocos días
    seguidos o si ni en los peores has perdido."""
    por_dia: dict[date, dict[str, float]] = {}
    for dia, coin_id, precio in cierres:
        # El de hoy está a medias.
        if dia < hoy:
            por_dia.setdefault(dia, {})[coin_id] = precio
    # Sin el precio de una, ese día parecería un desplome.
    totales = [
        (dia, sum(p.cantidad * precios[p.coin_id] for p in posiciones))
        for dia, precios in sorted(por_dia.items())
        if all(p.coin_id in precios for p in posiciones)
    ]
    cambios = [
        (ahora / antes - 1) * 100
        for (d1, antes), (d2, ahora) in zip(totales, totales[1:], strict=False)
        if antes > 0 and (d2 - d1).days == 1
    ]
    if len(cambios) < MIN_MALO:
        return None
    corte = quantiles(cambios, n=20, method="inclusive")[0]
    if corte >= 0:
        return None
    # El margen, por los decimales: si empatan los peores, el corte sale justo debajo.
    peores = [c for c in cambios if c <= corte + 1e-9]
    return DiaMalo(corte, sum(peores) / len(peores), len(cambios))
