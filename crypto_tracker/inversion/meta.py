"""/meta: cuánto te falta para una cifra o para tener tanto de una cripto."""

import json
from dataclasses import dataclass

from ..avisos.puntuales import numero
from ..nucleo import simbolos

EJEMPLO = "/meta 10000"
EJEMPLO_CRIPTO = "/meta btc 0.1"

# Sumando compras, 0,1 puede quedarse en 0,09999999999999999.
MARGEN = 1e-9

QUITAR = frozenset({"no", "quitar", "off", "nunca"})


class MetaError(Exception):
    """Lo que escribiste en /meta no se entiende."""


@dataclass(frozen=True)
class Meta:
    valor: float  # lo que vale tu cartera hoy
    meta: float

    @property
    def falta(self) -> float:
        return self.meta - self.valor

    @property
    def cambio(self) -> float:
        return (self.meta / self.valor - 1) * 100

    @property
    def veces(self) -> float:
        return self.meta / self.valor

    @property
    def hecho(self) -> float:
        """% del camino, para la barra. Pasada la meta se queda en 100."""
        return min(100.0, self.valor / self.meta * 100)


def interpretar(argumento: str) -> float:
    """'10000', '10k', '10.000 €' -> 10000.0"""
    partes = [p for p in argumento.split() if p not in {"€", "$", "£"}]
    if len(partes) != 1:
        raise MetaError(f"Dime a cuánto quieres llegar. Ej: {EJEMPLO}")
    meta = numero(partes[0])
    if meta is None or meta <= 0:
        raise MetaError(f"'{partes[0]}' no es una cifra. Ej: {EJEMPLO}")
    return meta


@dataclass(frozen=True)
class Guardada:
    cifra: float
    avisada: bool = False


def para_quitar(argumento: str) -> bool:
    return argumento.strip().lower() in QUITAR


def nueva(cifra: float, valor: float) -> Guardada:
    # Si ya estás por encima, no tiene gracia avisarte en el siguiente ciclo.
    return Guardada(cifra, avisada=valor >= cifra)


def toca(valor: float, guardada: Guardada | None) -> bool:
    return guardada is not None and not guardada.avisada and valor >= guardada.cifra


def a_texto(g: Guardada) -> str:
    """Como va en la tabla de ajustes: 'cifra|avisada'."""
    return f"{g.cifra!r}|{int(g.avisada)}"


def de_texto(texto: str | None) -> Guardada | None:
    if not texto:
        return None
    try:
        cifra, avisada = texto.split("|")
        return Guardada(float(cifra), avisada == "1")
    except ValueError:
        return None


@dataclass(frozen=True)
class MetaCripto:
    """Lo mismo, pero en cantidad: llegar a 0,1 bitcoin valga lo que valga."""

    coin_id: str
    cantidad: float
    avisada: bool = False

    def llega(self, tengo: float) -> bool:
        return tengo >= self.cantidad - MARGEN

    def hecho(self, tengo: float) -> float:
        return min(100.0, tengo / self.cantidad * 100)


def de_cripto(argumento: str) -> tuple[str, float | None] | None:
    """'btc 0.1' -> ('bitcoin', 0.1) y 'btc no' -> ('bitcoin', None).

    None si es la de siempre, en dinero.
    """
    partes = argumento.split()
    if len(partes) != 2 or numero(partes[0]) is not None or partes[0] in "€$£":
        return None
    coin_id = simbolos.a_id(partes[0])
    if para_quitar(partes[1]):
        return coin_id, None
    cantidad = numero(partes[1])
    if cantidad is None or cantidad <= 0:
        raise MetaError(f"'{partes[1]}' no es una cantidad. Ej: {EJEMPLO_CRIPTO}")
    return coin_id, cantidad


def criptos_a_texto(metas: list[MetaCripto]) -> str:
    return json.dumps({m.coin_id: [m.cantidad, m.avisada] for m in metas})


def criptos_de_texto(texto: str | None) -> list[MetaCripto]:
    try:
        datos = json.loads(texto or "{}")
        return [MetaCripto(c, float(q), bool(a)) for c, (q, a) in datos.items()]
    except (ValueError, TypeError, AttributeError):
        return []
