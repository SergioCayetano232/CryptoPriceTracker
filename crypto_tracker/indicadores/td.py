"""/td: la cuenta de DeMark, nueve cierres seguidos por debajo (o por encima) del
de cuatro días antes, que suele marcar que un tramo se está agotando."""

from dataclasses import dataclass
from datetime import date

ATRAS = 4
NUEVE = 9
# Lo justo para poder completar un nueve.
MINIMO = NUEVE + ATRAS
HORAS = 90 * 24


@dataclass(frozen=True)
class Nueve:
    dia: date
    lado: str  # "baja": nueve cierres a la baja, posible suelo; "sube", techo
    precio: float


@dataclass(frozen=True)
class Td:
    lado: str | None  # hacia dónde cuenta hoy; None si hoy no cuenta
    dias: int  # los seguidos que lleva así, aunque pasen de nueve
    entera: bool  # False si la racha llega al primer día guardado
    precio: float
    ultimo: Nueve | None  # el último nueve completo de lo guardado

    @property
    def cuenta(self) -> int:
        """La que se enseña: pasado el nueve vuelve a empezar, como en los gráficos."""
        return (self.dias - 1) % NUEVE + 1 if self.dias else 0

    @property
    def desde_ultimo(self) -> float | None:
        """Lo que se ha movido el precio desde el último nueve, en %."""
        if self.ultimo is None or not self.ultimo.precio:
            return None
        return (self.precio / self.ultimo.precio - 1) * 100


def _lado(hoy: float, antes: float) -> str | None:
    if hoy < antes:
        return "baja"
    if hoy > antes:
        return "sube"
    # Igual que hace cuatro días corta la cuenta: así lo hace DeMark.
    return None


def calcular(dias: list[tuple[date, float]]) -> Td | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    tramo = dias[inicio:]
    if len(tramo) < MINIMO:
        return None
    lado, seguidos, ultimo = None, 0, None
    for i in range(ATRAS, len(tramo)):
        hoy = _lado(tramo[i][1], tramo[i - ATRAS][1])
        if hoy is None:
            seguidos = 0
        elif hoy == lado:
            seguidos += 1
        else:
            seguidos = 1
        lado = hoy
        if seguidos and seguidos % NUEVE == 0:
            ultimo = Nueve(tramo[i][0], hoy, tramo[i][1])
    # Si cuenta desde el primer día que se puede, puede venir de antes.
    entera = seguidos < len(tramo) - ATRAS
    return Td(lado, seguidos, entera, tramo[-1][1], ultimo)
