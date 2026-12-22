"""/historico btc 7d velas: apertura, máximo, mínimo y cierre de cada rato."""

from dataclasses import dataclass
from datetime import datetime, timedelta

PALABRA = "velas"
CON_VOLUMEN = "volumen"
HEIKIN = "heikin"
# Con menos no se ve nada que no diga ya la línea.
MINIMO = 5


@dataclass(frozen=True)
class Vela:
    inicio: datetime
    apertura: float
    alto: float
    bajo: float
    cierre: float

    @property
    def sube(self) -> bool:
        return self.cierre >= self.apertura


def pedidas(argumento: str) -> tuple[bool, str]:
    """'btc 7d velas' -> (True, 'btc 7d'). Da igual dónde vaya la palabra."""
    partes = argumento.split()
    quiere = any(p.lower() == PALABRA for p in partes)
    return quiere, " ".join(p for p in partes if p.lower() != PALABRA)


def volumen_pedido(argumento: str) -> tuple[bool, str]:
    """'btc 30d volumen' -> (True, 'btc 30d'). Da igual dónde vaya la palabra."""
    partes = argumento.split()
    resto = [p for p in partes if p.lower() != CON_VOLUMEN]
    return len(resto) < len(partes), " ".join(resto)


def heikin_pedido(argumento: str) -> tuple[bool, str]:
    """'btc 30d heikin' -> (True, 'btc 30d'). Da igual dónde vaya la palabra."""
    partes = argumento.split()
    resto = [p for p in partes if p.lower() != HEIKIN]
    return len(resto) < len(partes), " ".join(resto)


def heikin(lista: list[Vela]) -> list[Vela]:
    """Las velas Heikin Ashi: cada una sale de la media de la de antes, así se ve
    la tendencia sin el ruido. El cierre ya no es el precio de verdad."""
    salida: list[Vela] = []
    for v in lista:
        cierre = (v.apertura + v.alto + v.bajo + v.cierre) / 4
        if salida:
            apertura = (salida[-1].apertura + salida[-1].cierre) / 2
        else:
            apertura = (v.apertura + v.cierre) / 2
        salida.append(
            Vela(
                v.inicio,
                apertura,
                max(v.alto, apertura, cierre),
                min(v.bajo, apertura, cierre),
                cierre,
            )
        )
    return salida


def tamaño(horas: float) -> int:
    """Las horas de cada vela: que salgan entre 20 y 60 más o menos."""
    if horas <= 48:
        return 1
    if horas <= 10 * 24:
        return 4
    return 24


def _inicio(cuando: datetime, cada: int) -> datetime:
    inicio = cuando.astimezone().replace(minute=0, second=0, microsecond=0)
    return inicio - timedelta(hours=inicio.hour % cada)


def volumenes(serie: list[tuple[datetime, float]], cada: int) -> dict[datetime, float]:
    """Lo negociado en cada rato, por su inicio, para que case con las velas.

    Lo guardado ya es la suma de 24 h: vale el último, sumar contaría de más."""
    return {_inicio(cuando, cada): v for cuando, v in serie if v > 0}


def agrupar(serie: list[tuple[datetime, float]], cada: int) -> list[Vela]:
    """En la hora de aquí: la vela de las 00:00 empieza a tu medianoche."""
    grupos: dict[datetime, list[float]] = {}
    for cuando, precio in serie:
        grupos.setdefault(_inicio(cuando, cada), []).append(precio)
    return [
        Vela(inicio, p[0], max(p), min(p), p[-1])
        for inicio, p in sorted(grupos.items())
    ]


def donde(velas: list[Vela], cada: int, cuando: datetime) -> int | None:
    """En qué vela cae ese momento, por su sitio en la lista. None si en ninguna."""
    local = cuando.astimezone()
    for i, v in enumerate(velas):
        if v.inicio <= local < v.inicio + timedelta(hours=cada):
            return i
    return None
