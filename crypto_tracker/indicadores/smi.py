"""/blau: el SMI, el índice de momento estocástico de William Blau, dónde cierra
respecto al centro de lo que se ha movido, suavizado dos veces."""

from dataclasses import dataclass

from .estocastico import Vela
from .macd import _media

PERIODO = 10
SUAVIZADO = 3
SEÑAL = 3
SOBRECOMPRA = 40
SOBREVENTA = -40
# Lo que se come cada media y un día más para saber cómo estaba ayer.
MINIMO = PERIODO + 2 * (SUAVIZADO - 1) + (SEÑAL - 1) + 1
HORAS = 90 * 24
# En una subida recta valor y señal coinciden y los decimales harían cruces de mentira.
PLANO = 1e-9


@dataclass(frozen=True)
class Smi:
    valor: float  # de -100 (en lo más bajo) a 100 (en lo más alto)
    señal: float
    ayer: float
    ayer_señal: float
    techo: float  # lo más alto de los últimos PERIODO días
    suelo: float

    @property
    def zona(self) -> str:
        if self.valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if self.valor <= SOBREVENTA else "media"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal hacia ese lado; None si no."""
        antes = self.ayer - self.ayer_señal
        if self.valor > self.señal + PLANO and antes <= PLANO:
            return "sube"
        if self.valor < self.señal - PLANO and antes >= -PLANO:
            return "baja"
        return None


def calcular(lista: list[Vela]) -> Smi | None:
    """None sin MINIMO días seguidos con precio. lista sale de estocastico.velas."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    lejos, anchos = [], []
    for i in range(PERIODO - 1, len(lista)):
        tramo = lista[i - PERIODO + 1 : i + 1]
        techo = max(v.alto for v in tramo)
        suelo = min(v.bajo for v in tramo)
        lejos.append(lista[i].cierre - (techo + suelo) / 2)
        anchos.append(techo - suelo)
    arriba = _media(_media(lejos, SUAVIZADO), SUAVIZADO)
    ancho = _media(_media(anchos, SUAVIZADO), SUAVIZADO)
    # Sin moverse nada, justo en medio.
    valores = [
        a / (w / 2) * 100 if w else 0.0 for a, w in zip(arriba, ancho, strict=True)
    ]
    señal = _media(valores, SEÑAL)
    return Smi(valores[-1], señal[-1], valores[-2], señal[-2], techo, suelo)
