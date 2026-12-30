"""/acumulacion: si compran o venden por debajo de lo que hace el precio."""

from dataclasses import dataclass

from .chaikin import NEUTRO, peso
from .mfi import Dia

DIAS = 30
# Los últimos, para ver si está cambiando de lado.
SEMANA = 7
HORAS = (DIAS + 2) * 24


@dataclass(frozen=True)
class Acumulacion:
    cambio: float  # el precio en los DIAS días, en %
    total: float  # de -1 (todo se vende) a 1 (todo se compra)
    semana: float  # lo mismo, solo los últimos SEMANA días
    serie: list[float]  # la línea, acumulada día a día

    @property
    def lectura(self) -> str:
        """acompaña, reparten (sube y se vende), acumulan (baja y se compra), igual."""
        lado = _lado(self.total)
        if lado == "igual":
            return "igual"
        if (self.cambio >= 0) == (lado == "compra"):
            return "acompaña"
        return "reparten" if self.cambio >= 0 else "acumulan"

    @property
    def gira(self) -> str | None:
        """'compra' o 'venta' si la última semana va al revés que el mes."""
        ahora, antes = _lado(self.semana), _lado(self.total)
        return ahora if {ahora, antes} == {"compra", "venta"} else None


def _lado(valor: float) -> str:
    if valor >= NEUTRO:
        return "compra"
    return "venta" if valor <= -NEUTRO else "igual"


def calcular(lista: list[Dia], n: int = DIAS) -> Acumulacion | None:
    """None sin n + 1 días seguidos con precio y volumen, o con un precio al día."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:][-(n + 1) :]
    if len(lista) < n + 1 or all(d.alto == d.bajo for d in lista):
        return None
    dias = lista[1:]
    entra = [peso(d) * d.volumen for d in dias]
    serie = [0.0]
    for x in entra:
        serie.append(serie[-1] + x)
    return Acumulacion(
        cambio=(lista[-1].cierre / lista[0].cierre - 1) * 100,
        total=sum(entra) / sum(d.volumen for d in dias),
        semana=sum(entra[-SEMANA:]) / sum(d.volumen for d in dias[-SEMANA:]),
        serie=serie,
    )
