"""/alma: la media de Arnaud Legoux, que pesa los días con una campana corrida
hacia los últimos: suave y con poco retraso."""

from dataclasses import dataclass
from datetime import date
from math import exp

PERIODO = 9
# Los de siempre: la campana centrada al 85 % del tramo y de ancho un sexto.
DESPLAZADO = 0.85
SIGMA = 6
# Uno más para saber cómo estaba ayer.
MINIMO = PERIODO + 1
HORAS = 90 * 24
PLANO = 1e-9

_CENTRO = DESPLAZADO * (PERIODO - 1)
_ANCHO = PERIODO / SIGMA
PESOS = [exp(-((i - _CENTRO) ** 2) / (2 * _ANCHO**2)) for i in range(PERIODO)]


@dataclass(frozen=True)
class Alma:
    valor: float
    ayer: float
    ahora: float  # el precio
    ayer_precio: float
    normal: float  # la media simple de los mismos días, para comparar

    @property
    def lado(self) -> str:
        return "sube" if self.valor > self.ayer else "baja"

    @property
    def separado(self) -> float:
        """Lo que el precio se separa de ella, en %."""
        return (self.ahora / self.valor - 1) * 100

    @property
    def separado_normal(self) -> float:
        return (self.ahora / self.normal - 1) * 100

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy el precio la ha pasado hacia arriba, 'baja' al revés."""
        antes = self.ayer_precio / self.ayer - 1
        hoy = self.ahora / self.valor - 1
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None


def _alma(tramo: list[float]) -> float:
    return sum(p * w for p, w in zip(tramo, PESOS, strict=True)) / sum(PESOS)


def calcular(dias: list[tuple[date, float]]) -> Alma | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    return Alma(
        _alma(precios[-PERIODO:]),
        _alma(precios[-PERIODO - 1 : -1]),
        precios[-1],
        precios[-2],
        sum(precios[-PERIODO:]) / PERIODO,
    )
