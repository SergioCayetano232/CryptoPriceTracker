"""/trix: hacia dónde va el precio, con una media de 15 días suavizada tres veces."""

from dataclasses import dataclass
from datetime import date

from .macd import _media

PERIODO = 15
SEÑAL = 9
# Cada media se come PERIODO - 1 días; luego uno para el primer cambio, la señal
# y uno más para saber cómo estaba ayer.
MINIMO = 3 * (PERIODO - 1) + 1 + SEÑAL + 1
HORAS = 90 * 24


@dataclass(frozen=True)
class Trix:
    valor: float  # lo que cambia al día la media triple, en %
    señal: float
    ayer: float
    ayer_señal: float

    @property
    def lado(self) -> str:
        return "sube" if self.valor > 0 else "baja"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal hacia ese lado; None si no."""
        if (self.ayer > self.ayer_señal) == (self.valor > self.señal):
            return None
        return "sube" if self.valor > self.señal else "baja"


def calcular(dias: list[tuple[date, float]]) -> Trix | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    triple = _media(_media(_media(precios, PERIODO), PERIODO), PERIODO)
    cambios = [(h / a - 1) * 100 for a, h in zip(triple, triple[1:], strict=False)]
    señal = _media(cambios, SEÑAL)
    return Trix(cambios[-1], señal[-1], cambios[-2], señal[-2])
