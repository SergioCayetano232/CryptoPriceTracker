"""/ravi: el índice de Tushar Chande que mide si hay tendencia por lo que se
separan la media de una semana y la de dos meses."""

from dataclasses import dataclass
from datetime import date

CORTA = 7
LARGA = 65
# El corte de Chande: por encima del 3 % hay tendencia.
TENDENCIA = 3.0
SEMANA = 7
# La larga y una semana más para comparar.
MINIMO = LARGA + SEMANA
HORAS = 90 * 24


@dataclass(frozen=True)
class Ravi:
    valor: float  # lo que se separan, en % de la larga, siempre positivo
    hace_semana: float
    corta: float
    larga: float

    @property
    def lado(self) -> str:
        return "sube" if self.corta >= self.larga else "baja"

    @property
    def tendencia(self) -> bool:
        return self.valor >= TENDENCIA

    @property
    def va(self) -> str:
        """'mas' si se separan más que hace una semana, 'menos' si se juntan."""
        return "mas" if self.valor > self.hace_semana else "menos"


def _ravi(precios: list[float]) -> tuple[float, float, float]:
    corta = sum(precios[-CORTA:]) / CORTA
    larga = sum(precios[-LARGA:]) / LARGA
    return abs(corta / larga - 1) * 100, corta, larga


def calcular(dias: list[tuple[date, float]]) -> Ravi | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    valor, corta, larga = _ravi(precios)
    antes, _, _ = _ravi(precios[:-SEMANA])
    return Ravi(valor, antes, corta, larga)
