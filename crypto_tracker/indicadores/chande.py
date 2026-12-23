"""/chande: el oscilador de momento de Chande, lo que suben los días de subida
contra lo que bajan los de bajada, sin suavizar como el RSI."""

from dataclasses import dataclass
from datetime import date

PERIODO = 14
SOBRECOMPRA = 50
SOBREVENTA = -50
# Uno para el primer cambio y otro para saber cómo estaba ayer.
MINIMO = PERIODO + 2
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Chande:
    valor: float  # de -100 (todo bajadas) a 100 (todo subidas)
    ayer: float
    suben: int  # días de subida en el tramo
    bajan: int

    @property
    def zona(self) -> str:
        # Redondeado, como se enseña.
        valor = round(self.valor)
        if valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if valor <= SOBREVENTA else "media"


def _valor(precios: list[float]) -> float:
    cambios = [h - a for a, h in zip(precios, precios[1:], strict=False)]
    arriba = sum(c for c in cambios if c > 0)
    abajo = -sum(c for c in cambios if c < 0)
    # Sin moverse nada en dos semanas, ni un lado ni otro.
    if not arriba + abajo:
        return 0.0
    return (arriba - abajo) / (arriba + abajo) * 100


def calcular(dias: list[tuple[date, float]]) -> Chande | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    tramo = precios[-PERIODO - 1 :]
    cambios = [h - a for a, h in zip(tramo, tramo[1:], strict=False)]
    return Chande(
        _valor(tramo),
        _valor(precios[-PERIODO - 2 : -1]),
        sum(c > 0 for c in cambios),
        sum(c < 0 for c in cambios),
    )
