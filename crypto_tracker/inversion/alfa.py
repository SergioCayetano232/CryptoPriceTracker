"""/alfa: lo que ha hecho tu cartera aparte de lo que le tocaba por bitcoin."""

from dataclasses import dataclass
from datetime import date

from ..indicadores import beta
from . import sharpe

EJEMPLO = "/alfa 90d"

MIN_DIAS = 30
# Por debajo de un punto lo doy por lo mismo.
EMPATE = 1.0


@dataclass(frozen=True)
class Alfa:
    gana: float  # tu cartera en el tramo, en %
    bitcoin: float
    beta: float
    correlacion: float
    dias: int

    @property
    def tocaba(self) -> float:
        """Lo que habría hecho solo por seguir a bitcoin."""
        return self.beta * self.bitcoin

    @property
    def alfa(self) -> float:
        return self.gana - self.tocaba

    @property
    def lado(self) -> str:
        """'mejor', 'peor' o 'igual' que lo que tocaba."""
        if abs(self.alfa) < EMPATE:
            return "igual"
        return "mejor" if self.alfa > 0 else "peor"


def interpretar(argumento: str) -> int:
    return sharpe.interpretar(argumento, EJEMPLO)


def calcular(
    suyos: list[tuple[date, float]], btc: list[tuple[date, float]]
) -> Alfa | None:
    """El valor de la cartera y el precio de bitcoin al final de cada día. None con
    menos de MIN_DIAS en común o si alguno no se ha movido."""
    de_btc = {dia: p for dia, p in btc if p > 0}
    comunes = [(dia, v, de_btc[dia]) for dia, v in suyos if v > 0 and dia in de_btc]
    if len(comunes) < MIN_DIAS:
        return None
    b = beta.calcular(
        "cartera", [(d, v) for d, v, _ in comunes], [(d, p) for d, _, p in comunes]
    )
    if b is None:
        return None
    (_, v0, p0), (_, v1, p1) = comunes[0], comunes[-1]
    return Alfa(
        (v1 / v0 - 1) * 100, (p1 / p0 - 1) * 100, b.beta, b.correlacion, len(comunes)
    )
