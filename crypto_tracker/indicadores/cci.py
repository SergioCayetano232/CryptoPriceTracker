"""/cci: lo lejos que está el precio de su media, contado en días normales."""

from dataclasses import dataclass
from statistics import mean

from .estocastico import Vela

# El de Donald Lambert: 20 días y la constante de 0,015, que deja casi todo
# entre -100 y +100.
PERIODO = 20
CONSTANTE = 0.015
FUERTE = 100
EXTREMO = 200

HORAS = 60 * 24
# Uno más, para saber de dónde venía ayer.
MINIMO = PERIODO + 1


@dataclass(frozen=True)
class Cci:
    valor: float
    ayer: float
    media: float  # la del precio típico de 20 días
    ahora: float

    @property
    def zona(self) -> str:
        """'extremo_alto', 'alto', 'medio', 'bajo' o 'extremo_bajo'."""
        if self.valor >= EXTREMO:
            return "extremo_alto"
        if self.valor >= FUERTE:
            return "alto"
        if self.valor <= -EXTREMO:
            return "extremo_bajo"
        return "bajo" if self.valor <= -FUERTE else "medio"

    @property
    def cruza(self) -> str | None:
        """Si hoy ha pasado de +100 o de -100, y hacia dónde."""
        if self.ayer < FUERTE <= self.valor:
            return "entra_alto"
        if self.ayer > -FUERTE >= self.valor:
            return "entra_bajo"
        if self.ayer >= FUERTE > self.valor:
            return "sale_alto"
        if self.ayer <= -FUERTE < self.valor:
            return "sale_bajo"
        return None


def _tipico(v: Vela) -> float:
    return (v.alto + v.bajo + v.cierre) / 3


def _cci(tramo: list[Vela]) -> tuple[float, float]:
    tipicos = [_tipico(v) for v in tramo]
    media = mean(tipicos)
    desvio = mean(abs(t - media) for t in tipicos)
    # Sin moverse nada en veinte días, está justo en su media.
    if desvio == 0:
        return 0.0, media
    return (tipicos[-1] - media) / (CONSTANTE * desvio), media


def calcular(lista: list[Vela]) -> Cci | None:
    """None sin MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    valor, media = _cci(lista[-PERIODO:])
    ayer, _ = _cci(lista[-PERIODO - 1 : -1])
    return Cci(valor, ayer, media, lista[-1].cierre)
