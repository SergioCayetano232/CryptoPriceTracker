"""/kdj: el estocástico de las webs chinas, con una tercera línea, la J, que se
adelanta a las otras dos y se sale de 0 a 100."""

from dataclasses import dataclass

from .estocastico import Vela

PERIODO = 9
# K y D arrancan en 50 y van cogiendo un tercio de cada día: con diez días más
# ya no se nota de dónde salieron.
MINIMO = PERIODO + 10
HORAS = 60 * 24
ALTO = 80
BAJO = 20
PLANO = 1e-9


@dataclass(frozen=True)
class Kdj:
    k: float
    d: float
    j: float
    ayer_k: float
    ayer_d: float
    techo: float
    suelo: float
    ahora: float

    @property
    def zona(self) -> str:
        """Por la J, que es la que se sale primero."""
        if self.j > 100:
            return "alta"
        return "baja" if self.j < 0 else "media"

    @property
    def cruce(self) -> str | None:
        """'oro' si hoy la K ha pasado por encima de la D, 'muerte' al revés."""
        antes = self.ayer_k - self.ayer_d
        hoy = self.k - self.d
        if antes <= PLANO and hoy > PLANO:
            return "oro"
        if antes >= -PLANO and hoy < -PLANO:
            return "muerte"
        return None

    @property
    def fuerte(self) -> bool:
        """El cruce cuenta más si pasa en la punta: el de oro abajo, el otro arriba."""
        if self.cruce == "oro":
            return self.d < BAJO
        return self.cruce == "muerte" and self.d > ALTO


def calcular(lista: list[Vela]) -> Kdj | None:
    """None sin MINIMO días seguidos con precio. lista sale de estocastico.velas."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    k = d = ayer_k = ayer_d = 50.0
    for i in range(PERIODO - 1, len(lista)):
        tramo = lista[i - PERIODO + 1 : i + 1]
        techo = max(v.alto for v in tramo)
        suelo = min(v.bajo for v in tramo)
        rsv = (
            50.0
            if techo == suelo
            else (lista[i].cierre - suelo) / (techo - suelo) * 100
        )
        ayer_k, ayer_d = k, d
        k = (2 * k + rsv) / 3
        d = (2 * d + k) / 3
    return Kdj(k, d, 3 * k - 2 * d, ayer_k, ayer_d, techo, suelo, lista[-1].cierre)
