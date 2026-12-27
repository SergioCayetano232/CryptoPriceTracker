"""/ift: el RSI de 5 días pasado por la transformada de Fisher inversa, que lo
aprieta contra -1 y +1 para que las señales salgan claras."""

from dataclasses import dataclass
from datetime import date
from math import tanh

from .rsi import _rsi

PERIODO = 5
SUAVIZADO = 9
# Los cortes de Ehlers: volver de -0,5 es comprar y caer de +0,5, vender.
CORTE = 0.5
# Lo que necesita el primer RSI, lo que se come la media y uno para ayer.
MINIMO = PERIODO + 1 + (SUAVIZADO - 1) + 1
HORAS = 90 * 24


@dataclass(frozen=True)
class Ift:
    valor: float  # de -1 a 1
    ayer: float
    rsi: float  # el de 5 días, sin transformar

    @property
    def zona(self) -> str:
        if self.valor >= CORTE:
            return "alta"
        return "baja" if self.valor <= -CORTE else "media"

    @property
    def señal(self) -> str | None:
        """'compra' si hoy sale de abajo, 'venta' si hoy cae de arriba."""
        if self.ayer <= -CORTE < self.valor:
            return "compra"
        if self.ayer >= CORTE > self.valor:
            return "venta"
        return None


def _rsis(precios: list[float]) -> list[float]:
    cambios = [b - a for a, b in zip(precios, precios[1:], strict=False)]
    sube = sum(max(c, 0) for c in cambios[:PERIODO]) / PERIODO
    baja = sum(max(-c, 0) for c in cambios[:PERIODO]) / PERIODO
    valores = [_rsi(sube, baja)]
    for c in cambios[PERIODO:]:
        sube = (sube * (PERIODO - 1) + max(c, 0)) / PERIODO
        baja = (baja * (PERIODO - 1) + max(-c, 0)) / PERIODO
        valores.append(_rsi(sube, baja))
    return valores


def _ponderada(valores: list[float]) -> float:
    """Media ponderada: el último pesa SUAVIZADO y el primero, uno."""
    pesos = range(1, len(valores) + 1)
    return sum(v * p for v, p in zip(valores, pesos, strict=True)) / sum(pesos)


def calcular(dias: list[tuple[date, float]]) -> Ift | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rsis = _rsis(precios)
    # El RSI de 0 a 100 pasa a -5 y +5, que es donde la tanh ya ha llegado al tope.
    centrados = [(r - 50) / 10 for r in rsis]
    hoy = tanh(_ponderada(centrados[-SUAVIZADO:]))
    ayer = tanh(_ponderada(centrados[-SUAVIZADO - 1 : -1]))
    return Ift(hoy, ayer, rsis[-1])
