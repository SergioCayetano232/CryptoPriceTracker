"""/vidya: la media de Chande que corre con impulso y frena sin él."""

from dataclasses import dataclass
from datetime import date

from .chande import _valor as _cmo
from .macd import _media

PERIODO = 20
# El impulso se mide con el oscilador de Chande de 9 días, como lo hizo él.
IMPULSO = 9
# El impulso del primer día, PERIODO para que se asiente y uno para ayer.
MINIMO = IMPULSO + 1 + PERIODO + 1
HORAS = 90 * 24
PLANO = 1e-9


@dataclass(frozen=True)
class Vidya:
    valor: float
    ayer: float
    ahora: float  # el precio
    ayer_precio: float
    normal: float  # la exponencial de siempre, para comparar
    impulso: float  # de 0 a 100: lo que corre hoy respecto a la normal

    @property
    def lado(self) -> str:
        if self.valor > self.ayer * (1 + PLANO):
            return "sube"
        if self.valor < self.ayer * (1 - PLANO):
            return "baja"
        return "quieta"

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


def calcular(dias: list[tuple[date, float]]) -> Vidya | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    k = 2 / (PERIODO + 1)
    # Empieza en el precio: con todos los días que haya, el arranque ya no se nota.
    vidyas = [precios[IMPULSO]]
    impulso = 0.0
    for i in range(IMPULSO + 1, len(precios)):
        impulso = abs(_cmo(precios[i - IMPULSO : i + 1]))
        paso = k * impulso / 100
        vidyas.append(precios[i] * paso + vidyas[-1] * (1 - paso))
    return Vidya(
        vidyas[-1],
        vidyas[-2],
        precios[-1],
        precios[-2],
        _media(precios, PERIODO)[-1],
        impulso,
    )
