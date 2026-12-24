"""/kama: la media de Kaufman, que corre cuando el precio va limpio hacia un
lado y se queda quieta cuando va a tirones."""

from dataclasses import dataclass
from datetime import date

PERIODO = 10
RAPIDA = 2
LENTA = 30
# Con eficiencia por debajo de esto el precio va más a tirones que hacia un lado.
RUIDO = 0.3
# Moverse menos de esto al día es estar parada.
QUIETA = 0.1
# Necesita unas semanas para olvidarse de dónde empezó.
MINIMO = 40
HORAS = 90 * 24


@dataclass(frozen=True)
class Kama:
    valor: float
    ayer: float
    ahora: float  # el precio
    eficiencia: float  # de 0 (puro ruido) a 1 (en línea recta), en 10 días

    @property
    def cambio(self) -> float:
        """Lo que se ha movido la media hoy, en %."""
        return (self.valor / self.ayer - 1) * 100

    @property
    def rumbo(self) -> str:
        if abs(self.cambio) < QUIETA:
            return "quieta"
        return "sube" if self.cambio > 0 else "baja"

    @property
    def separado(self) -> float:
        """Lo que el precio se separa de la media, en %."""
        return (self.ahora / self.valor - 1) * 100


def _eficiencia(tramo: list[float]) -> float:
    recorrido = sum(abs(b - a) for a, b in zip(tramo, tramo[1:], strict=False))
    if not recorrido:
        return 0.0
    return abs(tramo[-1] - tramo[0]) / recorrido


def calcular(dias: list[tuple[date, float]]) -> Kama | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rapida, lenta = 2 / (RAPIDA + 1), 2 / (LENTA + 1)
    # Desde la media de los primeros días: con el precio de un día suelto, a tirones
    # se quedaría semanas pegada a ese día.
    medias = [sum(precios[: PERIODO + 1]) / (PERIODO + 1)]
    for i in range(PERIODO + 1, len(precios)):
        er = _eficiencia(precios[i - PERIODO : i + 1])
        paso = (er * (rapida - lenta) + lenta) ** 2
        medias.append(medias[-1] + paso * (precios[i] - medias[-1]))
    return Kama(
        medias[-1], medias[-2], precios[-1], _eficiencia(precios[-PERIODO - 1 :])
    )
