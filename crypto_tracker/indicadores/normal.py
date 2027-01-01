"""/normal: si lo que se mueve hoy una cripto es raro o es lo de siempre."""

from bisect import bisect_left
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

EJEMPLO = "/normal bitcoin 90d"

POR_DEFECTO = 90 * 24
MINIMO = 30
DIA = timedelta(hours=24)
# Si el bot estuvo parado, el precio de hace 24 h puede ser de bastante antes.
MARGEN = timedelta(hours=3)


@dataclass(frozen=True)
class Normal:
    hoy: float  # lo que ha hecho en 24 h, en %
    tipico: float  # lo que se mueve la mitad de los días, sin signo
    menos: int  # días que se movió menos que hoy
    contados: int
    ultimo: tuple[date, float] | None  # el último día que se movió tanto

    @property
    def parte(self) -> float:
        """De cada 100 días, en cuántos se movió menos que hoy."""
        return self.menos / self.contados * 100

    @property
    def nivel(self) -> str:
        """'quieto', 'normal', 'movido' o 'raro'."""
        if self.parte >= 95:
            return "raro"
        if self.parte >= 80:
            return "movido"
        return "normal" if self.parte >= 20 else "quieto"


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 60d' -> ('bitcoin', 1440). Sin tramo, 90 días; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    if horas <= MINIMO * 24:
        raise PeriodoError(f"De más de {MINIMO} días, como {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def en_24h(serie: list[tuple[datetime, float]]) -> float | None:
    """Lo que ha cambiado de hace 24 h al último precio, en %."""
    if not serie:
        return None
    ultimo, ahora = serie[-1]
    cuando, antes = min(serie, key=lambda p: abs(ultimo - DIA - p[0]))
    if abs(ultimo - DIA - cuando) > MARGEN or antes <= 0:
        return None
    return (ahora / antes - 1) * 100


def calcular(hoy: float | None, dias: list[tuple[date, float]]) -> Normal | None:
    """hoy es lo de las últimas 24 h y dias, el cierre de cada día sin el de hoy.
    None si falta lo de hoy o no hay MINIMO cambios de un día al siguiente."""
    cambios = [
        (dia, (precio / anterior - 1) * 100)
        for (ayer, anterior), (dia, precio) in zip(dias, dias[1:], strict=False)
        if anterior > 0 and (dia - ayer).days == 1
    ]
    if hoy is None or len(cambios) < MINIMO:
        return None
    tamaños = sorted(abs(c) for _, c in cambios)
    n = len(tamaños)
    tipico = (tamaños[(n - 1) // 2] + tamaños[n // 2]) / 2
    # El margen es por los decimales: dos días iguales no son uno más que otro.
    menos = bisect_left(tamaños, abs(hoy) - 1e-9)
    ultimo = next((c for c in reversed(cambios) if abs(c[1]) >= abs(hoy) - 1e-9), None)
    return Normal(hoy, tipico, menos, n, ultimo)
