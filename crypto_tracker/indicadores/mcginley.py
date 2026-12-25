"""/mcginley: la media dinámica de McGinley, que cambia de velocidad sola: frena
cuando el precio sube y corre cuando cae."""

from dataclasses import dataclass
from datetime import date

PERIODO = 14
# Moverse menos de esto al día es estar parada.
QUIETA = 0.1
# Unas semanas para olvidarse de dónde empezó.
MINIMO = 40
HORAS = 90 * 24


@dataclass(frozen=True)
class McGinley:
    valor: float
    ayer: float
    ahora: float  # el precio
    ayer_precio: float
    media: float  # la normal de 14 días, para comparar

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

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy el precio la ha pasado hacia arriba, 'baja' al revés."""
        if (self.ayer_precio > self.ayer) == (self.ahora > self.valor):
            return None
        return "sube" if self.ahora > self.valor else "baja"


def calcular(dias: list[tuple[date, float]]) -> McGinley | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    medias = [sum(precios[:PERIODO]) / PERIODO]
    for p in precios[PERIODO:]:
        antes = medias[-1]
        # La cuarta potencia: con el precio un 10 % por encima va un tercio más
        # despacio, y un 10 % por debajo, la mitad más deprisa: pilla antes las caídas.
        medias.append(antes + (p - antes) / (PERIODO * (p / antes) ** 4))
    return McGinley(
        medias[-1],
        medias[-2],
        precios[-1],
        precios[-2],
        sum(precios[-PERIODO:]) / PERIODO,
    )
