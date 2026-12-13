"""/divergencia: si el precio marca un máximo (o un mínimo) nuevo y el RSI no."""

from dataclasses import dataclass
from datetime import date

from .rsi import serie as serie_rsi

# Un pico es el más alto de los tres días de antes y los tres de después.
LADO = 3
# Entre uno y otro: más juntos son el mismo, y más lejos ya no tienen que ver.
CERCA = 5
LEJOS = 45
# Si el último tiene más días que estos, ya es agua pasada.
VIGENTE = 14
# Menos puntos de RSI que estos no es una diferencia, es ruido.
PUNTOS = 2
# Para que quepan dos picos después de los días que gasta el RSI en arrancar.
MINIMO = 30


@dataclass(frozen=True)
class Pico:
    dia: date
    precio: float
    rsi: float


@dataclass(frozen=True)
class Par:
    """Los dos últimos máximos, o los dos últimos mínimos, del más viejo al nuevo."""

    antes: Pico
    ahora: Pico
    maximos: bool

    @property
    def diverge(self) -> bool:
        precio = self.ahora.precio - self.antes.precio
        rsi = self.ahora.rsi - self.antes.rsi
        if self.maximos:
            return precio > 0 and rsi <= -PUNTOS
        return precio < 0 and rsi >= PUNTOS


@dataclass(frozen=True)
class Divergencia:
    pares: tuple[Par, ...]  # como mucho uno de máximos y otro de mínimos
    rsi: float
    hoy: date

    @property
    def par(self) -> Par | None:
        """El que no cuadra. Si son los dos, el más reciente."""
        malos = [p for p in self.pares if p.diverge]
        return max(malos, key=lambda p: p.ahora.dia, default=None)

    @property
    def sin_cerrar(self) -> bool:
        """El pico es tan reciente que aún puede moverse."""
        return bool(self.par) and (self.hoy - self.par.ahora.dia).days < LADO


def calcular(dias: list[tuple[date, float]]) -> Divergencia | None:
    """dias es el último precio de cada día. None si no hay 30 seguidos."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    dias = dias[inicio:]
    if len(dias) < MINIMO:
        return None

    precios = dict(dias)
    puntos = [Pico(d, precios[d], rsi) for d, rsi in serie_rsi(dias, len(dias))]
    hoy = puntos[-1].dia
    pares = [_par(puntos, hoy, maximos) for maximos in (True, False)]
    return Divergencia(tuple(p for p in pares if p), puntos[-1].rsi, hoy)


def _par(puntos: list[Pico], hoy: date, maximos: bool) -> Par | None:
    picos = [p for i, p in enumerate(puntos) if _es_pico(puntos, i, maximos)]
    if not picos or (hoy - picos[-1].dia).days > VIGENTE:
        return None
    ahora = picos[-1]
    for antes in reversed(picos[:-1]):
        if CERCA <= (ahora.dia - antes.dia).days <= LEJOS:
            return Par(antes, ahora, maximos)
    return None


def _es_pico(puntos: list[Pico], i: int, maximos: bool) -> bool:
    # Por delante sí pueden faltar días, si no el de ayer no saldría nunca.
    if i < LADO:
        return False
    signo = 1 if maximos else -1
    yo = puntos[i].precio * signo
    antes = [p.precio * signo for p in puntos[i - LADO : i]]
    despues = [p.precio * signo for p in puntos[i + 1 : i + 1 + LADO]]
    # En un tramo plano, solo el primero: si no, todos serían picos.
    return yo > max(antes) and yo >= max(despues, default=yo)
