"""/rsi: si una cripto ha subido o bajado demasiado rápido."""

from dataclasses import dataclass
from datetime import date

# Los 14 días de siempre, los que salen en cualquier web de gráficas.
PERIODO = 14

# Con más días el suavizado se asienta y sale lo mismo que en esas webs.
HORAS = 90 * 24

SOBRECOMPRA = 70
SOBREVENTA = 30


@dataclass(frozen=True)
class Rsi:
    valor: float
    ahora: float
    dias: int  # cuántos días se han usado
    hace_semana: float | None = None  # None si no hay días para calcularlo


def calcular(dias: list[tuple[date, float]]) -> Rsi | None:
    """El RSI de Wilder. None si no hay 15 días seguidos con precio.

    dias es el último precio de cada día, hoy al final (sale de por_dias).
    """
    # Solo el último tramo sin huecos: con el bot parado, el salto de varios
    # días contaría como si fuera de uno.
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < PERIODO + 1:
        return None

    antes = _valor(precios[:-7]) if len(precios) >= PERIODO + 8 else None
    return Rsi(_valor(precios), precios[-1], len(precios), antes)


def serie(dias: list[tuple[date, float]], n: int) -> list[tuple[date, float]]:
    """El RSI de cada uno de los últimos n días, para dibujarlo. Vacío sin días."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    dias = dias[inicio:]
    if len(dias) < PERIODO + 1:
        return []
    valores = _valores([p for _, p in dias])
    # El primero es el del día PERIODO: los de antes solo sirven para arrancar.
    return list(zip([d for d, _ in dias[PERIODO:]], valores, strict=True))[-n:]


def _valor(precios: list[float]) -> float:
    return _valores(precios)[-1]


def _valores(precios: list[float]) -> list[float]:
    cambios = [b - a for a, b in zip(precios, precios[1:], strict=False)]
    sube = sum(max(c, 0) for c in cambios[:PERIODO]) / PERIODO
    baja = sum(max(-c, 0) for c in cambios[:PERIODO]) / PERIODO
    valores = [_rsi(sube, baja)]
    for c in cambios[PERIODO:]:
        sube = (sube * (PERIODO - 1) + max(c, 0)) / PERIODO
        baja = (baja * (PERIODO - 1) + max(-c, 0)) / PERIODO
        valores.append(_rsi(sube, baja))
    return valores


def _rsi(sube: float, baja: float) -> float:
    if baja == 0:
        return 50.0 if sube == 0 else 100.0
    return 100 - 100 / (1 + sube / baja)


def hasta_zona(valor: float) -> tuple[float, bool] | None:
    """Puntos para la zona más cerca y si es la de sobrecompra. None si ya está."""
    if valor <= SOBREVENTA or valor >= SOBRECOMPRA:
        return None
    if valor >= 50:
        return SOBRECOMPRA - valor, True
    return valor - SOBREVENTA, False
