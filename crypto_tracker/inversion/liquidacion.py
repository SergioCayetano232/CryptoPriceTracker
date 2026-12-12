"""/liquidacion: a qué precio te liquidan una posición con apalancamiento."""

import re
from dataclasses import dataclass

from ..avisos.puntuales import numero
from ..nucleo.simbolos import a_id

EJEMPLO = "/liquidacion btc x10"
# Lo que pide Binance de margen de mantenimiento en el primer tramo de bitcoin.
# Cada exchange y cada tramo tiene el suyo, pero va casi siempre por ahí.
MANTENIMIENTO = 0.4
MAX = 125
# El aviso salta cuando ya ha hecho tres cuartos del camino hacia la liquidación:
# con x100 el camino entero es un 0,6 %, así que un % fijo no serviría.
AVISO = 0.75

LARGO = {"largo", "long", "compra"}
CORTO = {"corto", "short", "venta"}
AVISA = {"avisa", "avisame", "avísame", "aviso"}


class LiquidacionError(Exception):
    """Lo que escribiste en /liquidacion no se entiende."""


@dataclass(frozen=True)
class Peticion:
    coin_id: str
    apalancamiento: float
    largo: bool = True
    entrada: float | None = None  # None: al precio de ahora
    avisa: bool = False


@dataclass(frozen=True)
class Liquidacion:
    coin_id: str
    apalancamiento: float
    largo: bool
    entrada: float
    precio: float  # el de ahora

    @property
    def aguanta(self) -> float:
        """Lo que puede ir en contra desde la entrada, en %."""
        return 100 / self.apalancamiento - MANTENIMIENTO

    @property
    def liquida(self) -> float:
        lado = -1 if self.largo else 1
        return self.entrada * (1 + lado * self.aguanta / 100)

    @property
    def falta(self) -> float:
        """Lo que tiene que moverse desde ahora para liquidarte, en %."""
        return (self.liquida / self.precio - 1) * 100

    @property
    def liquidado(self) -> bool:
        if self.largo:
            return self.precio <= self.liquida
        return self.precio >= self.liquida

    @property
    def aviso(self) -> float:
        return self.entrada + (self.liquida - self.entrada) * AVISO

    @property
    def pasado_aviso(self) -> bool:
        """Ya está más cerca de la liquidación que el aviso: no saltaría nunca."""
        if self.largo:
            return self.precio <= self.aviso
        return self.precio >= self.aviso


def interpretar(argumento: str) -> Peticion:
    """'btc x10', 'eth 5x corto @3000 avisa'... La cripto va siempre delante."""
    partes = [p for p in argumento.lower().split() if p not in {"€", "$", "£"}]
    if len(partes) < 2:
        raise LiquidacionError(
            f"Dime la cripto y el apalancamiento: {EJEMPLO}. Para un corto, "
            "/liquidacion btc x10 corto; con otro precio de entrada, @60000"
        )
    coin_id = a_id(partes.pop(0))
    apalancamiento, largo, entrada, avisa = None, True, None, False
    for parte in partes:
        veces = re.fullmatch(r"x(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)x", parte)
        if veces:
            apalancamiento = numero(veces.group(1) or veces.group(2))
        elif parte in LARGO:
            largo = True
        elif parte in CORTO:
            largo = False
        elif parte in AVISA:
            avisa = True
        elif parte.startswith("@") and numero(parte[1:]):
            entrada = numero(parte[1:])
        else:
            raise LiquidacionError(
                f"No entiendo '{parte}'. Va así: /liquidacion btc x10 corto @60000 "
                "avisa (lo de detrás de x10, si quieres)"
            )
    if apalancamiento is None:
        raise LiquidacionError(f"¿Con cuánto apalancamiento? Así: {EJEMPLO}")
    if not 1 < apalancamiento <= MAX:
        raise LiquidacionError(
            f"El apalancamiento va de x1 a x{MAX}, y con x1 no te liquidan: "
            "es como comprar"
        )
    return Peticion(coin_id, apalancamiento, largo, entrada, avisa)


def calcular(p: Peticion, precio: float) -> Liquidacion:
    return Liquidacion(
        p.coin_id,
        p.apalancamiento,
        p.largo,
        p.entrada if p.entrada is not None else precio,
        precio,
    )
