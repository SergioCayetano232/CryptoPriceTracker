"""/qstick: el Qstick de Chande, si mandan las velas verdes o las rojas."""

from dataclasses import dataclass

from .velas import Vela

PERIODO = 14
# Por debajo de esto, en % al día, ni unas ni otras mandan.
EMPATE = 0.1
# Uno más para saber cómo estaba ayer.
MINIMO = PERIODO + 1
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Qstick:
    valor: float  # lo que va de la apertura al cierre de media, en % del día
    ayer: float
    verdes: int  # de los PERIODO días
    rojas: int

    @property
    def manda(self) -> str:
        if abs(self.valor) < EMPATE:
            return "nadie"
        return "verdes" if self.valor > 0 else "rojas"

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy ha pasado de negativo a positivo, 'baja' al revés."""
        if self.ayer <= 0 < self.valor:
            return "sube"
        if self.ayer >= 0 > self.valor:
            return "baja"
        return None


def _cuerpo(v: Vela) -> float:
    return (v.cierre / v.apertura - 1) * 100


def calcular(lista: list[Vela]) -> Qstick | None:
    """lista son velas de un día (velas.agrupar con 24). None sin MINIMO días
    seguidos."""
    inicio = len(lista) - 1
    while (
        inicio > 0
        and (lista[inicio].inicio.date() - lista[inicio - 1].inicio.date()).days == 1
    ):
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    cuerpos = [_cuerpo(v) for v in lista]
    hoy, ayer = cuerpos[-PERIODO:], cuerpos[-PERIODO - 1 : -1]
    return Qstick(
        sum(hoy) / PERIODO,
        sum(ayer) / PERIODO,
        sum(1 for c in hoy if c > 0),
        sum(1 for c in hoy if c < 0),
    )
