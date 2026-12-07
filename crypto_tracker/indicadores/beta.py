"""/beta: cuánto se mueve una cripto cuando bitcoin se mueve un 1 %."""

from dataclasses import dataclass
from datetime import date

from ..nucleo.periodo import PeriodoError, es_tramo, leer
from ..nucleo.simbolos import a_id
from .correlacion import _cambios

# Con menos días la beta da tumbos: un solo día loco la mueve entera.
POR_DEFECTO = 90 * 24
MINIMO = 14
BITCOIN = "bitcoin"
EJEMPLO = "/beta sol 90d"
# Por debajo, se mueven tan poco juntas que la beta no dice gran cosa.
POCO_JUNTAS = 0.3


@dataclass(frozen=True)
class Beta:
    coin_id: str
    beta: float
    correlacion: float
    dias: int


def interpretar(argumento: str) -> tuple[str | None, float]:
    """'sol 30d' -> ('solana', 720). Sin cripto, None: todas las tuyas."""
    partes = argumento.split()
    horas = POR_DEFECTO
    if partes and es_tramo(partes[-1]):
        horas = leer(partes.pop())
    if len(partes) > 1:
        raise PeriodoError(f"De una en una, o a secas para todas. Así: {EJEMPLO}")
    coin_id = a_id(partes[0]) if partes else None
    if coin_id == BITCOIN:
        raise PeriodoError(
            "Bitcoin contra sí mismo es 1, claro. Prueba con otra: " + EJEMPLO
        )
    return coin_id, horas


def calcular(
    coin_id: str, suya: list[tuple[date, float]], btc: list[tuple[date, float]]
) -> Beta | None:
    """None si no hay MINIMO días en común o alguna no se ha movido nada."""
    a, b = _cambios(suya), _cambios(btc)
    comunes = sorted(a.keys() & b.keys())
    if len(comunes) < MINIMO:
        return None
    xs = [b[d] for d in comunes]
    ys = [a[d] for d in comunes]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if not vx or not vy:
        return None
    return Beta(coin_id, cov / vx, cov / (vx * vy) ** 0.5, len(comunes))
