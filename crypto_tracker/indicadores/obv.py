"""/obv: si el volumen acompaña a lo que hace el precio."""

from dataclasses import dataclass
from datetime import date, datetime

DIAS = 20
# Un día más para saber si el primero subió o bajó, y otro de margen por la hora.
HORAS = (DIAS + 2) * 24
# A menos de esto del 50 % el volumen no se inclina a ningún lado.
EMPATE = 5.0


@dataclass(frozen=True)
class Dia:
    dia: date
    cierre: float
    volumen: float  # lo negociado en las 24 h de antes del cierre


@dataclass(frozen=True)
class Obv:
    cambio: float  # el precio en los DIAS días, en %
    compra: float  # % del volumen que fue en días de subida
    sube: int  # días que subió
    baja: int
    obv: list[float]  # el acumulado de cada día, para la gráfica

    @property
    def lado(self) -> str:
        if self.compra >= 50 + EMPATE:
            return "compra"
        if self.compra <= 50 - EMPATE:
            return "venta"
        return "igual"

    @property
    def lectura(self) -> str:
        """acompaña, sin_fuerza (sube y se vende), aguanta (baja y se compra), igual."""
        if self.lado == "igual":
            return "igual"
        if (self.cambio >= 0) == (self.lado == "compra"):
            return "acompaña"
        return "sin_fuerza" if self.cambio >= 0 else "aguanta"


def dias(
    precios: list[tuple[datetime, float]], volumenes: list[tuple[datetime, float]]
) -> list[Dia]:
    """El último precio y el último volumen de cada día, en la hora de aquí."""
    cierres: dict[date, float] = {}
    for cuando, precio in precios:
        cierres[cuando.astimezone().date()] = precio
    vols: dict[date, float] = {}
    for cuando, v in volumenes:
        if v > 0:
            vols[cuando.astimezone().date()] = v
    return [Dia(d, cierres[d], vols[d]) for d in sorted(cierres) if d in vols]


def calcular(lista: list[Dia], n: int = DIAS) -> Obv | None:
    """None si no hay n + 1 días seguidos con precio y volumen."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:][-(n + 1) :]
    if len(lista) < n + 1:
        return None

    obv, arriba, abajo, sube, baja = [0.0], 0.0, 0.0, 0, 0
    for antes, d in zip(lista, lista[1:], strict=False):
        if d.cierre > antes.cierre:
            arriba += d.volumen
            sube += 1
            obv.append(obv[-1] + d.volumen)
        elif d.cierre < antes.cierre:
            abajo += d.volumen
            baja += 1
            obv.append(obv[-1] - d.volumen)
        else:
            obv.append(obv[-1])
    total = arriba + abajo
    if not total:
        return None
    cambio = (lista[-1].cierre / lista[0].cierre - 1) * 100
    return Obv(cambio, arriba / total * 100, sube, baja, obv)
