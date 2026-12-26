"""/acelerador: el oscilador de /awesome menos su media de 5 días, de Bill Williams."""

from dataclasses import dataclass

from .awesome import LENTA, RAPIDA, _media
from .estocastico import Vela

SUAVE = 5
BARRAS = 10
# Con LENTA + SUAVE - 1 sale el primero; uno más para el color de hoy.
MINIMO = LENTA + SUAVE
HORAS = (MINIMO + BARRAS + 2) * 24
# Respecto al precio: por debajo, son restos de los decimales y no se mueve.
PLANO = 1e-9


@dataclass(frozen=True)
class Acelerador:
    valor: float  # en dinero
    ayer: float
    ahora: float  # el precio
    verdes: list[bool]  # las últimas barras, la de hoy al final: True si crece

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
        n = 0
        for v in reversed(self.verdes):
            if v != self.verdes[-1]:
                break
            n += 1
        return n

    @property
    def senal(self) -> str | None:
        """La entrada de Williams: dos barras del color a favor de cero, o tres
        contra él. 'sube' con verdes, 'baja' con rojas."""
        if not self.valor:
            return None
        verde = self.verdes[-1]
        a_favor = (self.valor > 0) == verde
        if self.seguidas >= (2 if a_favor else 3):
            return "sube" if verde else "baja"
        return None


def calcular(lista: list[Vela]) -> Acelerador | None:
    """None sin MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    centros = [(v.alto + v.bajo) / 2 for v in lista]
    awesome = [
        _media(centros[: i + 1], RAPIDA) - _media(centros[: i + 1], LENTA)
        for i in range(LENTA - 1, len(centros))
    ]
    margen = lista[-1].cierre * PLANO
    valores = [
        awesome[i] - _media(awesome[: i + 1], SUAVE)
        for i in range(SUAVE - 1, len(awesome))
    ]
    valores = [0.0 if abs(v) < margen else v for v in valores]
    verdes = [h > a + margen for a, h in zip(valores, valores[1:], strict=False)]
    return Acelerador(valores[-1], valores[-2], lista[-1].cierre, verdes[-BARRAS:])
