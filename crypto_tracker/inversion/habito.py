"""/habito: qué día y a qué hora sueles comprar, y si te sale más caro."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, time, timedelta

from .movimientos import Movimiento

DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

# (nombre, hora a la que acaba)
FRANJAS = (("madrugada", 6), ("mañana", 12), ("tarde", 20), ("noche", 24))

# Con menos no es una costumbre, es casualidad.
MINIMO = 5
MINIMO_GRUPO = 3
# Días con precio que pido de una semana para fiarme de su media.
MINIMO_SEMANA = 4


@dataclass(frozen=True)
class Grupo:
    nombre: str
    compras: int
    desvio: float | None  # % sobre la media de su semana. None si no lo sé
    comparadas: int


@dataclass(frozen=True)
class Habito:
    compras: int
    dias: list[Grupo]  # solo los que tienen alguna, de lunes a domingo
    horas: list[Grupo]
    sin_hora: int  # las apuntadas con fecha, que no dicen la hora
    sin_comparar: int

    @property
    def dia(self) -> Grupo | None:
        return _el_de_siempre(self.dias)

    @property
    def hora(self) -> Grupo | None:
        return _el_de_siempre(self.horas)


def _el_de_siempre(grupos: list[Grupo]) -> Grupo | None:
    """El que gana a los demás y junta al menos un tercio de las compras."""
    total = sum(g.compras for g in grupos)
    if total < MINIMO:
        return None
    primero, *otros = sorted(grupos, key=lambda g: -g.compras)
    if otros and otros[0].compras == primero.compras:
        return None
    return primero if primero.compras * 3 >= total else None


def calcular(
    lista: list[Movimiento], precios: dict[tuple[str, date], float]
) -> Habito | None:
    """precios es el de cada cripto cada día. None si no has comprado nada."""
    compras = [m for m in lista if m.tipo == "compra"]
    if not compras:
        return None
    desvios = {m.id: _desvio(m, precios) for m in compras}
    con_hora = [m for m in compras if _tiene_hora(m)]
    return Habito(
        compras=len(compras),
        dias=_agrupar(compras, DIAS, _dia, desvios),
        horas=_agrupar(con_hora, [n for n, _ in FRANJAS], _franja, desvios),
        sin_hora=len(compras) - len(con_hora),
        sin_comparar=sum(d is None for d in desvios.values()),
    )


def _agrupar(
    compras: list[Movimiento],
    nombres: tuple[str, ...] | list[str],
    cual: Callable[[Movimiento], str],
    desvios: dict[int, float | None],
) -> list[Grupo]:
    grupos = []
    for nombre in nombres:
        suyas = [m for m in compras if cual(m) == nombre]
        sabidos = [d for m in suyas if (d := desvios[m.id]) is not None]
        if suyas:
            media = sum(sabidos) / len(sabidos) if sabidos else None
            grupos.append(Grupo(nombre, len(suyas), media, len(sabidos)))
    return grupos


def _dia(m: Movimiento) -> str:
    return DIAS[m.cuando.astimezone().weekday()]


def _franja(m: Movimiento) -> str:
    hora = m.cuando.astimezone().hour
    return next(nombre for nombre, acaba in FRANJAS if hora < acaba)


def _tiene_hora(m: Movimiento) -> bool:
    # Con «el 01/12» se guardan a mediodía en punto, que no es cuando compraste.
    return m.cuando.astimezone().time() != time(12)


def _desvio(m: Movimiento, precios: dict[tuple[str, date], float]) -> float | None:
    """Lo que pagaste contra la media de esa semana, de lunes a domingo, en %."""
    if not m.coste or m.cantidad <= 0:
        return None
    dia = m.cuando.astimezone().date()
    lunes = dia - timedelta(days=dia.weekday())
    semana = [precios.get((m.coin_id, lunes + timedelta(days=i))) for i in range(7)]
    sabidos = [p for p in semana if p]
    if len(sabidos) < MINIMO_SEMANA:
        return None
    return (m.coste / m.cantidad / (sum(sabidos) / len(sabidos)) - 1) * 100
