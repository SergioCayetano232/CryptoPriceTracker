"""/kst: el Know Sure Thing de Pring, cuatro velocidades del precio en una."""

from dataclasses import dataclass
from datetime import date

# (días del cambio, días de la media, peso): las de Pring para gráficas diarias.
TRAMOS = ((10, 10, 1), (15, 10, 2), (20, 10, 3), (30, 15, 4))
SEÑAL = 9
# El tramo más largo pide 30 + 15 días; luego la señal y uno para ayer.
MINIMO = max(r + m for r, m, _ in TRAMOS) + SEÑAL
HORAS = 90 * 24


@dataclass(frozen=True)
class Kst:
    valor: float
    señal: float
    ayer: float
    ayer_señal: float

    @property
    def lado(self) -> str:
        return "sube" if self.valor > 0 else "baja"

    @property
    def cruce(self) -> str | None:
        """'sube' o 'baja' si hoy ha cruzado su señal hacia ese lado; None si no."""
        if (self.ayer > self.ayer_señal) == (self.valor > self.señal):
            return None
        return "sube" if self.valor > self.señal else "baja"


def _medias(valores: list[float], n: int) -> list[float]:
    return [sum(valores[i - n + 1 : i + 1]) / n for i in range(n - 1, len(valores))]


def _serie(precios: list[float]) -> list[float]:
    partes = []
    for roc, media, peso in TRAMOS:
        cambios = [
            (h / a - 1) * 100 for a, h in zip(precios, precios[roc:], strict=False)
        ]
        partes.append([peso * x for x in _medias(cambios, media)])
    # Cada tramo empieza un día distinto: los junto por el final.
    largo = min(len(p) for p in partes)
    return [sum(p[len(p) - largo + i] for p in partes) for i in range(largo)]


def calcular(dias: list[tuple[date, float]]) -> Kst | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    serie = _serie(precios)
    señal = _medias(serie, SEÑAL)
    return Kst(serie[-1], señal[-1], serie[-2], señal[-2])
