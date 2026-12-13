"""/media: las medias de los últimos días y si el precio está por encima."""

from bisect import bisect_left
from datetime import date, datetime, timedelta

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id

# Las de siempre: la semana, el mes y el trimestre.
VENTANAS = (7, 30, 90)

EJEMPLO = "/media bitcoin 30d"

# Las de /historico btc 30d medias: la de 90 ahí casi no se mueve.
EN_GRAFICA = (7, 30)
PALABRAS = {"medias", "media"}

# Con algún día suelto sin datos la media sigue valiendo; con media ventana vacía, no.
COBERTURA = 0.8


def interpretar(argumento: str) -> tuple[str, tuple[int, ...]]:
    """'bitcoin 30d' -> ('bitcoin', (30,)). Sin tramo, las tres; sin cripto, ''."""
    partes = argumento.split()
    ventanas = VENTANAS
    if partes and es_tramo(partes[-1]):
        dias = leer(partes.pop()) / 24
        if dias < 2 or dias != int(dias):
            raise PeriodoError("Tiene que ser en días, de 2 en adelante: 7d, 30d...")
        ventanas = (int(dias),)
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), ventanas


def calcular(dias: list[tuple[date, float]], ventana: int) -> float | None:
    """La media del último precio de cada día. None si faltan muchos días."""
    if not dias:
        return None
    desde = dias[-1][0] - timedelta(days=ventana - 1)
    dentro = [p for dia, p in dias if dia >= desde]
    if len(dentro) < ventana * COBERTURA:
        return None
    return sum(dentro) / len(dentro)


def pedidas(argumento: str) -> tuple[bool, str]:
    """'btc 7d medias' -> (True, 'btc 7d'). Da igual dónde vaya la palabra."""
    partes = argumento.split()
    resto = [p for p in partes if p.lower() not in PALABRAS]
    return len(resto) < len(partes), " ".join(resto)


def linea(
    serie: list[tuple[datetime, float]], ventana: int, momentos: list[datetime]
) -> list[float | None]:
    """Lo que valía la media en cada momento, para dibujarla encima del precio.

    serie tiene que empezar antes que los momentos. None donde faltan días.
    """
    if not momentos:
        return []
    cierres = {cuando.astimezone().date(): (cuando, p) for cuando, p in serie}
    dias = [(dia, p) for dia, (_, p) in cierres.items()]
    # Un punto al final de cada día, y entre uno y otro en línea recta.
    desde = (momentos[0] - timedelta(days=2)).astimezone().date()
    puntos = [
        (cierres[dia][0], valor)
        for i, (dia, _) in enumerate(dias)
        if dia >= desde and (valor := calcular(dias[: i + 1], ventana)) is not None
    ]
    return [_entre(puntos, m) for m in momentos]


def _entre(puntos: list[tuple[datetime, float]], cuando: datetime) -> float | None:
    i = bisect_left(puntos, cuando, key=lambda p: p[0])
    if i == len(puntos):
        return None
    despues, valor = puntos[i]
    if despues == cuando:
        return valor
    if i == 0:
        return None
    antes, previo = puntos[i - 1]
    return previo + (valor - previo) * ((cuando - antes) / (despues - antes))


def lado_de_todas(ahora: float, medias: dict[int, float | None]) -> bool | None:
    """True si está por encima de todas, False si por debajo. None si está entre
    unas y otras, o si hay menos de dos: con una ya lo dice su línea."""
    validas = [m for m in medias.values() if m is not None]
    if len(validas) < 2:
        return None
    if all(ahora > m for m in validas):
        return True
    if all(ahora < m for m in validas):
        return False
    return None
