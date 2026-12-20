"""/miedo: el indice de miedo y codicia del mercado cripto, de alternative.me."""

from dataclasses import dataclass
from datetime import date, datetime, timezone

import requests

URL = "https://api.alternative.me/fng/"
TIMEOUT = 15

# Hoy, ayer, hace una semana y hace un mes: para ver hacia donde va.
DIAS = 31

NOMBRES = {
    "extreme fear": ("😱", "Miedo extremo"),
    "fear": ("😟", "Miedo"),
    "neutral": ("😐", "Neutral"),
    "greed": ("😏", "Codicia"),
    "extreme greed": ("🤑", "Codicia extrema"),
}


# Dónde acaba cada zona, como las corta alternative.me.
ZONAS = (
    (25, "Miedo extremo"),
    (46, "Miedo"),
    (54, "Neutral"),
    (75, "Codicia"),
    (100, "Codicia extrema"),
)

# Con menos días la gráfica no cuenta nada que no diga ya /miedo.
MINIMO = 7


class MiedoError(Exception):
    """No se pudo leer el indice."""


@dataclass(frozen=True)
class Indice:
    valor: int  # 0 es panico, 100 euforia
    clase: str  # tal cual lo da la API, en ingles
    dia: date


def pedir() -> list[Indice]:
    """Los ultimos dias, el de hoy primero. No gasta cuota de CoinGecko."""
    return historico(DIAS)


def historico(dias: int) -> list[Indice]:
    """Como pedir, pero tirando hacia atrás lo que haga falta (para /sesgo)."""
    try:
        respuesta = requests.get(URL, params={"limit": dias}, timeout=TIMEOUT)
        respuesta.raise_for_status()
        datos = respuesta.json()
    except requests.RequestException as e:
        raise MiedoError(f"alternative.me no contesta: {e}") from e
    except ValueError as e:
        raise MiedoError("alternative.me devolvio algo que no es JSON") from e
    return leer(datos)


def leer(datos) -> list[Indice]:
    filas = datos.get("data") if isinstance(datos, dict) else None
    lista = []
    for f in filas if isinstance(filas, list) else []:
        if not isinstance(f, dict):
            continue
        # Los numeros vienen como texto: "64", "1791590400".
        try:
            valor = int(f["value"])
            dia = datetime.fromtimestamp(int(f["timestamp"]), timezone.utc).date()
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
        if 0 <= valor <= 100:
            lista.append(Indice(valor, str(f.get("value_classification") or ""), dia))
    return lista


def nombre(indice: Indice) -> tuple[str, str]:
    """(emoji, nombre en español). Si la API se inventa otra clase, va tal cual."""
    return NOMBRES.get(indice.clase.lower(), ("📊", indice.clase or "Sin nombre"))


def hace(lista: list[Indice], dias: int) -> Indice | None:
    """El de hace tantos dias contando desde el primero, si vino."""
    if not lista:
        return None
    buscado = lista[0].dia.toordinal() - dias
    return next((i for i in lista if i.dia.toordinal() == buscado), None)


@dataclass(frozen=True)
class Tramo:
    """Un trozo de historia del índice, del día más viejo al de hoy."""

    dias: list[Indice]

    @property
    def hoy(self) -> Indice:
        return self.dias[-1]

    @property
    def media(self) -> float:
        return sum(i.valor for i in self.dias) / len(self.dias)

    @property
    def bajo(self) -> Indice:
        # Si se repite, el último: "hace dos días" dice más que "hace tres meses".
        return min(reversed(self.dias), key=lambda i: i.valor)

    @property
    def alto(self) -> Indice:
        return max(reversed(self.dias), key=lambda i: i.valor)

    def en(self, clase: str) -> int:
        """Cuántos días estuvo en esa zona, con el nombre de la API."""
        return sum(i.clase.lower() == clase for i in self.dias)


def tramo(lista: list[Indice]) -> Tramo | None:
    """Del más viejo al de hoy. None si no hay con qué dibujar."""
    ordenados = sorted(lista, key=lambda i: i.dia)
    return Tramo(ordenados) if len(ordenados) >= 2 else None
