"""/encima: cuántos días ha cerrado una cripto por encima de un precio."""

from dataclasses import dataclass
from datetime import date, timedelta

from ..avisos.puntuales import numero
from ..nucleo.periodo import MAXIMO, es_tramo, leer
from ..nucleo.simbolos import a_id

EJEMPLO = "/encima bitcoin 60000"


class EncimaError(Exception):
    """Lo que escribiste en /encima no se entiende."""


@dataclass(frozen=True)
class Racha:
    desde: date
    hasta: date

    @property
    def dias(self) -> int:
        return (self.hasta - self.desde).days + 1


@dataclass(frozen=True)
class Encima:
    objetivo: float
    encima: int  # cierres por encima o justo en el precio
    contados: int
    desde: date
    larga: Racha | None  # la racha más larga por encima
    ahora: Racha  # la de ahora, del lado en que esté
    arriba: bool  # si el último cierre está por encima

    @property
    def parte(self) -> float:
        return self.encima / self.contados * 100


def interpretar(argumento: str) -> tuple[str, float, float]:
    """'bitcoin 60k 90d' -> ('bitcoin', 60000.0, 2160). Sin tramo, todo lo guardado."""
    partes = [p for p in argumento.lower().split() if p not in {"€", "$", "£", "a"}]
    horas = MAXIMO
    # El precio también parece un tramo: solo lo es si va en tercer lugar.
    if len(partes) == 3 and es_tramo(partes[2]):
        horas = leer(partes.pop())
    if len(partes) != 2:
        raise EncimaError(f"Escríbelo así: {EJEMPLO}")
    precio = numero(partes[1])
    if precio is None or precio <= 0:
        raise EncimaError(f"'{partes[1]}' no es un precio. Ej: {EJEMPLO}")
    return a_id(partes[0]), precio, horas


def _rachas(dias: list[tuple[date, bool]]) -> list[tuple[bool, Racha]]:
    """Los días seguidos de cada lado. Un hueco sin precio también la corta."""
    rachas: list[tuple[bool, Racha]] = []
    for dia, arriba in dias:
        if rachas:
            lado, r = rachas[-1]
            if lado == arriba and dia - r.hasta == timedelta(days=1):
                rachas[-1] = (lado, Racha(r.desde, dia))
                continue
        rachas.append((arriba, Racha(dia, dia)))
    return rachas


def calcular(dias: list[tuple[date, float]], objetivo: float) -> Encima | None:
    """dias es el cierre de cada día, sin el de hoy. None si no hay ninguno."""
    if not dias:
        return None
    rachas = _rachas([(dia, precio >= objetivo) for dia, precio in dias])
    arriba = [r for lado, r in rachas if lado]
    return Encima(
        objetivo=objetivo,
        encima=sum(precio >= objetivo for _, precio in dias),
        contados=len(dias),
        desde=dias[0][0],
        # Con empate, la última, que es la que te suena.
        larga=max(arriba, key=lambda r: (r.dias, r.hasta), default=None),
        ahora=rachas[-1][1],
        arriba=rachas[-1][0],
    )
