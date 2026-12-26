"""/t3: la media T3 de Tim Tillson, suave y con poco retraso."""

from dataclasses import dataclass
from datetime import date

from .macd import _media

# Los de Tillson: seis exponenciales de 5 días y el «factor de volumen» a 0,7.
PERIODO = 5
FACTOR = 0.7
# Cada exponencial gasta PERIODO - 1 días en arrancar; dos más para ver el giro.
MINIMO = 6 * (PERIODO - 1) + 3
HORAS = 90 * 24
PLANO = 1e-9

_A = FACTOR
PESOS = (
    -(_A**3),  # la sexta
    3 * _A**2 + 3 * _A**3,  # la quinta
    -6 * _A**2 - 3 * _A - 3 * _A**3,  # la cuarta
    1 + 3 * _A + _A**3 + 3 * _A**2,  # la tercera
)


def _lado(hoy: float, antes: float) -> str:
    if hoy > antes * (1 + PLANO):
        return "sube"
    if hoy < antes * (1 - PLANO):
        return "baja"
    return "quieta"


@dataclass(frozen=True)
class T3:
    valor: float
    ayer: float
    anteayer: float
    ahora: float  # el precio
    ayer_precio: float
    normal: float  # la exponencial de PERIODO días, para comparar

    @property
    def lado(self) -> str:
        return _lado(self.valor, self.ayer)

    @property
    def giro(self) -> str | None:
        """'sube' o 'baja' si hoy ha cambiado de dirección; None si no."""
        antes = _lado(self.ayer, self.anteayer)
        if self.lado != antes and self.lado != "quieta":
            return self.lado
        return None

    @property
    def separado(self) -> float:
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


def calcular(dias: list[tuple[date, float]]) -> T3 | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    capas = [precios]
    for _ in range(6):
        capas.append(_media(capas[-1], PERIODO))
    # La sexta es la más corta: las demás se cortan por detrás para ir a la par.
    n = len(capas[6])
    t3 = [
        sum(p * c[len(c) - n + i] for p, c in zip(PESOS, capas[6:2:-1], strict=True))
        for i in range(n)
    ]
    return T3(t3[-1], t3[-2], t3[-3], precios[-1], precios[-2], capas[1][-1])
