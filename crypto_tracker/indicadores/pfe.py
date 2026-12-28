"""/pfe: la eficiencia fractal polarizada de Hannula, lo recto que va el precio en
10 días, con el signo de hacia dónde."""

import math
from dataclasses import dataclass
from datetime import date

from .macd import _media

PERIODO = 10
SUAVIZADO = 5
# Más allá de 50 (o de -50) va bastante recto; cerca de cero, a tirones.
RECTO = 50
LIOSO = 10

MINIMO = PERIODO + SUAVIZADO + 1
HORAS = 90 * 24
# Medio punto arriba o abajo de un día a otro es quedarse igual.
PLANO = 0.5


@dataclass(frozen=True)
class Pfe:
    valor: float  # de -100 a 100, suavizado
    ayer: float
    sin_suavizar: float
    cambio: float  # lo que se ha movido en los 10 días, en %

    @property
    def lectura(self) -> str:
        if self.valor >= RECTO:
            return "sube_recto"
        if self.valor <= -RECTO:
            return "baja_recto"
        return "lioso" if abs(self.valor) < LIOSO else "flojo"

    @property
    def rumbo(self) -> str:
        """'mas' si va más recto que ayer, 'menos' al revés, 'igual' si no cambia."""
        antes, hoy = abs(self.ayer), abs(self.valor)
        if abs(hoy - antes) < PLANO:
            return "igual"
        return "mas" if hoy > antes else "menos"


def _crudo(tramo: list[float]) -> float:
    # En % del primer día: con los precios tal cual, el paso de un día (el 1 de la
    # raíz) no pintaría nada en bitcoin y lo sería todo en una de céntimos.
    p = [x / tramo[0] * 100 for x in tramo]
    recto = math.hypot(p[-1] - p[0], PERIODO)
    camino = sum(math.hypot(b - a, 1) for a, b in zip(p, p[1:], strict=False))
    signo = 1 if p[-1] > p[0] else -1 if p[-1] < p[0] else 0
    return signo * recto / camino * 100


def calcular(dias: list[tuple[date, float]]) -> Pfe | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    crudos = [
        _crudo(precios[i - PERIODO : i + 1]) for i in range(PERIODO, len(precios))
    ]
    suaves = _media(crudos, SUAVIZADO)
    return Pfe(
        suaves[-1],
        suaves[-2],
        crudos[-1],
        (precios[-1] / precios[-1 - PERIODO] - 1) * 100,
    )
