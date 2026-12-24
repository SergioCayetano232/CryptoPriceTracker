"""/tsi: el índice de fuerza verdadera, lo que se mueve cada día suavizado dos
veces y comparado con lo que se mueve sin mirar hacia dónde."""

from dataclasses import dataclass
from datetime import date

from .macd import _media

LARGO = 25
CORTO = 13
SEÑAL = 7
SOBRECOMPRA = 25
SOBREVENTA = -25
# El primer cambio, lo que se come cada media, la señal y un día más para ayer.
MINIMO = 1 + (LARGO - 1) + (CORTO - 1) + SEÑAL + 1
HORAS = 90 * 24


@dataclass(frozen=True)
class Tsi:
    valor: float  # de -100 a 100
    señal: float
    ayer: float
    ayer_señal: float

    @property
    def zona(self) -> str:
        if self.valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if self.valor <= SOBREVENTA else "media"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal hacia ese lado; None si no."""
        if (self.ayer > self.ayer_señal) == (self.valor > self.señal):
            return None
        return "sube" if self.valor > self.señal else "baja"


def calcular(dias: list[tuple[date, float]]) -> Tsi | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    cambios = [h - a for a, h in zip(precios, precios[1:], strict=False)]
    arriba = _media(_media(cambios, LARGO), CORTO)
    total = _media(_media([abs(c) for c in cambios], LARGO), CORTO)
    # Si no se ha movido nada, ni fuerza ni flojera: cero.
    valores = [a / t * 100 if t else 0.0 for a, t in zip(arriba, total, strict=True)]
    señal = _media(valores, SEÑAL)
    return Tsi(valores[-1], señal[-1], valores[-2], señal[-2])
