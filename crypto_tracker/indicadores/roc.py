"""/roc: lo que se ha movido en unos días y si va más rápido o más lento que antes."""

from dataclasses import dataclass

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id
from .estocastico import Vela

POR_DEFECTO = 14
EJEMPLO = "/roc bitcoin 14d"
MINIMO = 3
MAXIMO = 180
# Menos de un punto de diferencia es ir al mismo ritmo.
IGUAL = 1.0


@dataclass(frozen=True)
class Roc:
    dias: int
    ahora: float  # % en los últimos dias
    antes: float  # % en los dias de antes de esos
    linea: list[float]  # el de cada día del último tramo, para la gráfica

    @property
    def ritmo(self) -> str:
        """acelera, frena, igual o gira, mirando hacia donde va ahora."""
        if abs(self.ahora - self.antes) < IGUAL:
            return "igual"
        if (self.ahora >= 0) != (self.antes >= 0):
            return "gira"
        # Bajando, acelerar es bajar más: va al revés que subiendo.
        mas = self.ahora > self.antes if self.ahora >= 0 else self.ahora < self.antes
        return "acelera" if mas else "frena"


def interpretar(argumento: str) -> tuple[str, int]:
    """'bitcoin 30d' -> ('bitcoin', 30). Sin tramo, 14 días; sin cripto, ''."""
    partes = argumento.split()
    dias = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        dias = round(leer(partes.pop()) / 24)
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    if not MINIMO <= dias <= MAXIMO:
        raise PeriodoError(f"De {MINIMO} a {MAXIMO} días, por ejemplo {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), dias


def horas(dias: int) -> float:
    """Lo que hay que pedir: dos tramos, uno más para empezar y otro de margen."""
    return (2 * dias + 2) * 24


def calcular(lista: list[Vela], dias: int) -> Roc | None:
    """None sin 2 * dias + 1 días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    cierres = [v.cierre for v in lista[inicio:]][-(2 * dias + 1) :]
    if len(cierres) < 2 * dias + 1:
        return None

    def cambio(i: int) -> float:
        return (cierres[i] / cierres[i - dias] - 1) * 100

    ultimo = len(cierres) - 1
    linea = [cambio(i) for i in range(dias, ultimo + 1)]
    return Roc(dias, cambio(ultimo), cambio(ultimo - dias), linea)
