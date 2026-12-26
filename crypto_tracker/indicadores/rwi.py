"""/rwi: el índice de paseo aleatorio de Poulos, si lo que se ha movido es más de
lo que daría el azar."""

import math
from dataclasses import dataclass

from .atr import _rango
from .estocastico import Vela

# Mira de 2 a PERIODO días atrás y se queda con el que más se aleja del azar.
PERIODO = 14
# El cierre de antes del primer día y uno más para saber cómo estaba ayer.
MINIMO = PERIODO + 2
HORAS = (MINIMO + 2) * 24
# Lo que se aleja un paseo al azar en n días es el paso por raíz de n: por encima
# de 1, se ha movido más que eso.
UMBRAL = 1.0


@dataclass(frozen=True)
class Rwi:
    arriba: float
    abajo: float
    arriba_ayer: float
    abajo_ayer: float
    dias: int  # los días atrás que dan el de hoy del lado que gana

    @property
    def lectura(self) -> str:
        return _lectura(self.arriba, self.abajo)

    @property
    def cambio(self) -> str | None:
        """Lo de hoy, si ayer no lo era; None si sigue igual."""
        antes = _lectura(self.arriba_ayer, self.abajo_ayer)
        return self.lectura if self.lectura != antes else None


def _lectura(arriba: float, abajo: float) -> str:
    if max(arriba, abajo) <= UMBRAL:
        return "azar"
    return "sube" if arriba >= abajo else "baja"


def _del_dia(lista: list[Vela], t: int) -> tuple[float, float, int, int]:
    """(arriba, abajo, días del de arriba, días del de abajo) del día t."""
    arriba = abajo = 0.0
    dias_arriba = dias_abajo = 2
    for n in range(2, PERIODO + 1):
        rangos = [
            _rango(lista[i], lista[i - 1].cierre) for i in range(t - n + 1, t + 1)
        ]
        paso = sum(rangos) / n * math.sqrt(n)
        # Sin moverse nada no hay nada que medir.
        if not paso:
            continue
        sube = (lista[t].alto - lista[t - n].bajo) / paso
        baja = (lista[t - n].alto - lista[t].bajo) / paso
        if sube > arriba:
            arriba, dias_arriba = sube, n
        if baja > abajo:
            abajo, dias_abajo = baja, n
    return arriba, abajo, dias_arriba, dias_abajo


def calcular(lista: list[Vela]) -> Rwi | None:
    """None sin MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    arriba, abajo, dias_arriba, dias_abajo = _del_dia(lista, len(lista) - 1)
    arriba_ayer, abajo_ayer, _, _ = _del_dia(lista, len(lista) - 2)
    return Rwi(
        arriba,
        abajo,
        arriba_ayer,
        abajo_ayer,
        dias_arriba if arriba >= abajo else dias_abajo,
    )
