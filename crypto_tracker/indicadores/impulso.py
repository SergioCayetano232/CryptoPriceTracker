"""/impulso: el sistema de Elder, cada día verde, rojo o azul según la media de 13
días y el histograma del MACD."""

from dataclasses import dataclass
from datetime import date

from .macd import LENTA, RAPIDA, SEÑAL, _media

MEDIA = 13
# El primer histograma sale el día 34, y hace falta el de antes para ver si crece.
MINIMO = LENTA + SEÑAL
HORAS = 90 * 24
# Los días que salen en la tira.
TIRA = 10
# Con una recta, la media y el histograma "suben" por restos de decimales.
PLANO = 1e-9


@dataclass(frozen=True)
class Impulso:
    colores: list[str]  # 'verde', 'rojo' o 'azul', del más viejo a hoy
    media: float
    ahora: float

    @property
    def hoy(self) -> str:
        return self.colores[-1]

    @property
    def racha(self) -> int:
        """Los días seguidos que lleva con el color de hoy, contando hoy."""
        n = 0
        for c in reversed(self.colores):
            if c != self.hoy:
                break
            n += 1
        return n

    @property
    def ayer(self) -> str:
        return self.colores[-2]


def _color(media_sube: float, hist_sube: float) -> str:
    if media_sube > PLANO and hist_sube > PLANO:
        return "verde"
    if media_sube < -PLANO and hist_sube < -PLANO:
        return "rojo"
    return "azul"


def calcular(dias: list[tuple[date, float]]) -> Impulso | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None

    rapida = _media(precios, RAPIDA)
    lenta = _media(precios, LENTA)
    lineas = [r - le for r, le in zip(rapida[LENTA - RAPIDA :], lenta, strict=True)]
    señal = _media(lineas, SEÑAL)
    hist = [m - s for m, s in zip(lineas[SEÑAL - 1 :], señal, strict=True)]
    media = _media(precios, MEDIA)

    # Las dos listas acaban hoy: las junto por el final.
    n = min(len(hist), len(media)) - 1
    # Escalo la media al precio para que PLANO valga igual con bitcoin que con
    # una de céntimos.
    colores = [
        _color(
            (media[-n + i] - media[-n + i - 1]) / precios[-1],
            (hist[-n + i] - hist[-n + i - 1]) / precios[-1],
        )
        for i in range(n)
    ]
    return Impulso(colores, media[-1], precios[-1])
