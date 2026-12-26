"""/cog: el centro de gravedad de John Ehlers, para ver los giros casi sin retraso."""

from dataclasses import dataclass
from datetime import date

PERIODO = 10
# Hoy, ayer (la señal) y anteayer, para saber si hoy se han cruzado.
MINIMO = PERIODO + 2
HORAS = 90 * 24
PLANO = 1e-9


def _centro(precios: list[float]) -> float:
    """En días: cuánto pesa lo de los últimos días sobre lo de antes. Ehlers lo da
    negativo; le sumo el medio, así quieto es cero y subiendo, positivo."""
    tramo = precios[::-1][:PERIODO]
    total = sum(tramo)
    if not total:
        return 0.0
    return -sum((i + 1) * p for i, p in enumerate(tramo)) / total + (PERIODO + 1) / 2


@dataclass(frozen=True)
class Cog:
    valor: float
    señal: float  # el de ayer
    ayer_señal: float  # el de anteayer
    dias: int  # los que lleva del mismo lado de su señal

    @property
    def lado(self) -> str:
        if self.valor > self.señal + PLANO:
            return "sube"
        if self.valor < self.señal - PLANO:
            return "baja"
        return "quieto"

    @property
    def giro(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal; None si no."""
        antes = self.señal - self.ayer_señal
        if self.lado == "sube" and antes <= PLANO:
            return "sube"
        if self.lado == "baja" and antes >= -PLANO:
            return "baja"
        return None


def calcular(dias: list[tuple[date, float]]) -> Cog | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    centros = [_centro(precios[: i + 1]) for i in range(PERIODO - 1, len(precios))]
    # Lo que lleva del mismo lado: cada uno contra el de su día anterior.
    lados = [
        (h > a + PLANO) - (h < a - PLANO)
        for a, h in zip(centros, centros[1:], strict=False)
    ]
    dias_lado = 0
    for x in reversed(lados):
        if x != lados[-1]:
            break
        dias_lado += 1
    return Cog(centros[-1], centros[-2], centros[-3], dias_lado)
