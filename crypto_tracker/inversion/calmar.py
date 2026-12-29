"""/calmar: cuánto gana tu cartera por cada punto de su peor caída."""

import math
from dataclasses import dataclass
from datetime import date

from . import sharpe

EJEMPLO = "/calmar 90d"

MIN_DIAS = 30

# De peor a mejor: (hasta, nota).
NOTAS = [
    (0.0, "pierdes: la caída no se ha recuperado"),
    (1.0, "flojo: has llegado a caer más de lo que has ganado"),
    (3.0, "bueno: ganas más de lo que has llegado a caer"),
    (math.inf, "muy bueno: ganas mucho más de lo que has llegado a caer"),
]


@dataclass(frozen=True)
class Calmar:
    gana: float  # en todo el tramo, en %
    peor: float  # la peor caída de un pico a un valle, en % y negativa
    pico: date
    valle: date
    dias: int

    @property
    def ratio(self) -> float:
        return self.gana / -self.peor

    @property
    def nota(self) -> str:
        # Redondeado, que un 0,999 saldría "1,00" y con la nota de abajo.
        ratio = round(self.ratio, 2)
        return next(texto for hasta, texto in NOTAS if ratio < hasta)


def interpretar(argumento: str) -> int:
    return sharpe.interpretar(argumento, EJEMPLO)


def calcular(dias: list[tuple[date, float]]) -> Calmar | None:
    """dias es el valor al final de cada día. None con menos de MIN_DIAS o si no ha
    caído ni una vez: no habría por qué dividir."""
    dias = [(dia, valor) for dia, valor in dias if valor > 0]
    if len(dias) < MIN_DIAS:
        return None
    alto = dias[0]
    peor, pico, valle = 0.0, alto[0], alto[0]
    for dia, valor in dias[1:]:
        if valor >= alto[1]:
            alto = (dia, valor)
            continue
        caida = (valor / alto[1] - 1) * 100
        if caida < peor:
            peor, pico, valle = caida, alto[0], dia
    # Una cartera de estables baja por los decimales, no de verdad.
    if peor > -0.1:
        return None
    gana = (dias[-1][1] / dias[0][1] - 1) * 100
    return Calmar(gana, peor, pico, valle, len(dias))
