"""/ichimoku: la nube, y si el precio va por encima, dentro o por debajo."""

from dataclasses import dataclass

from .estocastico import Vela

# Los de Hosoda, que todo el mundo deja tal cual aunque la cripto no pare el finde.
CORTA, MEDIA, LARGA = 9, 26, 52
# La nube de hoy se calculó hace MEDIA días con LARGA días de antes.
MINIMO = LARGA + MEDIA
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Ichimoku:
    ahora: float
    tenkan: float  # la línea rápida, el medio de 9 días
    kijun: float  # la lenta, el de 26
    nube_a: float  # la nube de hoy
    nube_b: float
    futura_a: float  # la que se dibuja dentro de 26 días, con lo de hoy
    futura_b: float
    hace: float  # el cierre de hace 26 días, contra el que se mide el chikou

    @property
    def lado(self) -> str:
        """encima, dentro o debajo de la nube de hoy."""
        if self.ahora > max(self.nube_a, self.nube_b):
            return "encima"
        if self.ahora < min(self.nube_a, self.nube_b):
            return "debajo"
        return "dentro"

    @property
    def señales(self) -> dict[str, bool | None]:
        """Cada una a favor de subir (True), de bajar (False) o en empate (None)."""

        def voto(a: float, b: float) -> bool | None:
            return None if a == b else a > b

        return {
            "nube": None if self.lado == "dentro" else self.lado == "encima",
            "lineas": voto(self.tenkan, self.kijun),
            "chikou": voto(self.ahora, self.hace),
            "futura": voto(self.futura_a, self.futura_b),
        }

    @property
    def a_favor(self) -> int:
        return sum(1 for v in self.señales.values() if v is True)

    @property
    def en_contra(self) -> int:
        return sum(1 for v in self.señales.values() if v is False)


def _medio(velas: list[Vela]) -> float:
    return (max(v.alto for v in velas) + min(v.bajo for v in velas)) / 2


def _lineas(lista: list[Vela], i: int) -> tuple[float, float, float, float]:
    """(tenkan, kijun, nube A, nube B) calculadas el día i."""
    tenkan = _medio(lista[i - CORTA + 1 : i + 1])
    kijun = _medio(lista[i - MEDIA + 1 : i + 1])
    return tenkan, kijun, (tenkan + kijun) / 2, _medio(lista[i - LARGA + 1 : i + 1])


def calcular(lista: list[Vela]) -> Ichimoku | None:
    """None sin MINIMO días seguidos."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    hoy = len(lista) - 1
    tenkan, kijun, futura_a, futura_b = _lineas(lista, hoy)
    _, _, nube_a, nube_b = _lineas(lista, hoy - MEDIA)
    return Ichimoku(
        lista[hoy].cierre,
        tenkan,
        kijun,
        nube_a,
        nube_b,
        futura_a,
        futura_b,
        lista[hoy - MEDIA].cierre,
    )
