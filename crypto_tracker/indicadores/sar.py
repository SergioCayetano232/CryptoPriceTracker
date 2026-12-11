"""/sar: el Parabolic SAR, un stop que se va acercando al precio cada día."""

from dataclasses import dataclass
from datetime import date

from .estocastico import Vela

# Los de Wilder: empieza en 0,02, sube 0,02 con cada máximo nuevo, hasta 0,2.
PASO = 0.02
TOPE = 0.2

HORAS = 90 * 24
# Con menos, el primer giro aún depende de por dónde lo hice empezar.
MINIMO = 20


@dataclass(frozen=True)
class Sar:
    sar: float  # el stop para mañana
    sube: bool
    ahora: float
    desde: date  # el día que se dio la vuelta por última vez
    dias_giro: int  # cuántos días hace
    giro: bool  # False si va así desde el primer día guardado: puede venir de antes
    extremo: float  # lo más alto (o bajo) desde el giro
    dias: int

    @property
    def distancia(self) -> float:
        """Lo que tiene que moverse el precio para darle la vuelta, en %."""
        return abs(self.ahora / self.sar - 1) * 100


def calcular(lista: list[Vela]) -> Sar | None:
    """None sin MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None

    # Arranco hacia donde fue el segundo día, con el stop en la otra punta del primero.
    sube = lista[1].cierre >= lista[0].cierre
    sar = lista[0].bajo if sube else lista[0].alto
    extremo = lista[1].alto if sube else lista[1].bajo
    af = PASO
    giro, girado = lista[1].dia, False
    for i in range(2, len(lista)):
        v, ayer, anteayer = lista[i], lista[i - 1], lista[i - 2]
        sar = sar + af * (extremo - sar)
        # El stop nunca entra en las dos velas de antes: si no, saltaría solo.
        if sube:
            sar = min(sar, ayer.bajo, anteayer.bajo)
        else:
            sar = max(sar, ayer.alto, anteayer.alto)

        if (sube and v.bajo < sar) or (not sube and v.alto > sar):
            # Se da la vuelta: el stop pasa a la otra punta de lo que ha hecho.
            sube = not sube
            sar, extremo, af, giro = extremo, (v.alto if sube else v.bajo), PASO, v.dia
            girado = True
            continue
        if (sube and v.alto > extremo) or (not sube and v.bajo < extremo):
            extremo = v.alto if sube else v.bajo
            af = min(TOPE, af + PASO)

    # El de mañana: con lo de hoy ya cerrado.
    manana = sar + af * (extremo - sar)
    ultimas = lista[-2:]
    if sube:
        manana = min(manana, *(v.bajo for v in ultimas))
    else:
        manana = max(manana, *(v.alto for v in ultimas))
    hoy = lista[-1]
    return Sar(
        sar=manana,
        sube=sube,
        ahora=hoy.cierre,
        desde=giro,
        dias_giro=(hoy.dia - giro).days,
        giro=girado,
        extremo=extremo,
        dias=len(lista),
    )
