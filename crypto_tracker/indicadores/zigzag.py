"""/zigzag: los giros de verdad del precio, los que pasan de un tanto por ciento,
sin hacer caso de los tirones pequeños."""

from dataclasses import dataclass
from datetime import date

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

POR_DEFECTO = 90 * 24
UMBRAL = 5.0
EJEMPLO = "/zigzag bitcoin 90d 5%"
# Por debajo de un 1 % es contar cada día; por encima de un 50 % no gira nunca.
MINIMO_UMBRAL, MAXIMO_UMBRAL = 1.0, 50.0
MINIMO = 10


@dataclass(frozen=True)
class Giro:
    dia: date
    precio: float
    tipo: str  # "techo" o "suelo"


@dataclass(frozen=True)
class Tramo:
    desde: Giro
    hasta: Giro

    @property
    def pct(self) -> float:
        return (self.hasta.precio / self.desde.precio - 1) * 100

    @property
    def dias(self) -> int:
        return (self.hasta.dia - self.desde.dia).days


@dataclass(frozen=True)
class ZigZag:
    giros: list[Giro]  # los confirmados, del más viejo al más nuevo
    extremo: Giro  # el último techo o suelo, que aún puede moverse
    ahora: float
    hoy: date
    umbral: float
    desde: date
    dias: list[tuple[date, float]]

    @property
    def tramos(self) -> list[Tramo]:
        puntos = self.giros + [self.extremo]
        return [Tramo(a, b) for a, b in zip(puntos, puntos[1:], strict=False)]

    def media(self, sube: bool) -> tuple[float, float] | None:
        """El % y los días de media de las subidas (o las bajadas). None sin ninguna."""
        lista = [t for t in self.tramos if (t.pct > 0) == sube]
        if not lista:
            return None
        return (
            sum(t.pct for t in lista) / len(lista),
            sum(t.dias for t in lista) / len(lista),
        )

    @property
    def desde_extremo(self) -> float:
        """Lo que se ha movido desde el último techo o suelo, en %."""
        return (self.ahora / self.extremo.precio - 1) * 100

    @property
    def para_girar(self) -> float:
        """El precio que daría por bueno el último extremo y empezaría otro tramo."""
        if self.extremo.tipo == "techo":
            return self.extremo.precio * (1 - self.umbral / 100)
        return self.extremo.precio * (1 + self.umbral / 100)


def interpretar(argumento: str) -> tuple[str, float, float]:
    """'bitcoin 90d 5%' -> ('bitcoin', 2160, 5). Sin cripto, ''."""
    partes = argumento.split()
    horas, umbral = POR_DEFECTO, UMBRAL
    for parte in list(partes):
        if parte.endswith("%"):
            try:
                umbral = float(parte[:-1].replace(",", "."))
            except ValueError:
                raise PeriodoError(f"Escríbelo así: {EJEMPLO}") from None
            partes.remove(parte)
        elif es_tramo(parte):
            horas = leer(parte)
            partes.remove(parte)
    if not MINIMO_UMBRAL <= umbral <= MAXIMO_UMBRAL:
        raise PeriodoError("El giro, entre un 1 % y un 50 %. Por ejemplo: 5%")
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas, umbral


def calcular(dias: list[tuple[date, float]], umbral: float = UMBRAL) -> ZigZag | None:
    """dias sale de por_dias. None con menos de MINIMO días o si no gira nunca."""
    dias = [(d, p) for d, p in dias if p > 0]
    if len(dias) < MINIMO:
        return None
    u = umbral / 100
    giros: list[Giro] = []
    alto = bajo = 0  # hasta el primer giro no se sabe si empieza en techo o en suelo
    sube: bool | None = None
    for i, (_, p) in enumerate(dias):
        if sube is None:
            if p > dias[alto][1]:
                alto = i
            if p < dias[bajo][1]:
                bajo = i
            if p >= dias[bajo][1] * (1 + u) and bajo < i:
                giros.append(Giro(*dias[bajo], "suelo"))
                sube, alto = True, i
            elif p <= dias[alto][1] * (1 - u) and alto < i:
                giros.append(Giro(*dias[alto], "techo"))
                sube, bajo = False, i
        elif sube:
            if p > dias[alto][1]:
                alto = i
            elif p <= dias[alto][1] * (1 - u):
                giros.append(Giro(*dias[alto], "techo"))
                sube, bajo = False, i
        elif p < dias[bajo][1]:
            bajo = i
        elif p >= dias[bajo][1] * (1 + u):
            giros.append(Giro(*dias[bajo], "suelo"))
            sube, alto = True, i
    if sube is None:
        return None
    extremo = Giro(*dias[alto], "techo") if sube else Giro(*dias[bajo], "suelo")
    return ZigZag(giros, extremo, dias[-1][1], dias[-1][0], umbral, dias[0][0], dias)
