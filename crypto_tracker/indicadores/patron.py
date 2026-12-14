"""/patron: martillos, envolventes y dojis en las últimas velas ya cerradas."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from ..nucleo.simbolos import a_id
from .velas import Vela

EJEMPLO = "/patron bitcoin"
TAMAÑOS = {"1d": 24, "24h": 24, "4h": 4}

# Las últimas cerradas que miro. De más atrás ya no le sirve a nadie.
MIRAR = 10
# Con las de antes sé si venía subiendo o bajando: el mismo dibujo dice otra cosa.
TENDENCIA = 3

# Un cuerpo de menos de esta parte de la vela es que acabó donde empezó.
DOJI = 0.1
# Las mechas del martillo, contadas en cuerpos la larga y en parte de vela la corta.
MECHA_LARGA = 2
MECHA_CORTA = 0.15
# Una vela que se movió mucho menos que las de antes no dice nada.
CHICA = 0.5
# La apertura casi nunca clava el cierre anterior: un poco de margen.
MARGEN = 0.1


class PatronError(Exception):
    """Lo que escribiste en /patron no se entiende."""


@dataclass(frozen=True)
class Patron:
    clave: str
    vela: Vela


@dataclass(frozen=True)
class Patrones:
    lista: tuple[Patron, ...]  # el más nuevo delante
    miradas: int
    ahora: float


def interpretar(argumento: str) -> tuple[str, int]:
    """'btc 4h' -> ('bitcoin', 4). Sin tamaño, velas de un día; sin cripto, ''."""
    partes = argumento.lower().split()
    cada = 24
    if partes and partes[-1] in TAMAÑOS:
        cada = TAMAÑOS[partes.pop()]
    if len(partes) > 1:
        raise PatronError(f"Escríbelo así: {EJEMPLO} o {EJEMPLO} 4h")
    return (a_id(partes[0]) if partes else ""), cada


def horas(cada: int) -> int:
    """Lo que hay que leer: las que miro, las de antes y la que está a medias."""
    return (MIRAR + TENDENCIA + 3) * cada


def calcular(velas: list[Vela], cada: int, ahora: datetime) -> Patrones | None:
    """None si no hay ni una vela cerrada con las de antes seguidas."""
    if not velas:
        return None
    # La que está a medias puede acabar siendo cualquier cosa.
    cerradas = [v for v in velas if v.inicio + timedelta(hours=cada) <= ahora]
    encontrados, miradas = [], 0
    for i in range(len(cerradas) - 1, TENDENCIA, -1):
        if miradas == MIRAR:
            break
        tramo = cerradas[i - TENDENCIA - 1 : i + 1]
        if not _seguidas(tramo, cada):
            continue
        miradas += 1
        if clave := _cual(tramo):
            encontrados.append(Patron(clave, cerradas[i]))
    if not miradas:
        return None
    return Patrones(tuple(encontrados), miradas, velas[-1].cierre)


def de_ayer(velas: list[Vela], hoy: date) -> Patron | None:
    """El de la última vela diaria cerrada, si es la de ayer y tiene alguno."""
    cerradas = [v for v in velas if v.inicio.date() < hoy]
    if not cerradas or cerradas[-1].inicio.date() != hoy - timedelta(days=1):
        return None
    # Con fecha de pasado mañana: el día que cambia la hora, la de ayer dura 23 o
    # 25 y a medianoche podría parecer que aún no ha cerrado.
    p = calcular(cerradas, 24, cerradas[-1].inicio + timedelta(days=2))
    if p is None or not p.lista or p.lista[0].vela != cerradas[-1]:
        return None
    return p.lista[0]


def _seguidas(velas: list[Vela], cada: int) -> bool:
    # La hora de más es por el cambio de hora, que hay un día de 25.
    hueco = timedelta(hours=cada + 1)
    return all(
        b.inicio - a.inicio <= hueco for a, b in zip(velas, velas[1:], strict=False)
    )


def _cual(tramo: list[Vela]) -> str | None:
    *antes, previa, v = tramo
    antes = [*antes, previa]
    rango = v.alto - v.bajo
    normal = sum(a.alto - a.bajo for a in antes) / len(antes)
    # Con un solo precio en todo el rato no hay vela que mirar.
    if rango <= 0 or rango < normal * CHICA:
        return None
    subia = previa.cierre > antes[0].cierre
    cuerpo = abs(v.cierre - v.apertura)

    if _envuelve(previa, v) and v.sube != subia:
        return "envolvente_alza" if v.sube else "envolvente_baja"
    if cuerpo <= rango * DOJI:
        return "doji"

    arriba = v.alto - max(v.apertura, v.cierre)
    abajo = min(v.apertura, v.cierre) - v.bajo
    if abajo >= cuerpo * MECHA_LARGA and arriba <= rango * MECHA_CORTA:
        return "colgado" if subia else "martillo"
    if arriba >= cuerpo * MECHA_LARGA and abajo <= rango * MECHA_CORTA:
        return "fugaz" if subia else "martillo_invertido"
    return None


def _envuelve(previa: Vela, v: Vela) -> bool:
    """El cuerpo de v, del otro color, tapa entero el de la anterior."""
    cuerpo = abs(previa.cierre - previa.apertura)
    if not cuerpo or previa.sube == v.sube:
        return False
    margen = cuerpo * MARGEN
    if v.sube:
        return v.apertura <= previa.cierre + margen and v.cierre > previa.apertura
    return v.apertura >= previa.cierre - margen and v.cierre < previa.apertura
