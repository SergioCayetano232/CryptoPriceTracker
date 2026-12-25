"""/pvt: el precio por volumen acumulado. Como el OBV, pero cada día suma según
cuánto se ha movido, no solo si ha subido o bajado."""

from dataclasses import dataclass

from .obv import Dia

DIAS = 30
HORAS = (DIAS + 2) * 24
# Lo que se aparta el PVT del precio antes de decir que el volumen pesa a un lado.
MARGEN = 2.0


@dataclass(frozen=True)
class Pvt:
    cambio: float  # el precio en los DIAS días, en %
    # Lo mismo, pero contando cada día por lo negociado: un día con el doble de
    # volumen pesa el doble. Si da más que el precio, las subidas llevan más volumen.
    pesado: float
    # La suma de lo que cambia cada día sin pesar: con esto se compara, que el
    # cambio del tramo va compuesto y no cuadraría ni con el mismo volumen siempre.
    suma: float
    serie: list[float]  # el acumulado de cada día, para la rayita

    @property
    def lectura(self) -> str:
        """acompaña, sin_fuerza (sube y el volumen no), aguanta (baja y se compra)
        o igual."""
        diferencia = self.pesado - self.suma
        if abs(diferencia) < MARGEN:
            return "igual"
        if self.cambio >= 0:
            return "acompaña" if diferencia > 0 else "sin_fuerza"
        return "aguanta" if diferencia > 0 else "acompaña"


def calcular(lista: list[Dia], n: int = DIAS) -> Pvt | None:
    """None si no hay n + 1 días seguidos con precio y volumen."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:][-(n + 1) :]
    if len(lista) < n + 1:
        return None
    medio = sum(d.volumen for d in lista[1:]) / n
    serie, suma = [0.0], 0.0
    for antes, d in zip(lista, lista[1:], strict=False):
        dia = (d.cierre / antes.cierre - 1) * 100
        serie.append(serie[-1] + dia * d.volumen / medio)
        suma += dia
    cambio = (lista[-1].cierre / lista[0].cierre - 1) * 100
    return Pvt(cambio, serie[-1], suma, serie)
