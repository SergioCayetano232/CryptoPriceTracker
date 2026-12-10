"""/hurst: si una cripto suele seguir la tendencia o volver a donde estaba."""

import math
from dataclasses import dataclass
from datetime import date
from statistics import pstdev

DIAS = 180
HORAS = (DIAS + 1) * 24
# Lo justo para que valga con los 90 días que se guardan por defecto. Probado
# con series al azar: con 90 días acierta 4 de cada 5 veces, con 180, 9 de 10.
MINIMO = 80
# De cuántos días en cuántos días mido lo que se separa el precio. Con retardos
# más largos y pocos meses quedan pocos trozos y sale bajo aunque sea azar.
RETARDOS = range(1, 6)
# Entre los dos es azar. Más ancho que el 0,45-0,55 de los libros: con estos
# días el ruido mueve el número una décima arriba o abajo.
SIGUE, VUELVE = 0.58, 0.40


@dataclass(frozen=True)
class Hurst:
    h: float
    dias: int

    @property
    def tipo(self) -> str:
        if self.h >= SIGUE:
            return "sigue"
        if self.h <= VUELVE:
            return "vuelve"
        return "azar"


def calcular(dias: list[tuple[date, float]]) -> Hurst | None:
    """dias es el cierre de cada día. None sin MINIMO días seguidos o si no se mueve.

    Si al doble de días el precio se separa más que la raíz de dos, es que las
    subidas tiran de más subidas; si se separa menos, que tiende a volver."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    dias = dias[inicio:]
    if len(dias) < MINIMO or any(p <= 0 for _, p in dias):
        return None

    logs = [math.log(p) for _, p in dias]
    puntos = []
    for k in RETARDOS:
        separa = pstdev(b - a for a, b in zip(logs, logs[k:], strict=False))
        if separa > 0:
            puntos.append((math.log(k), math.log(separa)))
    if len(puntos) < 2:
        return None

    # La pendiente de la recta que mejor pasa por los puntos.
    mx = sum(x for x, _ in puntos) / len(puntos)
    my = sum(y for _, y in puntos) / len(puntos)
    arriba = sum((x - mx) * (y - my) for x, y in puntos)
    abajo = sum((x - mx) ** 2 for x, _ in puntos)
    return Hurst(arriba / abajo, len(dias))
