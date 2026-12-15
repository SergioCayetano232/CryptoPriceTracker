"""La fecha de una /compra o /venta que apuntas tarde: 'el 01/12' o 'ayer'."""

from datetime import date, datetime, time, timezone

from ..avisos.puntuales import numero
from ..indicadores.dia import DiaError, leer_fecha
from .comision import PALABRAS
from .movimientos import MovimientoError

SUELTAS = ("ayer", "anteayer")


def separar(argumento: str, hoy: date) -> tuple[str, date | None]:
    """'btc 0.01 600 el 01/12 por el halving' -> ('btc 0.01 600 por el halving', fecha).

    Solo detrás de los números (y de la comisión): más allá ya es la nota, y
    «lo vendo el 25/12» no es cuándo lo compraste.
    """
    partes = argumento.split()
    i = 2
    if len(partes) > i and numero(partes[i].removeprefix("@")) is not None:
        i += 1
    for donde in (i, i + 2):
        if donde > i and (len(partes) <= i or partes[i].lower() not in PALABRAS):
            break
        fecha, ocupa = _leer(partes[donde : donde + 2], hoy)
        if fecha is None:
            continue
        if fecha > hoy:
            raise MovimientoError("Ese día todavía no ha llegado.")
        return " ".join(partes[:donde] + partes[donde + ocupa :]), fecha
    return argumento, None


def _leer(partes: list[str], hoy: date) -> tuple[date | None, int]:
    """(la fecha, cuántas palabras ocupa)."""
    try:
        if partes and partes[0].lower() in SUELTAS:
            return leer_fecha(partes[0], hoy), 1
        if len(partes) == 2 and partes[0].lower() == "el":
            return leer_fecha(partes[1], hoy), 2
    except DiaError as e:
        raise MovimientoError(f"{e}.") from None
    return None, 0


def momento(fecha: date | None, hoy: date) -> datetime | None:
    """A mediodía, que no sé la hora. None si es hoy: vale la de ahora."""
    if fecha is None or fecha == hoy:
        return None
    return datetime.combine(fecha, time(12)).astimezone(timezone.utc)
