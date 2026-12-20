"""/top: las que mas suben y las que mas bajan entre las mas grandes."""

import math
from dataclasses import dataclass

# Fuera de las 100 primeras hay mucha moneda pequeña que hace +80% un dia
# cualquiera y se comeria la lista.
ENTRE = 100
CUANTAS = 5

# Los tramos que da CoinGecko en la misma consulta. El de siempre, el primero.
TRAMOS = {
    "24h": "hoy",
    "1h": "en la última hora",
    "7d": "en 7 días",
    "30d": "en 30 días",
}
_OTROS = {
    "": "24h",
    "hoy": "24h",
    "1d": "24h",
    "semana": "7d",
    "mes": "30d",
    "1sem": "7d",
}
EJEMPLO = "/top 7d"


class TopError(Exception):
    """El tramo de /top no es de los que hay."""


def interpretar(argumento: str) -> str:
    """'' -> '24h', 'semana' -> '7d'."""
    texto = argumento.strip().lower()
    tramo = _OTROS.get(texto, texto)
    if tramo not in TRAMOS:
        raise TopError(f"Puedo mirar 1h, 24h, 7d o 30d. Por ejemplo: {EJEMPLO}")
    return tramo


def campo(tramo: str) -> str:
    """El nombre con el que lo devuelve CoinGecko."""
    # El de 24 h viene suelto; los demás, en la moneda que pides.
    if tramo == "24h":
        return "price_change_percentage_24h"
    return f"price_change_percentage_{tramo}_in_currency"


@dataclass(frozen=True)
class Movida:
    coin_id: str
    nombre: str
    simbolo: str
    precio: float
    variacion: float  # en el tramo pedido; sin decir, en 24 h


def leer(datos, tramo: str = "24h") -> list[Movida]:
    """Saca las de /coins/markets que traen precio y variacion."""
    lista = []
    for m in datos if isinstance(datos, list) else []:
        if not isinstance(m, dict) or not m.get("id"):
            continue
        precio = _numero(m.get("current_price"))
        variacion = _numero(m.get(campo(tramo)))
        if precio is None or variacion is None:
            continue
        lista.append(
            Movida(
                m["id"],
                str(m.get("name") or m["id"]),
                str(m.get("symbol") or "").upper(),
                precio,
                variacion,
            )
        )
    return lista


def separar(lista: list[Movida]) -> tuple[list[Movida], list[Movida]]:
    """(suben, bajan), de la que mas se mueve a la que menos."""
    suben = sorted((m for m in lista if m.variacion > 0), key=lambda m: -m.variacion)
    bajan = sorted((m for m in lista if m.variacion < 0), key=lambda m: m.variacion)
    return suben[:CUANTAS], bajan[:CUANTAS]


def _numero(valor) -> float | None:
    if isinstance(valor, (int, float)) and math.isfinite(valor):
        return float(valor)
    return None
