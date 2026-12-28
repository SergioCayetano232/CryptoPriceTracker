"""/rmi: el índice de momento relativo de Altman, un RSI que compara cada día con
el de hace 5 en vez de con el de ayer."""

from dataclasses import dataclass
from datetime import date

from .rsi import _rsi

PERIODO = 14
MOMENTO = 5
SOBRECOMPRA = 70
SOBREVENTA = 30

# Los primeros MOMENTO días solo sirven para comparar, y uno más para ayer.
MINIMO = PERIODO + MOMENTO + 1
HORAS = 90 * 24


@dataclass(frozen=True)
class Rmi:
    valor: float
    ayer: float
    rsi: float  # el de siempre, para compararlo
    cambio: float  # lo que ha hecho el precio en los últimos MOMENTO días, en %

    @property
    def zona(self) -> str:
        if self.valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if self.valor <= SOBREVENTA else "media"

    @property
    def sale(self) -> str | None:
        """'de_baja' si ayer estaba en sobreventa y hoy no; 'de_alta' al revés."""
        if self.ayer <= SOBREVENTA < self.valor:
            return "de_baja"
        if self.ayer >= SOBRECOMPRA > self.valor:
            return "de_alta"
        return None


def valores(precios: list[float], momento: int) -> list[float]:
    """El de cada día, a partir del primero que se puede. Con momento 1, el RSI."""
    cambios = [b - a for a, b in zip(precios, precios[momento:], strict=False)]
    sube = sum(max(c, 0) for c in cambios[:PERIODO]) / PERIODO
    baja = sum(max(-c, 0) for c in cambios[:PERIODO]) / PERIODO
    salida = [_rsi(sube, baja)]
    for c in cambios[PERIODO:]:
        sube = (sube * (PERIODO - 1) + max(c, 0)) / PERIODO
        baja = (baja * (PERIODO - 1) + max(-c, 0)) / PERIODO
        salida.append(_rsi(sube, baja))
    return salida


def calcular(dias: list[tuple[date, float]]) -> Rmi | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rmis = valores(precios, MOMENTO)
    return Rmi(
        rmis[-1],
        rmis[-2],
        valores(precios, 1)[-1],
        (precios[-1] / precios[-1 - MOMENTO] - 1) * 100,
    )
