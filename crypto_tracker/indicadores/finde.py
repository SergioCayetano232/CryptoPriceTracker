"""/finde: si los fines de semana se mueve más o menos que entre semana."""

from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean, median

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

POR_DEFECTO = 90 * 24

EJEMPLO = "/finde bitcoin 90d"

# Con tres findes, uno movido decide por todos.
MINIMO = 4
# Hasta un 10 % de diferencia lo doy por igual.
PARECIDO = 0.1

VIERNES, SABADO = 4, 5


@dataclass(frozen=True)
class Finde:
    mueve_finde: float  # lo que se mueve un sábado o domingo, de media y sin signo
    mueve_semana: float  # lo mismo de lunes a viernes
    findes: int
    suben: int  # los que acabó el domingo por encima del viernes
    tipico: float  # lo que hace del viernes al domingo, la mediana
    ultimo: tuple[date, float]  # el sábado y lo que hizo
    desde: date

    @property
    def diferencia(self) -> float | None:
        """Lo que se mueve de más (o de menos) en finde, en %."""
        if not self.mueve_semana:
            return None
        return (self.mueve_finde / self.mueve_semana - 1) * 100

    @property
    def cuanto(self) -> str:
        """'más', 'menos' o 'igual' que entre semana."""
        # El margen de sobra es por los decimales: un 10 % justo es "igual".
        if self.diferencia is None:
            return "más" if self.mueve_finde else "igual"
        if abs(self.diferencia) <= PARECIDO * 100 + 1e-9:
            return "igual"
        return "más" if self.diferencia > 0 else "menos"


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 60d' -> ('bitcoin', 1440). Sin tramo, 90 días; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def calcular(dias: list[tuple[date, float]]) -> Finde | None:
    """dias es el cierre de cada día, sin el de hoy. None sin MINIMO findes enteros."""
    precios = {dia: p for dia, p in dias if p > 0}
    finde, semana = [], []
    for dia, precio in precios.items():
        ayer = precios.get(dia - timedelta(days=1))
        if ayer is None:
            continue
        movido = abs(precio / ayer - 1) * 100
        (finde if dia.weekday() >= SABADO else semana).append(movido)

    # Del cierre del viernes al del domingo.
    enteros = [
        (viernes + timedelta(days=1), (precios[domingo] / precio - 1) * 100)
        for viernes, precio in precios.items()
        if viernes.weekday() == VIERNES
        and (domingo := viernes + timedelta(days=2)) in precios
    ]
    if len(enteros) < MINIMO or not finde or not semana:
        return None
    cambios = [cambio for _, cambio in enteros]
    return Finde(
        mean(finde),
        mean(semana),
        len(enteros),
        sum(c > 0 for c in cambios),
        median(cambios),
        enteros[-1],
        min(precios),
    )
