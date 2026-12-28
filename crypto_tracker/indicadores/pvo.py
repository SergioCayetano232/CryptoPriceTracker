"""/pvo: el oscilador de volumen en %, el MACD hecho con lo negociado en vez de
con el precio, para ver si el volumen crece o se apaga."""

from dataclasses import dataclass

from .macd import _media
from .obv import Dia

RAPIDA = 12
LENTA = 26
SENAL = 9
# Para decir si acompaña al precio, lo que se ha movido en las dos últimas semanas.
DIAS_PRECIO = 14

MINIMO = LENTA + SENAL - 1 + 1
HORAS = 90 * 24
# Menos de un 2 % de diferencia entre las dos medias es ir igual.
PLANO = 2.0
CRUCE = 1e-9


@dataclass(frozen=True)
class Pvo:
    valor: float  # lo que va la media rápida del volumen por encima de la lenta, en %
    senal: float
    ayer: float
    ayer_senal: float
    cambio: float  # el precio en DIAS_PRECIO días, en %

    @property
    def volumen(self) -> str:
        if self.valor > PLANO:
            return "crece"
        return "se_apaga" if self.valor < -PLANO else "igual"

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy ha pasado por encima de su señal, 'baja' al revés."""
        antes = self.ayer - self.ayer_senal
        hoy = self.valor - self.senal
        if antes <= CRUCE and hoy > CRUCE:
            return "sube"
        if antes >= -CRUCE and hoy < -CRUCE:
            return "baja"
        return None


def calcular(lista: list[Dia]) -> Pvo | None:
    """None sin MINIMO días seguidos con precio y volumen. lista sale de obv.dias."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    vols = [d.volumen for d in lista]
    rapida = _media(vols, RAPIDA)
    lenta = _media(vols, LENTA)
    pvos = [
        (r / s - 1) * 100 for r, s in zip(rapida[-len(lenta) :], lenta, strict=True)
    ]
    senal = _media(pvos, SENAL)
    precio = lista[-1].cierre / lista[-1 - DIAS_PRECIO].cierre - 1
    return Pvo(pvos[-1], senal[-1], pvos[-2], senal[-2], precio * 100)
