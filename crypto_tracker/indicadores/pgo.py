"""/pgo: el «Pretty Good Oscillator» de Mark Johnson, cuántas veces lo que se
mueve en un día se ha alejado el precio de su media."""

from dataclasses import dataclass

from .atr import _rango
from .estocastico import Vela
from .macd import _media

PERIODO = 14
# Johnson lo usaba así: pasar de 3 es arrancar; volver a cero, que se acabó.
SALIDA = 3.0
# El primer rango mira el cierre de antes, y uno más para saber cómo iba ayer.
MINIMO = PERIODO + 2
HORAS = 90 * 24


@dataclass(frozen=True)
class Pgo:
    valor: float  # en días normales de movimiento: 2 es dos veces lo de un día
    ayer: float
    media: float  # la simple de PERIODO días
    atr: float  # lo que se mueve en un día normal
    ahora: float

    @property
    def zona(self) -> str:
        if self.valor >= SALIDA:
            return "arriba"
        return "abajo" if self.valor <= -SALIDA else "dentro"

    @property
    def cruce(self) -> str | None:
        """Si hoy ha salido por arriba o por abajo, o ha vuelto a pasar por cero."""
        if self.ayer < SALIDA <= self.valor:
            return "sale_arriba"
        if self.ayer > -SALIDA >= self.valor:
            return "sale_abajo"
        if (self.ayer > 0) != (self.valor > 0) and self.valor != 0:
            return "cero"
        return None


def calcular(lista: list[Vela]) -> Pgo | None:
    """None sin MINIMO días seguidos con precio. lista sale de estocastico.velas."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    rangos = [_rango(v, a.cierre) for a, v in zip(lista, lista[1:], strict=False)]
    atrs = _media(rangos, PERIODO)
    cierres = [v.cierre for v in lista]
    valores = []
    # Cada atr va con su último día: el primero cierra el tramo de PERIODO rangos.
    for atr, i in zip(atrs, range(PERIODO, len(lista)), strict=True):
        media = sum(cierres[i - PERIODO + 1 : i + 1]) / PERIODO
        # Sin moverse nada, ni lejos ni cerca: cero.
        valores.append((cierres[i] - media) / atr if atr else 0.0)
    media = sum(cierres[-PERIODO:]) / PERIODO
    return Pgo(valores[-1], valores[-2], media, atrs[-1], cierres[-1])
