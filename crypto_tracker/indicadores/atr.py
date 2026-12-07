"""/atr: cuánto se mueve de verdad al día, para poner el stop donde tenga sentido."""

from dataclasses import dataclass

from .estocastico import Vela

# El de Wilder, que es el que usan todas las webs.
PERIODO = 14
# Más cerca de 1,5 veces salta con el meneo de un día normal.
VECES = (1.5, 2.0, 3.0)
HORAS = 60 * 24


@dataclass(frozen=True)
class Atr:
    atr: float
    ahora: float
    antes: float | None  # el de hace PERIODO días, si hay con qué
    dias: int

    @property
    def porcentaje(self) -> float:
        return self.atr / self.ahora * 100

    def stop(self, veces: float) -> float:
        return self.ahora - veces * self.atr

    @property
    def cambio(self) -> float | None:
        if not self.antes:
            return None
        return (self.atr / self.antes - 1) * 100


def _rango(vela: Vela, cierre_antes: float) -> float:
    # Con el cierre de ayer, para que cuente también el salto entre días.
    return max(
        vela.alto - vela.bajo,
        abs(vela.alto - cierre_antes),
        abs(vela.bajo - cierre_antes),
    )


def calcular(lista: list[Vela]) -> Atr | None:
    """None si no hay PERIODO + 1 días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < PERIODO + 1:
        return None

    rangos = [_rango(v, a.cierre) for a, v in zip(lista, lista[1:], strict=False)]
    atr = sum(rangos[:PERIODO]) / PERIODO
    serie = [atr]
    for r in rangos[PERIODO:]:
        atr = (atr * (PERIODO - 1) + r) / PERIODO
        serie.append(atr)
    antes = serie[-1 - PERIODO] if len(serie) > PERIODO else None
    return Atr(serie[-1], lista[-1].cierre, antes, len(lista))
