"""/dia: a cuánto estaba una cripto un día concreto."""

import re
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta

from ..nucleo.periodo import MAXIMO, es_tramo
from ..nucleo.simbolos import a_id

EJEMPLO = "/dia bitcoin 01/09"
EJEMPLO_TRAMO = "/historico bitcoin 01/11 15/11"

HORAS = MAXIMO

_FECHA = re.compile(r"(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2}|\d{4}))?")

PALABRAS = {"hoy": 0, "ayer": 1, "anteayer": 2}


class DiaError(Exception):
    """Lo que escribiste en /dia no se entiende."""


@dataclass(frozen=True)
class Dia:
    fecha: date
    apertura: float
    cierre: float  # el último del día, o el de ahora si es hoy
    maximo: float
    minimo: float
    ahora: float

    @property
    def en_el_dia(self) -> float:
        return (self.cierre / self.apertura - 1) * 100

    @property
    def desde(self) -> float:
        return (self.ahora / self.cierre - 1) * 100


def leer_fecha(texto: str, hoy: date) -> date | None:
    """'01/09', '1-9-2025', 'ayer'... None si no parece una fecha."""
    texto = texto.lower()
    if texto in PALABRAS:
        return hoy - timedelta(days=PALABRAS[texto])
    encaja = _FECHA.fullmatch(texto)
    if not encaja:
        return None

    dia, mes, año = encaja.groups()
    try:
        if año:
            return date(int(año) + (2000 if len(año) == 2 else 0), int(mes), int(dia))
        fecha = date(hoy.year, int(mes), int(dia))
    except ValueError:
        raise DiaError(f"El {texto} no existe en el calendario") from None
    # Sin año, si aún no ha llegado este año es que hablas del pasado.
    return fecha if fecha <= hoy else fecha.replace(year=hoy.year - 1)


# Para poder escribirlo como se dice: "btc del 01/11 al 15/11".
_ENTRE_FECHAS = {"de", "del", "desde", "el", "al", "a", "hasta", "entre", "y"}


def separar_tramo(argumento: str, hoy: date) -> tuple[str, tuple[date, date] | None]:
    """'btc 01/11 15/11' -> ('btc', (1 nov, 15 nov)). Con una sola, hasta hoy."""
    fechas, resto = [], []
    for parte in argumento.split():
        # "1.5" ya valía como hora y media; que no pase a ser el 1 de mayo.
        fecha = None if es_tramo(parte) else leer_fecha(parte, hoy)
        (resto if fecha is None else fechas).append((parte, fecha))
    if not fechas:
        return argumento, None
    nombres = [p for p, _ in resto if p.lower() not in _ENTRE_FECHAS]
    if len(fechas) > 2 or len(nombres) > 1:
        raise DiaError(f"Escríbelo así: {EJEMPLO_TRAMO}")

    texto, desde = fechas[0]
    hasta = fechas[1][1] if len(fechas) == 2 else hoy
    if max(desde, hasta) > hoy:
        raise DiaError("Ese día todavía no ha llegado")
    # "15/12 05/01" en pleno diciembre: el primero es el del año pasado.
    if desde > hasta and len(re.split(r"[/.-]", texto)) == 2:
        desde = leer_fecha(f"{texto}/{desde.year - 1}", hoy)
    if desde > hasta:
        raise DiaError("La primera fecha tiene que ser la de antes")
    if (hoy - desde).days > HORAS // 24:
        raise DiaError("Como mucho hasta hace un año")
    return " ".join(nombres), (desde, hasta)


def nombre_tramo(desde: date, hasta: date, hoy: date) -> str:
    def dia(d: date) -> str:
        return f"{d:%d/%m}" if desde.year == hoy.year else f"{d:%d/%m/%Y}"

    if desde == hasta:
        return f"el {dia(desde)}"
    if hasta == hoy:
        return f"desde el {dia(desde)}"
    return f"del {dia(desde)} al {dia(hasta)}"


def interpretar(argumento: str, hoy: date) -> tuple[str, date]:
    """'bitcoin 01/09' -> ('bitcoin', date). Sin cripto, ''."""
    partes = argumento.split()
    fecha = leer_fecha(partes.pop(), hoy) if partes else None
    if fecha is None or len(partes) > 1:
        raise DiaError(f"Escríbelo así: {EJEMPLO} (o ayer)")
    if fecha > hoy:
        raise DiaError("Ese día todavía no ha llegado")
    return (a_id(partes[0]) if partes else ""), fecha


def calcular(serie: list[tuple[datetime, float]], fecha: date) -> Dia | None:
    """None si no hay precios de ese día. serie va del más viejo al más nuevo."""
    del_dia = [p for cuando, p in serie if cuando.astimezone().date() == fecha]
    if not del_dia:
        return None
    return Dia(fecha, del_dia[0], del_dia[-1], max(del_dia), min(del_dia), serie[-1][1])


def cercano(serie: list[tuple[datetime, float]], fecha: date) -> date | None:
    """El día con precios más cerca del que pides, para sugerirlo."""
    dias = {cuando.astimezone().date() for cuando, _ in serie}
    # Con empate, el de antes: suele ser lo que se busca.
    return min(dias, key=lambda d: (abs((d - fecha).days), d), default=None)


# Más atrás, el plan gratis de CoinGecko ya no da precios.
UN_AÑO = 365


def dias_a_pedir(fecha: date, hoy: date) -> int:
    """Lo que hay que pedirle a CoinGecko para que llegue a ese día."""
    # Uno de más: con el día justo, las primeras horas se quedan fuera.
    return (hoy - fecha).days + 1


def de_coingecko(serie: list[tuple[datetime, float]], fecha: date) -> Dia | None:
    """Como calcular, con lo bajado de CoinGecko cuando no hay nada guardado."""
    d = calcular(serie, fecha)
    if d is None or d.maximo != d.minimo:
        return d
    # De hace más de 90 días da uno al día, a las 00:00 UTC: es como abrió. Cerró
    # a lo que marca el siguiente.
    cierre = next((p for c, p in serie if c.astimezone().date() > fecha), d.cierre)
    return replace(d, apertura=cierre, cierre=cierre, maximo=cierre, minimo=cierre)
