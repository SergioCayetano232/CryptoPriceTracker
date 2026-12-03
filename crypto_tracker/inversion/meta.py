"""/meta: cuánto le falta a tu cartera para una cifra, y el aviso al llegar."""

from dataclasses import dataclass

from ..avisos.puntuales import numero

EJEMPLO = "/meta 10000"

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
