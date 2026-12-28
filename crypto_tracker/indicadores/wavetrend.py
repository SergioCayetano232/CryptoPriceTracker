"""/wavetrend: el WaveTrend de LazyBear, un oscilador con dos líneas que se cruzan,
con las señales buenas cuando se cruzan lejos del cero."""

from dataclasses import dataclass

from .estocastico import Vela
from .macd import _media

CANAL = 10
MEDIA = 21
SENAL = 4
# Los de TradingView: a partir de 60 se ha ido lejos, y un cruce más allá de 53
# ya cuenta como señal.
SOBRECOMPRA = 60
SOBREVENTA = -60
SENAL_ARRIBA = 53
SENAL_ABAJO = -53

# Tres medias una detrás de otra y la de 4 de la señal, y uno más para ayer.
MINIMO = 2 * CANAL + MEDIA + SENAL - 3 + 1
HORAS = 90 * 24
# Con las dos líneas pegadas, que no salga un cruce por los decimales.
PLANO = 1e-9


@dataclass(frozen=True)
class WaveTrend:
    valor: float  # la rápida
    senal: float  # su media de 4
    ayer: float
    ayer_senal: float
    ahora: float

    @property
    def zona(self) -> str:
        if self.valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if self.valor <= SOBREVENTA else "media"

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy la rápida ha pasado por encima de la señal, 'baja' al revés."""
        antes = self.ayer - self.ayer_senal
        hoy = self.valor - self.senal
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None

    @property
    def aviso(self) -> str | None:
        """'compra' o 'venta' si el cruce de hoy es de los que cuentan."""
        if self.cruce == "sube" and self.valor <= SENAL_ABAJO:
            return "compra"
        if self.cruce == "baja" and self.valor >= SENAL_ARRIBA:
            return "venta"
        return None


def calcular(lista: list[Vela]) -> WaveTrend | None:
    """None sin MINIMO días seguidos con precio. lista sale de estocastico.velas."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    tipicos = [(v.alto + v.bajo + v.cierre) / 3 for v in lista]
    esa = _media(tipicos, CANAL)
    tipicos = tipicos[-len(esa) :]
    d = _media([abs(t - e) for t, e in zip(tipicos, esa, strict=True)], CANAL)
    ci = [
        # Sin moverse nada, ni se separa: cero.
        (t - e) / (0.015 * x) if x else 0.0
        for t, e, x in zip(tipicos[-len(d) :], esa[-len(d) :], d, strict=True)
    ]
    rapida = _media(ci, MEDIA)
    senal = [
        sum(rapida[i - SENAL + 1 : i + 1]) / SENAL
        for i in range(SENAL - 1, len(rapida))
    ]
    return WaveTrend(rapida[-1], senal[-1], rapida[-2], senal[-2], lista[-1].cierre)
