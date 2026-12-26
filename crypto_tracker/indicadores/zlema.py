"""/zlema: la media exponencial sin retraso de Ehlers y Way."""

from dataclasses import dataclass
from datetime import date

from .macd import _media

PERIODO = 20
# Lo que se queda atrás una exponencial de PERIODO días: eso se le suma por delante.
RETRASO = (PERIODO - 1) // 2
# Los del retraso para el primer valor corregido, PERIODO para la media y uno
# para saber cómo estaba ayer.
MINIMO = RETRASO + PERIODO + 1
HORAS = 90 * 24
PLANO = 1e-9


@dataclass(frozen=True)
class Zlema:
    valor: float
    ayer: float
    ahora: float  # el precio
    ayer_precio: float
    normal: float  # la exponencial de siempre, para comparar

    @property
    def lado(self) -> str:
        return "sube" if self.valor > self.ayer else "baja"

    @property
    def separado(self) -> float:
        """Lo que el precio se separa de ella, en %."""
        return (self.ahora / self.valor - 1) * 100

    @property
    def separado_normal(self) -> float:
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


def calcular(dias: list[tuple[date, float]]) -> Zlema | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    # Cada precio, más lo que ha cambiado desde hace RETRASO días.
    corregidos = [
        2 * p - antes for antes, p in zip(precios, precios[RETRASO:], strict=False)
    ]
    zlema = _media(corregidos, PERIODO)
    return Zlema(
        zlema[-1], zlema[-2], precios[-1], precios[-2], _media(precios, PERIODO)[-1]
    )
