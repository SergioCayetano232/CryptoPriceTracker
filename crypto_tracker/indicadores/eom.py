"""/eom: la facilidad de movimiento de Arms, cuánto se mueve el precio por cada
euro negociado."""

from dataclasses import dataclass

from .mfi import Dia

PERIODO = 14
# Uno para comparar el primero con el de antes y otro para saber cómo estaba ayer.
MINIMO = PERIODO + 2
# Más de lo justo: lo normal sale de comparar con unas semanas.
HORAS = 60 * 24
# Un cuarto más o menos que lo normal ya es moverse con soltura o costarle.
HOLGURA = 0.25


@dataclass(frozen=True)
class Eom:
    valor: float
    ayer: float
    # La media de lo que valía sin signo en el tramo: para saber si hoy es mucho.
    normal: float

    @property
    def lado(self) -> str:
        return "sube" if self.valor > 0 else "baja"

    @property
    def soltura(self) -> str:
        """'facil' si se mueve con más soltura de lo normal, 'cuesta' si con menos."""
        if abs(self.valor) > self.normal * (1 + HOLGURA):
            return "facil"
        if abs(self.valor) < self.normal * (1 - HOLGURA):
            return "cuesta"
        return "normal"

    @property
    def cruce(self) -> str | None:
        if self.ayer <= 0 < self.valor:
            return "sube"
        if self.ayer >= 0 > self.valor:
            return "baja"
        return None


def _dia(antes: Dia, d: Dia, volumen_medio: float) -> float:
    """Lo que se ha movido el centro del día, por lo ancho que fue y entre lo que
    se negoció. En % y en volúmenes normales, que en dinero no se lee."""
    medio, medio_antes = (d.alto + d.bajo) / 2, (antes.alto + antes.bajo) / 2
    distancia = (medio / medio_antes - 1) * 100
    rango = (d.alto - d.bajo) / medio * 100
    volumen = d.volumen / volumen_medio
    # Sin volumen no se puede dividir; un día así no dice nada.
    return distancia * rango / volumen if volumen else 0.0


def calcular(lista: list[Dia]) -> Eom | None:
    """None sin MINIMO días seguidos con precio y volumen."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    tramo = lista[inicio:]
    if len(tramo) < MINIMO:
        return None
    volumen_medio = sum(d.volumen for d in tramo) / len(tramo)
    dias = [_dia(a, d, volumen_medio) for a, d in zip(tramo, tramo[1:], strict=False)]
    medias = [
        sum(dias[i - PERIODO + 1 : i + 1]) / PERIODO
        for i in range(PERIODO - 1, len(dias))
    ]
    normal = sum(abs(m) for m in medias) / len(medias)
    return Eom(medias[-1], medias[-2], normal)
