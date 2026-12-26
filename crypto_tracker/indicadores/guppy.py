"""/guppy: las doce medias de Daryl Guppy, seis rápidas y seis lentas."""

from dataclasses import dataclass
from datetime import date

from .macd import _media

# Las de Guppy: las rápidas son de quien entra y sale, las lentas de quien aguanta.
RAPIDAS = (3, 5, 8, 10, 12, 15)
LENTAS = (30, 35, 40, 45, 50, 60)
# La más lenta y uno más, para saber cómo estaban ayer.
MINIMO = LENTAS[-1] + 1
HORAS = 90 * 24
PLANO = 1e-9


def _lado(rapidas: list[float], lentas: list[float]) -> str:
    if min(rapidas) > max(lentas) * (1 + PLANO):
        return "sube"
    if max(rapidas) < min(lentas) * (1 - PLANO):
        return "baja"
    return "cruzadas"


def _ancho(medias: list[float]) -> float:
    """Lo que ocupan de arriba abajo, en % de su centro."""
    centro = sum(medias) / len(medias)
    return (max(medias) - min(medias)) / centro * 100


@dataclass(frozen=True)
class Guppy:
    rapidas: list[float]  # de la más rápida a la más lenta
    lentas: list[float]
    rapidas_ayer: list[float]
    lentas_ayer: list[float]
    ahora: float

    @property
    def lado(self) -> str:
        """'sube' con todas las rápidas por encima de las lentas, 'baja' al
        revés y 'cruzadas' si se enredan."""
        return _lado(self.rapidas, self.lentas)

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy se han despegado; None si no."""
        antes = _lado(self.rapidas_ayer, self.lentas_ayer)
        return self.lado if self.lado != antes and self.lado != "cruzadas" else None

    @property
    def hueco(self) -> float:
        """Del centro de las lentas al de las rápidas, en %."""
        return self._hueco(self.rapidas, self.lentas)

    @property
    def hueco_ayer(self) -> float:
        return self._hueco(self.rapidas_ayer, self.lentas_ayer)

    @property
    def ancho_lentas(self) -> float:
        return _ancho(self.lentas)

    @property
    def ancho_lentas_ayer(self) -> float:
        return _ancho(self.lentas_ayer)

    @staticmethod
    def _hueco(rapidas: list[float], lentas: list[float]) -> float:
        return (sum(rapidas) / len(rapidas)) / (sum(lentas) / len(lentas)) * 100 - 100


def calcular(dias: list[tuple[date, float]]) -> Guppy | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rapidas = [_media(precios, n) for n in RAPIDAS]
    lentas = [_media(precios, n) for n in LENTAS]
    return Guppy(
        [m[-1] for m in rapidas],
        [m[-1] for m in lentas],
        [m[-2] for m in rapidas],
        [m[-2] for m in lentas],
        precios[-1],
    )
