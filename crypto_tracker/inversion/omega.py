"""/omega: lo que gana tu cartera en los días buenos por lo que pierde en los malos."""

import math
from dataclasses import dataclass
from datetime import date

from . import sharpe

EJEMPLO = "/omega 90d"

MIN_CAMBIOS = 30

# De peor a mejor: (hasta, nota).
NOTAS = [
    (1.0, "pierdes: los días malos pesan más que los buenos"),
    (1.2, "justo: ganas, pero por poco"),
    (1.5, "bueno"),
    (math.inf, "muy bueno: los días buenos mandan"),
]


@dataclass(frozen=True)
class Omega:
    gana: float  # la suma de los días que subió, en dinero
    pierde: float  # la de los que bajó, en positivo
    buenos: int
    malos: int
    contados: int

    @property
    def ratio(self) -> float:
        return self.gana / self.pierde

    @property
    def nota(self) -> str:
        # Redondeado, que un 0,999 saldría "1,00" y diciendo que pierdes.
        ratio = round(self.ratio, 2)
        return next(texto for hasta, texto in NOTAS if ratio < hasta)


def interpretar(argumento: str) -> int:
    return sharpe.interpretar(argumento, EJEMPLO)


def calcular(dias: list[tuple[date, float]]) -> Omega | None:
    """dias es el valor al final de cada día. None sin MIN_CAMBIOS cambios de un día
    al siguiente o si no ha bajado ninguno: no habría por qué dividir."""
    # En dinero y no en %, como el de los libros: así lo que sobra es justo lo ganado.
    cambios = [
        hoy - ayer
        for (d1, ayer), (d2, hoy) in zip(dias, dias[1:], strict=False)
        if ayer > 0 and hoy > 0 and (d2 - d1).days == 1
    ]
    pierde = -sum(c for c in cambios if c < 0)
    if len(cambios) < MIN_CAMBIOS or not pierde:
        return None
    return Omega(
        gana=sum(c for c in cambios if c > 0),
        pierde=pierde,
        buenos=sum(c > 0 for c in cambios),
        malos=sum(c < 0 for c in cambios),
        contados=len(cambios),
    )
