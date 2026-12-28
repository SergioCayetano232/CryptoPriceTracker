"""/qqe: el QQE, un RSI suavizado con una línea que lo sigue de lejos y que solo se
da la vuelta cuando el RSI la cruza de verdad."""

from dataclasses import dataclass
from datetime import date

from .rsi import _valores

SUAVIZADO = 5
LENTO = 27  # el de Wilder para 14 días: 2 * 14 - 1
FACTOR = 4.236
MEDIO = 50

# Las medias arrancan del primer valor y no de la normal de los n primeros, que
# con 27 y 27 se comerían casi dos meses. Con 60 días ya se han asentado.
MINIMO = 60
HORAS = 90 * 24
PLANO = 1e-9


@dataclass(frozen=True)
class Qqe:
    valor: float  # el RSI suavizado
    ayer: float
    linea: float  # la que lo sigue: debajo si va al alza, encima si va a la baja
    rsi: float  # el de 14 días, sin suavizar
    alza: bool
    dias: int  # los que lleva así
    guardados: int  # los días con QQE: si dias llega aquí, no ha girado nunca

    @property
    def giro(self) -> bool:
        """Si hoy ha cruzado la línea y se ha dado la vuelta."""
        return self.dias == 1

    @property
    def lado(self) -> str:
        if self.valor > MEDIO + PLANO:
            return "arriba"
        return "abajo" if self.valor < MEDIO - PLANO else "medio"


def _exponencial(valores: list[float], n: int) -> list[float]:
    k = 2 / (n + 1)
    medias = [valores[0]]
    for v in valores[1:]:
        medias.append(v * k + medias[-1] * (1 - k))
    return medias


def calcular(dias: list[tuple[date, float]]) -> Qqe | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    rsis = _valores(precios)
    r = _exponencial(rsis, SUAVIZADO)
    saltos = [0.0] + [abs(b - a) for a, b in zip(r, r[1:], strict=False)]
    margen = [x * FACTOR for x in _exponencial(_exponencial(saltos, LENTO), LENTO)]

    arriba, abajo = r[0] - margen[0], r[0] + margen[0]
    alzas = [True]
    for i in range(1, len(r)):
        antes_arriba, antes_abajo = arriba, abajo
        nueva = r[i] - margen[i]
        # La de abajo solo sube mientras el RSI siga por encima; si no, vuelve a
        # empezar. La de arriba, igual al revés.
        if r[i - 1] > antes_arriba and r[i] > antes_arriba:
            arriba = max(antes_arriba, nueva)
        else:
            arriba = nueva
        nueva = r[i] + margen[i]
        if r[i - 1] < antes_abajo and r[i] < antes_abajo:
            abajo = min(antes_abajo, nueva)
        else:
            abajo = nueva
        if r[i - 1] <= antes_abajo < r[i]:
            alzas.append(True)
        elif r[i - 1] >= antes_arriba > r[i]:
            alzas.append(False)
        else:
            alzas.append(alzas[-1])

    alza = alzas[-1]
    seguidos = next((n for n, a in enumerate(reversed(alzas)) if a != alza), len(alzas))
    return Qqe(
        r[-1], r[-2], arriba if alza else abajo, rsis[-1], alza, seguidos, len(alzas)
    )
