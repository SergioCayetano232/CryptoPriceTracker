"""/stc: el ciclo de tendencia de Schaff, un MACD pasado dos veces por el
estocástico para que gire antes."""

from dataclasses import dataclass
from datetime import date

from .macd import _media

RAPIDA, LENTA, CICLO = 23, 50, 10
# Cada pasada se queda con la mitad de lo nuevo y la mitad de lo de antes.
SUAVE = 0.5
ALTO, BAJO = 75, 25
# La lenta, las dos pasadas de diez días y uno más para ayer.
MINIMO = LENTA + 2 * CICLO + 1
HORAS = 90 * 24


@dataclass(frozen=True)
class Stc:
    valor: float  # de 0 a 100
    ayer: float

    @property
    def zona(self) -> str:
        if self.valor >= ALTO:
            return "alta"
        return "baja" if self.valor <= BAJO else "media"

    @property
    def señal(self) -> str | None:
        """'compra' si hoy sube por encima de 25, 'venta' si baja de 75."""
        if self.ayer <= BAJO < self.valor:
            return "compra"
        if self.ayer >= ALTO > self.valor:
            return "venta"
        return None


def _pasada(valores: list[float], de_0_a_100: bool = False) -> list[float]:
    """Dónde cae cada uno entre el máximo y el mínimo de CICLO, suavizado."""
    salida: list[float] = []
    for i in range(CICLO - 1, len(valores)):
        tramo = valores[i - CICLO + 1 : i + 1]
        techo, suelo = max(tramo), min(tramo)
        if techo == suelo:
            # La segunda pasada ya va de 0 a 100: si la primera se queda clavada
            # arriba, esta también, no en medio.
            k = valores[i] if de_0_a_100 else (salida[-1] if salida else 50.0)
        else:
            k = (valores[i] - suelo) / (techo - suelo) * 100
        salida.append(k if not salida else salida[-1] + SUAVE * (k - salida[-1]))
    return salida


def calcular(dias: list[tuple[date, float]]) -> Stc | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rapida, lenta = _media(precios, RAPIDA), _media(precios, LENTA)
    macd = [r - m for r, m in zip(rapida[LENTA - RAPIDA :], lenta, strict=True)]
    curva = _pasada(_pasada(macd), de_0_a_100=True)
    return Stc(curva[-1], curva[-2])
