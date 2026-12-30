"""/asimetria: si los sustos de una cripto son más grandes que sus alegrías."""

from dataclasses import dataclass
from datetime import date
from statistics import mean

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

EJEMPLO = "/asimetria bitcoin 90d"

POR_DEFECTO = 90 * 24
MINIMO = 30
# Uno de cada diez días por cada lado: con solo el peor, decidiría un día.
PARTE = 10
# Hasta un 10 % de diferencia lo doy por igual.
PARECIDO = 0.1


@dataclass(frozen=True)
class Asimetria:
    susto: float  # la media de los días que más bajó, en % y negativa
    alegria: float  # la de los que más subió
    cuantos: int  # días que entran en cada lado
    contados: int
    peor: tuple[date, float]
    mejor: tuple[date, float]

    @property
    def lado(self) -> str:
        """'sustos', 'alegrias' o 'igual'."""
        # El margen de sobra es por los decimales.
        if abs(self.susto) > self.alegria * (1 + PARECIDO) + 1e-9:
            return "sustos"
        if self.alegria > abs(self.susto) * (1 + PARECIDO) + 1e-9:
            return "alegrias"
        return "igual"

    @property
    def diferencia(self) -> float | None:
        """Cuánto más grande es el lado que gana, en %. None si el otro es cero."""
        chico, grande = sorted((abs(self.susto), abs(self.alegria)))
        return (grande / chico - 1) * 100 if chico else None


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


def calcular(dias: list[tuple[date, float]]) -> Asimetria | None:
    """dias es el cierre de cada día, sin el de hoy. None sin MINIMO cambios de un
    día al siguiente o si no hay días de los dos colores."""
    cambios = [
        (dia, (precio / anterior - 1) * 100)
        for (ayer, anterior), (dia, precio) in zip(dias, dias[1:], strict=False)
        if anterior > 0 and (dia - ayer).days == 1
    ]
    if len(cambios) < MINIMO:
        return None
    cambios.sort(key=lambda c: c[1])
    n = len(cambios) // PARTE
    susto = mean(c for _, c in cambios[:n])
    alegria = mean(c for _, c in cambios[-n:])
    if susto >= 0 or alegria <= 0:
        return None
    return Asimetria(susto, alegria, n, len(cambios), cambios[0], cambios[-1])
