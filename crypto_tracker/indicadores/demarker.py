"""/demarker: el DeMarker de Tom DeMark, si los techos y los suelos de cada día
empujan hacia arriba o hacia abajo, de 0 a 1."""

from dataclasses import dataclass

from .estocastico import Vela

PERIODO = 14
SOBRECOMPRA = 0.7
SOBREVENTA = 0.3

HORAS = 60 * 24
# Cada día se compara con el de antes, y uno más para saber cómo estaba ayer.
MINIMO = PERIODO + 2


@dataclass(frozen=True)
class DeMarker:
    valor: float
    ayer: float
    sube: int  # días que han hecho un techo más alto que el anterior
    baja: int  # y un suelo más bajo
    ahora: float

    @property
    def zona(self) -> str:
        if self.valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if self.valor <= SOBREVENTA else "media"

    @property
    def sale(self) -> str | None:
        """'de_baja' si ayer estaba en sobreventa y hoy no; 'de_alta' al revés."""
        if self.ayer <= SOBREVENTA < self.valor:
            return "de_baja"
        if self.ayer >= SOBRECOMPRA > self.valor:
            return "de_alta"
        return None


def _dem(tramo: list[Vela]) -> tuple[float, int, int]:
    arriba = [max(b.alto - a.alto, 0) for a, b in zip(tramo, tramo[1:], strict=False)]
    abajo = [max(a.bajo - b.bajo, 0) for a, b in zip(tramo, tramo[1:], strict=False)]
    total = sum(arriba) + sum(abajo)
    # Ni techos más altos ni suelos más bajos en dos semanas: en medio.
    valor = sum(arriba) / total if total else 0.5
    return valor, sum(x > 0 for x in arriba), sum(x > 0 for x in abajo)


def calcular(lista: list[Vela]) -> DeMarker | None:
    """None sin MINIMO días seguidos con precio. lista sale de estocastico.velas."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    valor, sube, baja = _dem(lista[-PERIODO - 1 :])
    ayer, _, _ = _dem(lista[-PERIODO - 2 : -1])
    return DeMarker(valor, ayer, sube, baja, lista[-1].cierre)
