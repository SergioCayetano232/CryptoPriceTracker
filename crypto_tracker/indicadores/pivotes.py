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


CAMARILLA = "camarilla"
# Los de Nick Scott: el rango de ayer por 1,1, partido entre estos.
PARTES = (12, 6, 4, 2)


@dataclass(frozen=True)
class Camarilla:
    ayer: date
    cierre: float  # el de ayer, que es el centro
    r: tuple[float, float, float, float]  # de R1 a R4
    s: tuple[float, float, float, float]
    ahora: float

    @property
    def niveles(self) -> list[tuple[str, float]]:
        """De arriba abajo."""
        arriba = [(f"R{i}", v) for i, v in reversed(list(enumerate(self.r, 1)))]
        abajo = [(f"S{i}", v) for i, v in enumerate(self.s, 1)]
        return arriba + abajo

    @property
    def zona(self) -> str:
        """'fuera-arriba' pasado R4, 'fuera-abajo' pasado S4, 'rango' entre S3 y R3
        y 'borde' en medio."""
        if self.ahora > self.r[3]:
            return "fuera-arriba"
        if self.ahora < self.s[3]:
            return "fuera-abajo"
        if self.s[2] <= self.ahora <= self.r[2]:
            return "rango"
        return "borde"


def camarilla_pedida(argumento: str) -> tuple[bool, str]:
    """'btc camarilla' -> (True, 'btc'). Da igual dónde vaya la palabra."""
    partes = argumento.split()
    resto = [p for p in partes if p.lower() != CAMARILLA]
    return len(resto) < len(partes), " ".join(resto)


def camarilla(velas: list[Vela], ahora: float, hoy: date) -> Camarilla | None:
    """Como calcular, pero los niveles salen del cierre y van mucho más juntos."""
    ayer = hoy - timedelta(days=1)
    vela = next((v for v in velas if v.dia == ayer), None)
    if vela is None or vela.alto == vela.bajo:
        return None
    r1, r2, r3, r4 = (vela.cierre + (vela.alto - vela.bajo) * 1.1 / k for k in PARTES)
    s1, s2, s3, s4 = (vela.cierre - (vela.alto - vela.bajo) * 1.1 / k for k in PARTES)
    return Camarilla(ayer, vela.cierre, (r1, r2, r3, r4), (s1, s2, s3, s4), ahora)
