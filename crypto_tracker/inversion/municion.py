"""/municion: lo que tienes en estables y cuánto comprarías con ello si cae."""

from dataclasses import dataclass

from ..avisos.estables import ESTABLES
from .cartera import Valor

BITCOIN = "bitcoin"
CAIDAS = (0, 10, 20, 30)


@dataclass(frozen=True)
class Disparo:
    caida: int  # en %, 0 es comprar hoy
    precio: float
    compras: float
    medio: float | None  # tu precio medio después. None si no sé el de ahora


@dataclass(frozen=True)
class Municion:
    coin_id: str
    estables: list[Valor]
    cartera: float
    medio: float | None  # el de ahora; None si no la tienes o no sé lo que costó
    disparos: list[Disparo]

    @property
    def total(self) -> float:
        return sum(v.valor for v in self.estables)

    @property
    def porcentaje(self) -> float:
        return self.total / self.cartera * 100


def calcular(valores: list[Valor], coin_id: str, precio: float) -> Municion | None:
    """None si no tienes nada en estables."""
    estables = [v for v in valores if v.coin_id in ESTABLES and v.valor > 0]
    if not estables:
        return None
    estables.sort(key=lambda v: -v.valor)
    dinero = sum(v.valor for v in estables)
    suya = next((v for v in valores if v.coin_id == coin_id), None)
    medio = suya.precio_medio if suya else None
    disparos = []
    for caida in CAIDAS:
        baja = precio * (1 - caida / 100)
        compras = dinero / baja
        despues = None
        if medio:
            despues = (suya.invertido + dinero) / (suya.cantidad + compras)
        disparos.append(Disparo(caida, baja, compras, despues))
    todo = sum(v.valor for v in valores)
    return Municion(coin_id, estables, todo, medio, disparos)
