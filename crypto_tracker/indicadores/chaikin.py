"""/chaikin: si entra o sale dinero, por dónde cierra cada día dentro de su rango."""

from dataclasses import dataclass

from .mfi import Dia

PERIODO = 20
MINIMO = PERIODO
HORAS = (PERIODO + 2) * 24
# Entre -0,05 y 0,05 no se inclina: es lo que usa casi todo el mundo.
NEUTRO = 0.05


@dataclass(frozen=True)
class Chaikin:
    valor: float  # de -1 (todo cierra en el mínimo) a 1 (todo en el máximo)
    entra: int  # días que cerraron en la mitad de arriba de su rango
    sale: int

    @property
    def lado(self) -> str:
        if self.valor >= NEUTRO:
            return "entra"
        return "sale" if self.valor <= -NEUTRO else "igual"


def _peso(d: Dia) -> float:
    """De -1 a 1: dónde cierra dentro de lo que se movió ese día."""
    # Un día sin recorrido no dice hacia dónde fue: no cuenta.
    if d.alto == d.bajo:
        return 0.0
    return ((d.cierre - d.bajo) - (d.alto - d.cierre)) / (d.alto - d.bajo)


def calcular(lista: list[Dia]) -> Chaikin | None:
    """None sin MINIMO días seguidos con precio y volumen, o con uno solo al día."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    tramo = lista[inicio:][-PERIODO:]
    if len(tramo) < MINIMO or all(d.alto == d.bajo for d in tramo):
        return None
    volumen = sum(d.volumen for d in tramo)
    valor = sum(_peso(d) * d.volumen for d in tramo) / volumen
    pesos = [_peso(d) for d in tramo]
    return Chaikin(valor, sum(p > 0 for p in pesos), sum(p < 0 for p in pesos))
