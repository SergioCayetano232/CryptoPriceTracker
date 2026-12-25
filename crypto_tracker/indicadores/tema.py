"""/tema: la media triple de Mulloy, que se queda mucho menos atrás que la normal."""

from dataclasses import dataclass
from datetime import date

from .macd import _media

PERIODO = 20
# Tres medias una encima de otra, cada una empezando donde acaba la de antes, y
# uno más para saber cómo estaba ayer.
MINIMO = 3 * PERIODO - 2 + 1
HORAS = 90 * 24
# En línea recta va justo en el precio: separarse menos que esto es ir pegado.
PLANO = 1e-9


@dataclass(frozen=True)
class Tema:
    valor: float
    ayer: float
    ahora: float  # el precio
    ayer_precio: float
    normal: float  # la exponencial de 20 días de siempre, para comparar

    @property
    def lado(self) -> str:
        return "sube" if self.valor > self.ayer else "baja"

    @property
    def separado(self) -> float:
        """Lo que el precio se separa de la triple, en %."""
        return (self.ahora / self.valor - 1) * 100

    @property
    def separado_normal(self) -> float:
        """Lo mismo con la normal: suele ser bastante más."""
        return (self.ahora / self.normal - 1) * 100

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy el precio la ha pasado hacia arriba, 'baja' al revés."""
        antes = self.ayer_precio / self.ayer - 1
        hoy = self.ahora / self.valor - 1
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None


def calcular(dias: list[tuple[date, float]]) -> Tema | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    una = _media(precios, PERIODO)
    dos = _media(una, PERIODO)
    tres = _media(dos, PERIODO)
    # Las tres acaban el mismo día: las junto por el final.
    triple = [
        3 * a - 3 * b + c
        for a, b, c in zip(una[-len(tres) :], dos[-len(tres) :], tres, strict=True)
    ]
    return Tema(triple[-1], triple[-2], precios[-1], precios[-2], una[-1])
