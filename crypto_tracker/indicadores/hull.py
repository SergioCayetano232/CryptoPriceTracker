"""/hull: la media de Hull, que va casi pegada al precio y gira antes que la normal."""

from dataclasses import dataclass
from datetime import date
from math import isqrt

PERIODO = 20
# La última pasada es de raíz de 20, redondeada: 4.
FINAL = isqrt(PERIODO)
# Uno para saber hacia dónde iba ayer y otro para anteayer, y ver si ha girado.
MINIMO = PERIODO + FINAL - 1 + 2
HORAS = 60 * 24


@dataclass(frozen=True)
class Hull:
    media: float
    precio: float
    ayer: float
    anteayer: float
    normal: float  # la media de 20 días de siempre, para comparar

    @property
    def lado(self) -> str:
        return "sube" if self.media > self.ayer else "baja"

    @property
    def giro(self) -> bool:
        """Si hoy ha cambiado de dirección."""
        return (self.media > self.ayer) != (self.ayer > self.anteayer)


def _ponderada(valores: list[float], n: int) -> list[float]:
    """Media que pesa n el último día, n - 1 el de antes... Una por cada valor
    a partir del n-ésimo."""
    pesos = range(1, n + 1)
    total = sum(pesos)
    return [
        sum(p * v for p, v in zip(pesos, valores[i - n + 1 : i + 1], strict=True))
        / total
        for i in range(n - 1, len(valores))
    ]


def calcular(dias: list[tuple[date, float]]) -> Hull | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    mitad = _ponderada(precios, PERIODO // 2)[PERIODO - PERIODO // 2 :]
    entera = _ponderada(precios, PERIODO)
    # El doble de la rápida menos la lenta adelanta lo que la lenta se retrasa.
    base = [2 * m - e for m, e in zip(mitad, entera, strict=True)]
    hull = _ponderada(base, FINAL)
    return Hull(
        media=hull[-1],
        precio=precios[-1],
        ayer=hull[-2],
        anteayer=hull[-3],
        normal=sum(precios[-PERIODO:]) / PERIODO,
    )
