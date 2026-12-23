"""/ultimate: el oscilador de Williams, que mira 7, 14 y 28 días a la vez."""

from dataclasses import dataclass

from .estocastico import Vela

PERIODOS = (7, 14, 28)
# La semana pesa cuatro veces y el mes una: lo de hace poco manda más.
PESOS = (4, 2, 1)
SOBRECOMPRA = 70
SOBREVENTA = 30
# Uno para el cierre de antes del primer día y otro para saber cómo estaba ayer.
MINIMO = PERIODOS[-1] + 2
HORAS = (MINIMO + 2) * 24


@dataclass(frozen=True)
class Ultimate:
    valor: float  # de 0 a 100
    ayer: float
    medias: tuple[float, float, float]  # lo de 7, 14 y 28 días por separado

    @property
    def zona(self) -> str:
        # Redondeado, como se enseña: un 69,7 sale «70» y tiene que decir sobrecompra.
        valor = round(self.valor)
        if valor >= SOBRECOMPRA:
            return "alta"
        return "baja" if valor <= SOBREVENTA else "media"


def _empuje(v: Vela, cierre_antes: float) -> tuple[float, float]:
    """Lo que cierra por encima de su suelo y lo que mide el día, salto incluido."""
    suelo = min(v.bajo, cierre_antes)
    return v.cierre - suelo, max(v.alto, cierre_antes) - suelo


def _valor(tramo: list[Vela]) -> tuple[float, tuple[float, float, float]]:
    pares = [
        _empuje(v, antes.cierre) for antes, v in zip(tramo, tramo[1:], strict=False)
    ]
    medias = []
    for n in PERIODOS:
        empuje = sum(e for e, _ in pares[-n:])
        rango = sum(r for _, r in pares[-n:])
        # Sin moverse nada, ni arriba ni abajo: en medio.
        medias.append(empuje / rango if rango else 0.5)
    valor = 100 * sum(p * m for p, m in zip(PESOS, medias, strict=True)) / sum(PESOS)
    return valor, (medias[0], medias[1], medias[2])


def calcular(lista: list[Vela]) -> Ultimate | None:
    """None sin MINIMO días seguidos con precio, o con uno solo cada día."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    # Con un precio al día solo cuenta el salto entre cierres: no es lo mismo.
    if all(v.alto == v.bajo for v in lista[-MINIMO:]):
        return None
    valor, medias = _valor(lista[-PERIODOS[-1] - 1 :])
    ayer, _ = _valor(lista[-PERIODOS[-1] - 2 : -1])
    return Ultimate(valor, ayer, medias)
