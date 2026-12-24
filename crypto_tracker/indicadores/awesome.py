"""/awesome: el oscilador de Bill Williams, la media de 5 días del centro de
cada vela menos la de 34."""

from dataclasses import dataclass

from .estocastico import Vela

RAPIDA = 5
LENTA = 34
# Las barras que se pintan en el mensaje.
BARRAS = 10
# Uno más para saber de qué color es la barra de hoy.
MINIMO = LENTA + 1
HORAS = (LENTA + BARRAS + 2) * 24


@dataclass(frozen=True)
class Awesome:
    valor: float  # en dinero
    ayer: float
    ahora: float  # el precio, para darlo también en %
    verdes: list[bool]  # las últimas barras, la de hoy al final: True si sube

    @property
    def pct(self) -> float:
        return self.valor / self.ahora * 100

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado el cero; None si no."""
        if (self.ayer > 0) == (self.valor > 0):
            return None
        return "sube" if self.valor > 0 else "baja"

    @property
    def seguidas(self) -> int:
        """Cuántas barras lleva del mismo color que la de hoy."""
        n = 0
        for v in reversed(self.verdes):
            if v != self.verdes[-1]:
                break
            n += 1
        return n


def _media(valores: list[float], n: int) -> float:
    return sum(valores[-n:]) / n


def calcular(lista: list[Vela]) -> Awesome | None:
    """None sin MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    centros = [(v.alto + v.bajo) / 2 for v in lista]
    valores = [
        _media(centros[: i + 1], RAPIDA) - _media(centros[: i + 1], LENTA)
        for i in range(LENTA - 1, len(centros))
    ]
    verdes = [h > a for a, h in zip(valores, valores[1:], strict=False)]
    return Awesome(valores[-1], valores[-2], lista[-1].cierre, verdes[-BARRAS:])
