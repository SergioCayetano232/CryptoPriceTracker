"""Aviso de cuando la cartera cae mucho desde su récord, y de cuando vuelve a él."""

import math
from dataclasses import dataclass
from datetime import datetime

from ..inversion.record import Record


@dataclass(frozen=True)
class Vuelta:
    """La cartera otra vez en el récord del que cayó."""

    ahora: float
    maximo: float
    cuando: datetime
    valle: float
    cuando_valle: datetime

    @property
    def hondo(self) -> float:
        return (self.valle / self.maximo - 1) * 100


def escalon(r: Record, porcentaje: float) -> int:
    """Cuántas veces ha caído el porcentaje: con un 20%, un -45% es el 2."""
    if r.en_record:
        return 0
    # El redondeo evita que un -40% justo se quede en 1 por los decimales.
    return math.floor(round(-r.caida / porcentaje, 9))


def toca(
    r: Record, porcentaje: float, avisado: tuple[datetime, int] | None
) -> int | None:
    """El escalón del que avisar, o None si no hay nada nuevo.

    avisado es (cuándo fue el récord, escalón) del último aviso que llegó.
    """
    ahora = escalon(r, porcentaje)
    if not ahora:
        return None
    # Con un récord nuevo lo de antes ya no cuenta y se empieza de cero.
    ya = avisado[1] if avisado and avisado[0] == r.cuando else 0
    return ahora if ahora > ya else None


def vuelta(
    serie: list[tuple[datetime, float]],
    porcentaje: float,
    avisado: tuple[datetime, int] | None,
) -> Vuelta | None:
    """None si no avisé de la caída o aún no ha vuelto. serie, de vieja a nueva."""
    if not avisado or not avisado[1] or not serie:
        return None
    cuando = avisado[0]
    # Si aquel récord ya se ha borrado, el máximo de lo que queda es otro más bajo.
    if serie[0][0] > cuando:
        return None
    maximo = max(valor for dia, valor in serie if dia <= cuando)
    ahora = serie[-1][1]
    if maximo <= 0 or ahora < maximo:
        return None
    cuando_valle, valle = min(
        (p for p in serie if p[0] >= cuando), key=lambda punto: punto[1]
    )
    # Va con lo que tienes hoy: si has cambiado de criptos, puede no haber caída.
    if round((1 - valle / maximo) * 100, 6) < porcentaje:
        return None
    return Vuelta(ahora, maximo, cuando, valle, cuando_valle)
