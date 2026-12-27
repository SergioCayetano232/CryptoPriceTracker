"""/disparidad: el índice de disparidad de Steve Nison, lo lejos que va el precio
de su media de 14 días, comparado con lo lejos que ha llegado a irse."""

from dataclasses import dataclass
from datetime import date

PERIODO = 14
# Uno más para saber cómo estaba ayer.
MINIMO = PERIODO + 1
# Con menos días de historia, «lo normal» sería poco más que la semana pasada.
HISTORIA = 30
HORAS = 90 * 24
# Por encima del 90 % de los días, se ha estirado como pocas veces.
ESTIRADO = 90


@dataclass(frozen=True)
class Disparidad:
    valor: float  # en %: positivo si va por encima de su media
    ayer: float
    media: float
    ahora: float
    techo: float  # lo más que se ha ido por arriba en lo guardado
    suelo: float  # y por abajo
    dias: int  # los que tienen disparidad
    mas_lejos: float  # % de esos días en los que estuvo menos lejos que hoy

    @property
    def zona(self) -> str:
        if self.mas_lejos < ESTIRADO or self.dias < HISTORIA:
            return "normal"
        return "arriba" if self.valor > 0 else "abajo"

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy ha pasado por encima de su media, 'baja' al revés."""
        if self.ayer <= 0 < self.valor:
            return "sube"
        if self.ayer >= 0 > self.valor:
            return "baja"
        return None


def calcular(dias: list[tuple[date, float]]) -> Disparidad | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    valores = []
    for i in range(PERIODO - 1, len(precios)):
        media = sum(precios[i - PERIODO + 1 : i + 1]) / PERIODO
        valores.append((precios[i] / media - 1) * 100)
    hoy = valores[-1]
    # Lejos por el mismo lado o por el otro, cuenta igual.
    menos = sum(abs(v) < abs(hoy) for v in valores[:-1]) / (len(valores) - 1) * 100
    return Disparidad(
        hoy,
        valores[-2],
        sum(precios[-PERIODO:]) / PERIODO,
        precios[-1],
        max(valores),
        min(valores),
        len(valores),
        menos,
    )
