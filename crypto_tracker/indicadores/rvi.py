"""/rvi: el índice de vigor relativo, cuánto del recorrido de cada día se queda
en ganancia al cierre."""

from dataclasses import dataclass

from .velas import Vela

PERIODO = 10
# Los cuatro últimos días, pesando el doble los dos de en medio.
PESOS = (1, 2, 2, 1)
# Cuatro para el primer valor suavizado, PERIODO para la media, cuatro más para la
# señal y uno para saber cómo estaba ayer.
MINIMO = len(PESOS) - 1 + PERIODO + len(PESOS) - 1 + 1
HORAS = (MINIMO + 2) * 24
# Separarse menos que esto de la señal es ir pegado: son restos de los decimales.
PLANO = 1e-9


@dataclass(frozen=True)
class Rvi:
    valor: float  # de -1 a 1: la parte del recorrido que acaba en subida (o bajada)
    señal: float
    ayer: float
    ayer_señal: float

    @property
    def lado(self) -> str:
        return "sube" if self.valor > 0 else "baja"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal hacia ese lado; None si no."""
        antes, hoy = self.ayer - self.ayer_señal, self.valor - self.señal
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None


def _suave(valores: list[float]) -> list[float]:
    n = len(PESOS)
    return [
        sum(p * v for p, v in zip(PESOS, valores[i - n + 1 : i + 1], strict=True))
        / sum(PESOS)
        for i in range(n - 1, len(valores))
    ]


def calcular(lista: list[Vela]) -> Rvi | None:
    """lista son velas de un día (velas.agrupar con 24). None sin MINIMO días
    seguidos o si no se ha movido nada."""
    inicio = len(lista) - 1
    while (
        inicio > 0
        and (lista[inicio].inicio.date() - lista[inicio - 1].inicio.date()).days == 1
    ):
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    cuerpos = _suave([v.cierre - v.apertura for v in lista])
    rangos = _suave([v.alto - v.bajo for v in lista])
    rvis = []
    for i in range(PERIODO - 1, len(cuerpos)):
        rango = sum(rangos[i - PERIODO + 1 : i + 1])
        if not rango:
            return None
        rvis.append(sum(cuerpos[i - PERIODO + 1 : i + 1]) / rango)
    señal = _suave(rvis)
    return Rvi(rvis[-1], señal[-1], rvis[-2], señal[-2])
