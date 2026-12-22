"""/roscon: los días que faltan para Reyes y tu cartera en roscones."""

import math
from dataclasses import dataclass
from datetime import date

# Uno mediano de pastelería, con nata. Los del súper salen a la mitad.
PRECIO = 25


def reyes(hoy: date) -> date:
    este = date(hoy.year, 1, 6)
    return este if hoy <= este else date(hoy.year + 1, 1, 6)


@dataclass(frozen=True)
class Roscon:
    valor: float  # lo que vale tu cartera
    hoy: date

    @property
    def roscones(self) -> int:
        return math.floor(self.valor / PRECIO)

    @property
    def faltan(self) -> int:
        return (reyes(self.hoy) - self.hoy).days
