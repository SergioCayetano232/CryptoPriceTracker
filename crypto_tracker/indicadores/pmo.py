"""/pmo: el oscilador de momento de DecisionPoint, el cambio de cada día suavizado
dos veces."""

from dataclasses import dataclass
from datetime import date

# Los de Carl Swenlin. Las dos primeras no son medias normales: suavizan con
# 2/35 y 2/20, no con 2/36 y 2/21.
PRIMERA = 35
SEGUNDA = 20
SEÑAL = 10
# Uno para el primer cambio, lo que tarda en salir cada media y uno para ayer.
MINIMO = 1 + (PRIMERA - 1) + (SEGUNDA - 1) + (SEÑAL - 1) + 1 + 1
HORAS = 90 * 24
PLANO = 1e-9


@dataclass(frozen=True)
class Pmo:
    valor: float
    señal: float
    ayer: float
    ayer_señal: float

    @property
    def lado(self) -> str:
        return (
            "sube" if self.valor > PLANO else "baja" if self.valor < -PLANO else "cero"
        )

    @property
    def gira(self) -> str:
        """Hacia dónde va respecto a ayer."""
        if self.valor > self.ayer + PLANO:
            return "sube"
        if self.valor < self.ayer - PLANO:
            return "baja"
        return "igual"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal hacia ese lado."""
        antes, hoy = self.ayer - self.ayer_señal, self.valor - self.señal
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None


def _suavizar(valores: list[float], n: int, k: float) -> list[float]:
    medias = [sum(valores[:n]) / n]
    for v in valores[n:]:
        medias.append(medias[-1] + k * (v - medias[-1]))
    return medias


def calcular(dias: list[tuple[date, float]]) -> Pmo | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    cambios = [(b / a - 1) * 100 for a, b in zip(precios, precios[1:], strict=False)]
    una = _suavizar(cambios, PRIMERA, 2 / PRIMERA)
    linea = _suavizar([10 * x for x in una], SEGUNDA, 2 / SEGUNDA)
    señal = _suavizar(linea, SEÑAL, 2 / (SEÑAL + 1))
    return Pmo(linea[-1], señal[-1], linea[-2], señal[-2])
