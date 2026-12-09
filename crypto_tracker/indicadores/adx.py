"""/adx: si hay una tendencia de verdad o el precio va de lado."""

from dataclasses import dataclass

from .atr import _rango
from .estocastico import Vela

# El de Wilder, como en todas las webs.
PERIODO = 14
# El ADX suaviza dos veces: con menos de dos periodos sale cualquier cosa.
MINIMO = 2 * PERIODO + 1
HORAS = 90 * 24
# Los cortes de siempre: por debajo de 20 no hay tendencia, de 40 para arriba es
# de las fuertes.
LADO, DEBIL, FUERTE = 20, 25, 40
# Para decir si gana o pierde fuerza, contra cinco días antes.
ATRAS = 5


@dataclass(frozen=True)
class Adx:
    adx: float
    mas: float  # +DI: la fuerza de las subidas
    menos: float  # -DI: la de las bajadas
    antes: float | None  # el ADX de hace ATRAS días
    dias: int

    @property
    def fuerza(self) -> str:
        if self.adx < LADO:
            return "lado"
        if self.adx < DEBIL:
            return "debil"
        return "fuerte" if self.adx >= FUERTE else "tendencia"

    @property
    def sube(self) -> bool:
        return self.mas >= self.menos

    @property
    def cambio(self) -> float | None:
        return None if self.antes is None else self.adx - self.antes


def _suavizar(valores: list[float]) -> list[float]:
    """La suma de Wilder: la primera de PERIODO, y luego quita una parte y suma."""
    s = sum(valores[:PERIODO])
    salen = [s]
    for v in valores[PERIODO:]:
        s = s - s / PERIODO + v
        salen.append(s)
    return salen


def calcular(lista: list[Vela]) -> Adx | None:
    """None si no hay MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None

    rangos, mas, menos = [], [], []
    for a, v in zip(lista, lista[1:], strict=False):
        sube, baja = v.alto - a.alto, a.bajo - v.bajo
        mas.append(sube if sube > baja and sube > 0 else 0.0)
        menos.append(baja if baja > sube and baja > 0 else 0.0)
        rangos.append(_rango(v, a.cierre))

    dis, dxs = [], []
    for r, m, n in zip(
        _suavizar(rangos), _suavizar(mas), _suavizar(menos), strict=True
    ):
        di_mas, di_menos = (100 * m / r, 100 * n / r) if r else (0.0, 0.0)
        dis.append((di_mas, di_menos))
        suma = di_mas + di_menos
        dxs.append(100 * abs(di_mas - di_menos) / suma if suma else 0.0)

    adx = sum(dxs[:PERIODO]) / PERIODO
    serie = [adx]
    for dx in dxs[PERIODO:]:
        adx = (adx * (PERIODO - 1) + dx) / PERIODO
        serie.append(adx)
    antes = serie[-1 - ATRAS] if len(serie) > ATRAS else None
    return Adx(serie[-1], *dis[-1], antes, len(lista))
