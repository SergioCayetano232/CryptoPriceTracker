"""/vhf: el filtro vertical horizontal de Adam White, si la tendencia va a más o
a menos."""

from dataclasses import dataclass
from datetime import date

# El de White: cuatro semanas.
PERIODO = 28
# Contra hace una semana, que de un día a otro apenas cambia.
ANTES = 7
# Los cambios del tramo necesitan el cierre de antes; ANTES más para comparar.
MINIMO = PERIODO + 1 + ANTES
HORAS = 90 * 24
PLANO = 1e-9


def _valor(precios: list[float]) -> float:
    """Lo que hay de lo más bajo a lo más alto entre todo lo que se ha movido."""
    # Con el cierre de antes: así el alto y los cambios miden el mismo tramo, y en
    # línea recta sale justo 1.
    tramo = precios[-PERIODO - 1 :]
    recorrido = sum(abs(h - a) for a, h in zip(tramo, tramo[1:], strict=False))
    if not recorrido:
        return 0.0
    return (max(tramo) - min(tramo)) / recorrido


@dataclass(frozen=True)
class Vhf:
    valor: float  # de 0 a 1: 1 si todo ha ido en la misma dirección
    antes: float  # el de hace ANTES días
    cambio: float  # lo que ha hecho el precio en el tramo, en %

    @property
    def va(self) -> str:
        """'mas' si la tendencia va a más, 'menos' si se apaga, 'igual'."""
        if self.valor > self.antes + PLANO:
            return "mas"
        if self.valor < self.antes - PLANO:
            return "menos"
        return "igual"

    @property
    def hacia(self) -> str:
        return "sube" if self.cambio >= 0 else "baja"


def calcular(dias: list[tuple[date, float]]) -> Vhf | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    return Vhf(
        _valor(precios),
        _valor(precios[:-ANTES]),
        (precios[-1] / precios[-PERIODO - 1] - 1) * 100,
    )
