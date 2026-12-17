"""/limite: lo que te permites meter al mes en compras, y el aviso al pasarte."""

from dataclasses import dataclass
from datetime import date

from ..avisos.puntuales import numero
from .movimientos import Movimiento

EJEMPLO = "/limite 300"

# A partir de aquí la compra ya avisa de lo que queda, antes de pasarse.
CERCA = 80

VER = "ver"
QUITAR = "quitar"
PONER = "poner"


class LimiteError(Exception):
    """Lo que escribiste en /limite no se entiende."""


@dataclass(frozen=True)
class Limite:
    limite: float
    gastado: float  # lo comprado este mes

    @property
    def falta(self) -> float:
        """Lo que queda hasta el límite. Negativo si te has pasado."""
        return self.limite - self.gastado

    @property
    def hecho(self) -> float:
        return self.gastado / self.limite * 100

    @property
    def pasado(self) -> bool:
        return self.gastado > self.limite

    @property
    def cerca(self) -> bool:
        return not self.pasado and self.hecho >= CERCA


def interpretar(argumento: str) -> tuple[str, float | None]:
    """'' -> ver, 'no' -> quitar, '300' -> poner 300."""
    partes = [p for p in argumento.lower().split() if p not in {"€", "$", "£"}]
    if not partes:
        return VER, None
    if partes in (["no"], ["quitar"], ["off"]):
        return QUITAR, None
    cifra = numero(partes[0]) if len(partes) == 1 else None
    if cifra is None or cifra <= 0:
        raise LimiteError(
            f"Escríbelo así: {EJEMPLO} (lo que te permites comprar al mes). "
            "/limite no lo quita"
        )
    return PONER, cifra


def gastado(movimientos: list[Movimiento], hoy: date) -> float:
    """Lo que has metido en compras este mes, en la hora de aquí."""
    # Las recompensas no cuentan: no sale dinero de tu bolsillo.
    return sum(
        m.coste
        for m in movimientos
        if m.tipo == "compra"
        and m.coste
        and (m.cuando.astimezone().year, m.cuando.astimezone().month)
        == (hoy.year, hoy.month)
    )


def _mes(m: Movimiento) -> tuple[int, int]:
    local = m.cuando.astimezone()
    return local.year, local.month


# Con dos meses seguidos aún no es costumbre, y felicitar por eso queda raro.
RACHA_MINIMA = 3


def racha_meses(movimientos: list[Movimiento], hoy: date) -> int:
    """Cuántos meses seguidos llevas comprando, contando este. 0 si este no."""
    meses = {_mes(m) for m in movimientos if m.tipo == "compra"}
    año, mes = hoy.year, hoy.month
    racha = 0
    while (año, mes) in meses:
        racha += 1
        año, mes = (año, mes - 1) if mes > 1 else (año - 1, 12)
    return racha


def primera_del_mes(movimientos: list[Movimiento], numero: int, hoy: date) -> bool:
    """Si la compra número es la única de este mes: solo entonces crece la racha."""
    este = (hoy.year, hoy.month)
    del_mes = [m.id for m in movimientos if m.tipo == "compra" and _mes(m) == este]
    return del_mes == [numero]
