"""/bop: el balance de poder de Livshin, quién gana cada día entre compradores y
vendedores."""

from dataclasses import dataclass

from .velas import Vela

PERIODO = 14
# Uno más para saber cómo estaba la media ayer.
MINIMO = PERIODO + 1
HORAS = (MINIMO + 2) * 24
PLANO = 1e-9
# Cerca de cero no manda nadie: con +0,02 puede haber ganado menos días que el otro.
EMPATE = 0.05


def _lado(media: float) -> str:
    if media > EMPATE:
        return "compradores"
    if media < -EMPATE:
        return "vendedores"
    return "empate"


@dataclass(frozen=True)
class Bop:
    hoy: float  # el de hoy solo, de -1 a 1
    media: float
    ayer: float  # la media de ayer
    compradores: int  # días del tramo que cierran por encima de donde abren
    vendedores: int

    @property
    def lado(self) -> str:
        return _lado(self.media)

    @property
    def cruce(self) -> str | None:
        """Quién ha pasado hoy a mandar; None si los mismos que ayer o nadie."""
        if self.lado == "empate" or self.lado == _lado(self.ayer):
            return None
        return self.lado


def _del_dia(v: Vela) -> float:
    # Un día sin moverse no es de nadie.
    if v.alto - v.bajo <= v.cierre * PLANO:
        return 0.0
    return (v.cierre - v.apertura) / (v.alto - v.bajo)


def calcular(lista: list[Vela]) -> Bop | None:
    """lista son velas de un día (velas.agrupar con 24). None sin MINIMO días
    seguidos o si no se ha movido nada."""
    inicio = len(lista) - 1
    while (
        inicio > 0
        and (lista[inicio].inicio.date() - lista[inicio - 1].inicio.date()).days == 1
    ):
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    dias = [_del_dia(v) for v in lista]
    tramo = dias[-PERIODO:]
    # Con un solo precio al día no hay recorrido: saldría siempre cero.
    if not any(tramo):
        return None
    return Bop(
        dias[-1],
        sum(tramo) / PERIODO,
        sum(dias[-PERIODO - 1 : -1]) / PERIODO,
        sum(d > PLANO for d in tramo),
        sum(d < -PLANO for d in tramo),
    )
