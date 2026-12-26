"""/laguerre: el RSI de Ehlers con un filtro de Laguerre, rápido y con poco ruido."""

from dataclasses import dataclass
from datetime import date

# Con 0,5 va a medio camino: más cerca de 1 es más suave y más lento.
GAMMA = 0.5
ALTO = 80
BAJO = 20
# Lo que tarda el filtro en olvidarse de cómo empezó: con 0,5, en 20 días no queda nada.
MINIMO = 20
HORAS = 90 * 24
# Pasarse menos que esto de una línea es ir pegado: restos de los decimales.
PLANO = 1e-9


@dataclass(frozen=True)
class Laguerre:
    valor: float  # de 0 a 100
    ayer: float
    dias: list[float]  # los últimos, para la rayita

    @property
    def zona(self) -> str:
        if self.valor >= ALTO:
            return "alto"
        if self.valor <= BAJO:
            return "bajo"
        return "medio"

    @property
    def cruce(self) -> str | None:
        """'sube' si hoy ha salido por arriba de la sobreventa (la señal de compra de
        Ehlers), 'baja' si ha caído por debajo de la sobrecompra."""
        if self.ayer <= BAJO + PLANO and self.valor > BAJO + PLANO:
            return "sube"
        if self.ayer >= ALTO - PLANO and self.valor < ALTO - PLANO:
            return "baja"
        return None


def _serie(precios: list[float]) -> list[float]:
    l0 = l1 = l2 = l3 = precios[0]
    salida = []
    for p in precios:
        a0, a1, a2 = l0, l1, l2
        l0 = (1 - GAMMA) * p + GAMMA * a0
        l1 = -GAMMA * l0 + a0 + GAMMA * a1
        l2 = -GAMMA * l1 + a1 + GAMMA * a2
        l3 = -GAMMA * l2 + a2 + GAMMA * l3
        sube = sum(max(d, 0) for d in (l0 - l1, l1 - l2, l2 - l3))
        baja = sum(max(-d, 0) for d in (l0 - l1, l1 - l2, l2 - l3))
        # Plano del todo, en medio: ni compra ni vende nadie.
        salida.append(50.0 if sube + baja < PLANO * p else sube / (sube + baja) * 100)
    return salida


def calcular(dias: list[tuple[date, float]]) -> Laguerre | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    serie = _serie(precios)
    return Laguerre(serie[-1], serie[-2], serie[-14:])
