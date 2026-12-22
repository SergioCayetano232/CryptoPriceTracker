"""/vwap: el precio medio al que se ha negociado, contando cuánto se movió cada día."""

from dataclasses import dataclass

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id
from .obv import Dia

POR_DEFECTO = 30 * 24
EJEMPLO = "/vwap bitcoin 30d"
# Con menos días la media es la de cuatro cierres y no dice nada.
MINIMO = 7
# A menos de esto, el precio está prácticamente en su VWAP.
CERCA = 1.0


@dataclass(frozen=True)
class Vwap:
    vwap: float
    ahora: float
    dias: int  # los que tenían volumen
    caro: float  # % de lo negociado que se pagó más caro que hoy

    @property
    def diferencia(self) -> float:
        return (self.ahora / self.vwap - 1) * 100

    @property
    def lado(self) -> str:
        if self.diferencia >= CERCA:
            return "encima"
        return "debajo" if self.diferencia <= -CERCA else "en_ella"


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 90d' -> ('bitcoin', 2160). Sin tramo, 30 días; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    if horas < MINIMO * 24:
        raise PeriodoError(f"Como poco {MINIMO} días, por ejemplo {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def calcular(dias: list[Dia], ahora: float) -> Vwap | None:
    """None con menos de MINIMO días con volumen."""
    if len(dias) < MINIMO:
        return None
    total = sum(d.volumen for d in dias)
    vwap = sum(d.cierre * d.volumen for d in dias) / total
    caro = sum(d.volumen for d in dias if d.cierre > ahora) / total * 100
    return Vwap(vwap, ahora, len(dias), caro)
