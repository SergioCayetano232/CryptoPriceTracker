"""/stochrsi: el estocástico del RSI, dónde está el RSI de hoy dentro de lo
que se ha movido en 14 días. Gira antes que el RSI, y también se equivoca más."""

from dataclasses import dataclass
from datetime import date

from .rsi import PERIODO as PERIODO_RSI
from .rsi import _valores

PERIODO = 14
SUAVE = 3
ALTO = 80
BAJO = 20
# Lo que se come el RSI, el estocástico, las dos medias de 3 y un día para ayer.
MINIMO = (PERIODO_RSI + 1) + (PERIODO - 1) + 2 * (SUAVE - 1) + 1
HORAS = 90 * 24


@dataclass(frozen=True)
class StochRsi:
    k: float  # de 0 a 100
    d: float
    ayer_k: float
    ayer_d: float
    rsi: float

    @property
    def zona(self) -> str:
        if self.k >= ALTO:
            return "alta"
        return "baja" if self.k <= BAJO else "media"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy %K ha cruzado %D hacia ese lado; None si no."""
        if (self.ayer_k > self.ayer_d) == (self.k > self.d):
            return None
        return "sube" if self.k > self.d else "baja"


def _medias(valores: list[float], n: int) -> list[float]:
    return [sum(valores[i - n + 1 : i + 1]) / n for i in range(n - 1, len(valores))]


def calcular(dias: list[tuple[date, float]]) -> StochRsi | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rsis = _valores(precios)
    crudos = []
    for i in range(PERIODO - 1, len(rsis)):
        tramo = rsis[i - PERIODO + 1 : i + 1]
        techo, suelo = max(tramo), min(tramo)
        # Con el RSI quieto dos semanas no hay dónde ponerlo: en medio.
        crudos.append(
            50.0 if techo == suelo else (rsis[i] - suelo) / (techo - suelo) * 100
        )
    ks = _medias(crudos, SUAVE)
    ds = _medias(ks, SUAVE)
    return StochRsi(ks[-1], ds[-1], ks[-2], ds[-2], rsis[-1])
