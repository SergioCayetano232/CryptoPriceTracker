"""/coppock: la curva de Coppock, que busca el final de las bajadas largas."""

from dataclasses import dataclass
from datetime import date

# Coppock la hizo con meses (14, 11 y 10). Aquí van en días, como en casi todas
# las gráficas: con un año guardado como mucho, en meses no saldría nunca.
LARGO, CORTO, MEDIA = 14, 11, 10
# Dos días más que la media: hacen falta ayer y anteayer para ver si gira.
MINIMO = LARGO + MEDIA + 2
HORAS = 90 * 24
# Por debajo de esto, la curva no se mueve: son restos de los decimales.
PLANO = 1e-6


@dataclass(frozen=True)
class Coppock:
    valor: float
    ayer: float
    anteayer: float

    @property
    def giro(self) -> str | None:
        """'sube' o 'baja' si hoy ha cambiado de dirección; None si sigue igual."""
        antes, hoy = self.ayer - self.anteayer, self.valor - self.ayer
        if antes <= PLANO and hoy > PLANO:
            return "sube"
        if antes >= -PLANO and hoy < -PLANO:
            return "baja"
        return None

    @property
    def señal(self) -> str | None:
        """'compra' si gira hacia arriba por debajo de cero, la señal de Coppock.
        'cuidado' si gira hacia abajo por encima. None si no hay ninguna."""
        if self.giro == "sube" and self.valor < 0:
            return "compra"
        if self.giro == "baja" and self.valor > 0:
            return "cuidado"
        return None


def _ponderada(valores: list[float], n: int) -> list[float]:
    """La media que pesa más los últimos: el de hoy n veces, el de ayer n - 1..."""
    pesos = range(1, n + 1)
    total = sum(pesos)
    return [
        sum(p * v for p, v in zip(pesos, valores[i - n + 1 : i + 1], strict=True))
        / total
        for i in range(n - 1, len(valores))
    ]


def calcular(dias: list[tuple[date, float]]) -> Coppock | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    sumas = [
        (precios[i] / precios[i - LARGO] - 1) * 100
        + (precios[i] / precios[i - CORTO] - 1) * 100
        for i in range(LARGO, len(precios))
    ]
    curva = _ponderada(sumas, MEDIA)
    return Coppock(curva[-1], curva[-2], curva[-3])
