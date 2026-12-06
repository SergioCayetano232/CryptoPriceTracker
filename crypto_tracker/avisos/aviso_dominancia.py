"""/dominancia avisa 60: un aviso cuando bitcoin pasa a ser esa parte del mercado."""

from dataclasses import dataclass
from datetime import datetime

from ..indicadores.dominancia import Foto
from .puntuales import numero

AVISA = {"avisa", "avisame", "avísame"}
NO = {"no", "quitar", "off"}
EJEMPLO = "/dominancia avisa 60"


class AvisoDominanciaError(Exception):
    """Lo que escribiste en /dominancia avisa no se entiende."""


@dataclass(frozen=True)
class AvisoDominancia:
    nivel: float  # en % del mercado
    sube: bool  # True si espera a que bitcoin gane peso hasta ahí
    puesta: datetime


def interpretar(argumento: str) -> float | bool | None:
    """'' -> None (solo cómo está). 'avisa 60' -> 60.0. 'avisa no' -> False."""
    palabras = argumento.lower().split()
    if not palabras:
        return None
    if palabras[0] not in AVISA | NO:
        raise AvisoDominanciaError(
            f"No te entiendo. Así: {EJEMPLO}, o {EJEMPLO.rsplit(' ', 1)[0]} no"
        )
    resto = [p for p in palabras if p not in AVISA]
    if any(p in NO for p in resto):
        return False
    if len(resto) != 1:
        raise AvisoDominanciaError(f"Dime a qué %. Así: {EJEMPLO}")
    nivel = numero(resto[0].rstrip("%"))
    if nivel is None or not 0 < nivel < 100:
        raise AvisoDominanciaError(
            f"Es un % del mercado, entre 0 y 100. Así: {EJEMPLO}"
        )
    return nivel


def poner(nivel: float, ahora: float, cuando: datetime) -> AvisoDominancia:
    """Hacia dónde esperar según dónde está ahora, como en /alerta."""
    if round(nivel, 1) == round(ahora, 1):
        raise AvisoDominanciaError(
            "Ya está justo ahí. Pon uno un poco por encima o por debajo."
        )
    return AvisoDominancia(nivel, nivel > ahora, cuando)


def salta(a: AvisoDominancia, foto: Foto | None) -> bool:
    """Con la foto del día. Las de antes de ponerlo no cuentan: ya las sabías."""
    if foto is None or foto.cuando <= a.puesta:
        return False
    return foto.bitcoin >= a.nivel if a.sube else foto.bitcoin <= a.nivel


def a_texto(a: AvisoDominancia) -> str:
    return f"{a.nivel!r}|{'sube' if a.sube else 'baja'}|{a.puesta.isoformat()}"


def de_texto(texto: str) -> AvisoDominancia | None:
    """None si está roto: mejor sin aviso que con uno loco."""
    try:
        nivel, lado, puesta = texto.split("|")
        return AvisoDominancia(
            float(nivel), lado == "sube", datetime.fromisoformat(puesta)
        )
    except ValueError:
        return None
