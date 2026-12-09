"""/pivotes: los niveles del día que miran los traders, con los precios de ayer."""

from dataclasses import dataclass
from datetime import date, timedelta

from .estocastico import Vela

# Hoy y ayer enteros, con margen por la hora.
HORAS = 3 * 24


@dataclass(frozen=True)
class Pivotes:
    ayer: date
    p: float
    r1: float
    r2: float
    r3: float
    s1: float
    s2: float
    s3: float
    ahora: float

    @property
    def niveles(self) -> list[tuple[str, float]]:
        """De arriba abajo."""
        return [
            ("R3", self.r3),
            ("R2", self.r2),
            ("R1", self.r1),
            ("P", self.p),
            ("S1", self.s1),
            ("S2", self.s2),
            ("S3", self.s3),
        ]

    @property
    def entre(self) -> tuple[str | None, str | None]:
        """Los nombres del nivel de encima y el de debajo del precio de ahora."""
        arriba = abajo = None
        for nombre, valor in self.niveles:
            if valor > self.ahora:
                arriba = nombre
            elif abajo is None:
                abajo = nombre
        return arriba, abajo


def calcular(velas: list[Vela], ahora: float, hoy: date) -> Pivotes | None:
    """Los clásicos, con la vela de ayer. None si ayer no hay precios o no se movió."""
    ayer = hoy - timedelta(days=1)
    vela = next((v for v in velas if v.dia == ayer), None)
    if vela is None or vela.alto == vela.bajo:
        return None
    alto, bajo, cierre = vela.alto, vela.bajo, vela.cierre
    p = (alto + bajo + cierre) / 3
    rango = alto - bajo
    return Pivotes(
        ayer,
        p,
        r1=2 * p - bajo,
        r2=p + rango,
        r3=alto + 2 * (p - bajo),
        s1=2 * p - alto,
        s2=p - rango,
        s3=bajo - 2 * (alto - p),
        ahora=ahora,
    )
