"""/regresion: la recta que mejor sigue el precio en un tramo, con su canal, y
lo lejos que está hoy de ella."""

import math
from dataclasses import dataclass
from datetime import date

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

POR_DEFECTO = 30 * 24
EJEMPLO = "/regresion bitcoin 30d"
MINIMO = 10
# El canal, en desviaciones: dentro cae casi todo (19 de cada 20 días).
ANCHO = 2


@dataclass(frozen=True)
class Regresion:
    ahora: float
    recta: float  # donde la recta pone el precio hoy
    al_dia: float  # lo que sube o baja la recta cada día, en %
    sigma: float  # lo que se separa de la recta un día normal, en log
    r2: float  # de 0 a 1: lo bien que la sigue el precio
    dias: int
    desde: date

    @property
    def z(self) -> float:
        """Cuántas desviaciones se separa hoy de la recta."""
        # Con el precio clavado en la recta, lo que queda son restos de decimales.
        if self.sigma < 1e-9:
            return 0.0
        return math.log(self.ahora / self.recta) / self.sigma

    @property
    def techo(self) -> float:
        return self.recta * math.exp(ANCHO * self.sigma)

    @property
    def suelo(self) -> float:
        return self.recta * math.exp(-ANCHO * self.sigma)

    @property
    def al_mes(self) -> float:
        return ((1 + self.al_dia / 100) ** 30 - 1) * 100

    @property
    def zona(self) -> str:
        if self.z >= ANCHO:
            return "encima"
        if self.z <= -ANCHO:
            return "debajo"
        if abs(self.z) < 1:
            return "recta"
        return "alta" if self.z > 0 else "baja"


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 90d' -> ('bitcoin', 2160). Sin tramo, 30 días; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def calcular(dias: list[tuple[date, float]]) -> Regresion | None:
    """dias sale de por_dias. None con menos de MINIMO días con precio."""
    dias = [(d, p) for d, p in dias if p > 0]
    if len(dias) < MINIMO:
        return None
    # Con huecos la x es la fecha de verdad, no el orden: si no, la recta se tuerce.
    xs = [(d - dias[0][0]).days for d, _ in dias]
    ys = [math.log(p) for _, p in dias]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sxx
    a = my - b * mx
    restos = [y - (a + b * x) for x, y in zip(xs, ys, strict=True)]
    syy = sum((y - my) ** 2 for y in ys)
    sigma = math.sqrt(sum(r * r for r in restos) / (n - 2))
    r2 = 1 - sum(r * r for r in restos) / syy if syy else 1.0
    return Regresion(
        ahora=dias[-1][1],
        recta=math.exp(a + b * xs[-1]),
        al_dia=(math.exp(b) - 1) * 100,
        sigma=sigma,
        r2=r2,
        dias=n,
        desde=dias[0][0],
    )
