"""/klinger: el oscilador de volumen de Klinger, si lo negociado acompaña a la
tendencia o se le está acabando el empuje."""

from dataclasses import dataclass

from .macd import _media
from .mfi import Dia

RAPIDA, LENTA, SEÑAL = 34, 55, 13
# La lenta, la señal encima y uno más para saber cómo estaba ayer.
MINIMO = LENTA + SEÑAL + 1
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Klinger:
    # Divididos por el volumen medio: en unidades de lo negociado no se leen.
    valor: float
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


def _fuerzas(tramo: list[Dia]) -> list[float]:
    """La fuerza de volumen de cada día desde el segundo."""
    fuerzas = []
    rumbo_antes, rango_antes, acumulado = 0, 0.0, 0.0
    for antes, d in zip(tramo, tramo[1:], strict=False):
        suma, suma_antes = (
            d.alto + d.bajo + d.cierre,
            antes.alto + antes.bajo + antes.cierre,
        )
        rumbo = 1 if suma > suma_antes else -1
        rango = d.alto - d.bajo
        # Mientras sigue la tendencia se suma el rango; al girar, vuelve a empezar.
        acumulado = acumulado + rango if rumbo == rumbo_antes else rango_antes + rango
        # Sin moverse en todo el tramo no hay nada que medir.
        peso = abs(2 * (rango / acumulado - 1)) if acumulado else 0.0
        fuerzas.append(d.volumen * peso * rumbo)
        rumbo_antes, rango_antes = rumbo, rango
    return fuerzas


def calcular(lista: list[Dia]) -> Klinger | None:
    """None sin MINIMO días seguidos con precio y volumen."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    tramo = lista[inicio:]
    if len(tramo) < MINIMO:
        return None
    fuerzas = _fuerzas(tramo)
    rapida, lenta = _media(fuerzas, RAPIDA), _media(fuerzas, LENTA)
    kvo = [r - m for r, m in zip(rapida[LENTA - RAPIDA :], lenta, strict=True)]
    señal = _media(kvo, SEÑAL)
    volumen = _media([d.volumen for d in tramo[1:]], LENTA)[-1] or 1
    return Klinger(
        kvo[-1] / volumen,
        señal[-1] / volumen,
        kvo[-2] / volumen,
        señal[-2] / volumen,
    )
