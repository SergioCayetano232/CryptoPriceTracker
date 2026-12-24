"""/ppo: el MACD en %, para poder comparar criptos de precios muy distintos."""

from dataclasses import dataclass
from datetime import date

from .macd import LENTA, RAPIDA, SEÑAL, _media

# Un día más que el MACD para saber cómo estaba la señal ayer.
MINIMO = LENTA + SEÑAL
HORAS = 90 * 24
# Las que se comparan de una vez: más no caben bien en un mensaje.
TOPE = 10


@dataclass(frozen=True)
class Ppo:
    valor: float  # lo que la media de 12 se separa de la de 26, en %
    señal: float
    ayer: float
    ayer_señal: float

    @property
    def histograma(self) -> float:
        return self.valor - self.señal

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal hacia ese lado; None si no."""
        if (self.ayer > self.ayer_señal) == (self.valor > self.señal):
            return None
        return "sube" if self.valor > self.señal else "baja"


def calcular(dias: list[tuple[date, float]]) -> Ppo | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rapida = _media(precios, RAPIDA)[LENTA - RAPIDA :]
    lenta = _media(precios, LENTA)
    lineas = [(r / le - 1) * 100 for r, le in zip(rapida, lenta, strict=True)]
    señal = _media(lineas, SEÑAL)
    return Ppo(lineas[-1], señal[-1], lineas[-2], señal[-2])


def ordenar(lista: list[tuple[str, Ppo]]) -> list[tuple[str, Ppo]]:
    """La que más empuja hacia arriba primero."""
    return sorted(lista, key=lambda x: x[1].valor, reverse=True)
