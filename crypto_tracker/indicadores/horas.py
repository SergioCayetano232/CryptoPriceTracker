"""/horas: a qué hora del día suele estar más barata y a cuál más cara."""

from dataclasses import dataclass
from datetime import date, datetime

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

POR_DEFECTO = 30 * 24

EJEMPLO = "/horas bitcoin 30d"

# Un día con huecos de horas tiraría la media hacia las que sí tiene.
MINIMO_HORAS = 20


@dataclass(frozen=True)
class Horas:
    medias: dict[int, float]  # hora -> % sobre la media de su día
    dias: int

    @property
    def barata(self) -> int:
        return min(self.medias, key=self.medias.__getitem__)

    @property
    def cara(self) -> int:
        return max(self.medias, key=self.medias.__getitem__)

    @property
    def ahorro(self) -> float:
        """Cuánto más barato sale de media comprar a la barata que a la cara, en %."""
        barata, cara = self.medias[self.barata], self.medias[self.cara]
        return (1 - (1 + barata / 100) / (1 + cara / 100)) * 100


@dataclass(frozen=True)
class Mapa:
    # (día de la semana, 0 el lunes; hora) -> % sobre la media de su día
    celdas: dict[tuple[int, int], float]
    dias: int

    @property
    def barata(self) -> tuple[int, int]:
        return min(self.celdas, key=self.celdas.__getitem__)

    @property
    def cara(self) -> tuple[int, int]:
        return max(self.celdas, key=self.celdas.__getitem__)

    @property
    def tope(self) -> float:
        """Lo más lejos de su día que se va una celda, para la escala de color."""
        return max(abs(v) for v in self.celdas.values())


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 7d' -> ('bitcoin', 168). Sin tramo, 30 días; sin cripto, ''."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), horas


def _sobre_su_dia(
    serie: list[tuple[datetime, float]],
) -> list[tuple[date, dict[int, float]]]:
    """Cada día entero con el % de cada hora sobre la media de ese día."""
    por_dia: dict[date, dict[int, list[float]]] = {}
    for cuando, precio in serie:
        local = cuando.astimezone()
        por_dia.setdefault(local.date(), {}).setdefault(local.hour, []).append(precio)

    # Comparo cada hora con la media de su día: si no, en una subida las
    # últimas horas del tramo saldrían siempre las más caras.
    salen = []
    for dia, horas in por_dia.items():
        if len(horas) < MINIMO_HORAS:
            continue
        precios = {h: sum(p) / len(p) for h, p in horas.items()}
        media = sum(precios.values()) / len(precios)
        if media <= 0:
            continue
        salen.append((dia, {h: (p / media - 1) * 100 for h, p in precios.items()}))
    return salen


def calcular(serie: list[tuple[datetime, float]]) -> Horas | None:
    """None si no hay ni un día con casi todas sus horas."""
    dias = _sobre_su_dia(serie)
    if not dias:
        return None
    sumas: dict[int, list[float]] = {}
    for _, horas in dias:
        for h, v in horas.items():
            sumas.setdefault(h, []).append(v)
    return Horas({h: sum(v) / len(v) for h, v in sorted(sumas.items())}, len(dias))


# Con menos, cada día de la semana sale de una o dos semanas: es puro azar.
MINIMO_MAPA = 21


def mapa(serie: list[tuple[datetime, float]]) -> Mapa | None:
    """Como calcular, pero cada hora de cada día de la semana por separado.

    None sin MINIMO_MAPA días enteros."""
    dias = _sobre_su_dia(serie)
    if len(dias) < MINIMO_MAPA:
        return None
    sumas: dict[tuple[int, int], list[float]] = {}
    for dia, horas in dias:
        for h, v in horas.items():
            sumas.setdefault((dia.weekday(), h), []).append(v)
    celdas = {k: sum(v) / len(v) for k, v in sorted(sumas.items())}
    return Mapa(celdas, len(dias))
