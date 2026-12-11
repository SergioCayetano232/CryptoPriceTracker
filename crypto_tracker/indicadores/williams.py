"""/williams: el %R de Williams, si cierra cerca del techo o del suelo de 14 días."""

from dataclasses import dataclass

from .estocastico import Vela

PERIODO = 14
# Va de 0 (en el techo) a -100 (en el suelo), al revés que el estocástico.
SOBRECOMPRA = -20
SOBREVENTA = -80

HORAS = 60 * 24
# Uno más, para saber de dónde venía ayer.
MINIMO = PERIODO + 1


@dataclass(frozen=True)
class Williams:
    valor: float
    ayer: float
    techo: float
    suelo: float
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


def _r(tramo: list[Vela]) -> tuple[float, float, float]:
    techo = max(v.alto for v in tramo)
    suelo = min(v.bajo for v in tramo)
    # Sin moverse nada en dos semanas, ni arriba ni abajo: en medio.
    if techo == suelo:
        return -50.0, techo, suelo
    return (techo - tramo[-1].cierre) / (techo - suelo) * -100, techo, suelo


def calcular(lista: list[Vela]) -> Williams | None:
    """None sin MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    valor, techo, suelo = _r(lista[-PERIODO:])
    ayer, _, _ = _r(lista[-PERIODO - 1 : -1])
    return Williams(valor, ayer, techo, suelo, lista[-1].cierre)
