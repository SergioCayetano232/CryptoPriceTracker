"""/connors: el RSI de Connors, para pillar rebotes de pocos días."""

from dataclasses import dataclass
from datetime import date

RSI = 3
RACHA = 2
# Connors compara con 100 días, pero el bot guarda 90 si no le dices otra cosa.
RANGO = 60
ALTO = 90
BAJO = 10
# RANGO cambios de antes para comparar el de hoy, uno para el primero y el de ayer.
MINIMO = RANGO + 3
HORAS = 90 * 24


@dataclass(frozen=True)
class Connors:
    valor: float  # de 0 a 100
    ayer: float
    rsi: float
    racha: int  # días seguidos subiendo (positivo) o bajando (negativo)
    rsi_racha: float
    puesto: float  # % de los últimos RANGO días que se movieron menos que hoy

    @property
    def zona(self) -> str:
        if self.valor >= ALTO:
            return "alto"
        if self.valor <= BAJO:
            return "bajo"
        return "medio"


def _rsi(valores: list[float], n: int) -> float:
    """El RSI de Wilder del último valor."""
    cambios = [b - a for a, b in zip(valores, valores[1:], strict=False)]
    sube = sum(max(c, 0) for c in cambios[:n]) / n
    baja = sum(max(-c, 0) for c in cambios[:n]) / n
    for c in cambios[n:]:
        sube = (sube * (n - 1) + max(c, 0)) / n
        baja = (baja * (n - 1) + max(-c, 0)) / n
    if baja == 0:
        return 50.0 if sube == 0 else 100.0
    return 100 - 100 / (1 + sube / baja)


def _rachas(precios: list[float]) -> list[int]:
    rachas = [0]
    for a, b in zip(precios, precios[1:], strict=False):
        antes = rachas[-1]
        if b > a:
            rachas.append(antes + 1 if antes > 0 else 1)
        elif b < a:
            rachas.append(antes - 1 if antes < 0 else -1)
        else:
            rachas.append(0)
    return rachas


def _valor(precios: list[float]) -> tuple[float, float, int, float, float]:
    rsi = _rsi(precios, RSI)
    rachas = _rachas(precios)
    rsi_racha = _rsi([float(r) for r in rachas], RACHA)
    cambios = [b / a - 1 for a, b in zip(precios, precios[1:], strict=False)]
    hoy, antes = cambios[-1], cambios[-1 - RANGO : -1]
    puesto = sum(c < hoy for c in antes) / RANGO * 100
    return (rsi + rsi_racha + puesto) / 3, rsi, rachas[-1], rsi_racha, puesto


def calcular(dias: list[tuple[date, float]]) -> Connors | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    valor, rsi, racha, rsi_racha, puesto = _valor(precios)
    ayer = _valor(precios[:-1])[0]
    return Connors(valor, ayer, rsi, racha, rsi_racha, puesto)
