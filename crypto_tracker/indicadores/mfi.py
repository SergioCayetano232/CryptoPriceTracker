"""/mfi: el índice de flujo de dinero, un RSI que cuenta también el volumen."""

from dataclasses import dataclass
from datetime import date, datetime

from .estocastico import velas

PERIODO = 14
SOBRECOMPRA = 80
SOBREVENTA = 20
# Uno para comparar el primero con el de antes y otro para saber cómo estaba ayer.
MINIMO = PERIODO + 2
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Dia:
    dia: date
    alto: float
    bajo: float
    cierre: float
    volumen: float

    @property
    def tipico(self) -> float:
        return (self.alto + self.bajo + self.cierre) / 3


@dataclass(frozen=True)
class Mfi:
    valor: float  # también es el % del dinero de los 14 días que fue en días de subida
    ayer: float

    @property
    def zona(self) -> str:
        if self.valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if self.valor <= SOBREVENTA else "media"

    @property
    def sale(self) -> str | None:
        """'de_baja' si ayer estaba en sobreventa y hoy no; 'de_alta' al revés."""
        if self.ayer <= SOBREVENTA < self.valor:
            return "de_baja"
        if self.ayer >= SOBRECOMPRA > self.valor:
            return "de_alta"
        return None


def dias(
    serie: list[tuple[datetime, float]], volumenes: list[tuple[datetime, float]]
) -> list[Dia]:
    """Las velas de cada día con su volumen. Los días sin volumen no salen."""
    vols: dict[date, float] = {}
    for cuando, v in volumenes:
        if v > 0:
            vols[cuando.astimezone().date()] = v
    return [
        Dia(v.dia, v.alto, v.bajo, v.cierre, vols[v.dia])
        for v in velas(serie)
        if v.dia in vols
    ]


def _indice(tramo: list[Dia]) -> float:
    """El MFI de tramo[1:], comparando cada día con el de antes."""
    arriba = abajo = 0.0
    for antes, d in zip(tramo, tramo[1:], strict=False):
        dinero = d.tipico * d.volumen
        if d.tipico > antes.tipico:
            arriba += dinero
        elif d.tipico < antes.tipico:
            abajo += dinero
    total = arriba + abajo
    # Sin moverse en dos semanas, ni compra ni venta: en medio.
    if not total:
        return 50.0
    # Es el 100 - 100 / (1 + arriba / abajo) de siempre, sin dividir por cero.
    return arriba / total * 100


def calcular(lista: list[Dia]) -> Mfi | None:
    """None sin MINIMO días seguidos con precio y volumen."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    return Mfi(_indice(lista[-PERIODO - 1 :]), _indice(lista[-PERIODO - 2 : -1]))
