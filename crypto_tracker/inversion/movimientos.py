"""Compras y ventas apuntadas por Telegram, encima del PORTFOLIO del .env."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..avisos.puntuales import numero
from ..nucleo.config import Posicion
from ..nucleo.simbolos import IDS, a_id

EJEMPLO_COMPRA = "/compra bitcoin 0.01 600"
EJEMPLO_VENTA = "/venta bitcoin 0.005 350 o /venta bitcoin todo"
EJEMPLO_RECOMPENSA = "/recompensa eth 0.02 o /recompensa eth 0.02 50"
EJEMPLO_TRASPASO = "/traspaso btc 0.0002"

# Lo que queda por debajo de esto son restos de los decimales, no algo que tengas.
RESTO = 1e-9

# Una compra de hace semanas puede ir un 20% lejos del precio de hoy. Un cero de
# mas o de menos se va mucho mas alla.
DESCUADRE = 30


class MovimientoError(Exception):
    """La compra o la venta no se entiende o no se puede hacer."""


@dataclass(frozen=True)
class Movimiento:
    """Un /compra o un /venta. antes es como estaba la cripto, None si no la tenias."""

    id: int
    coin_id: str
    tipo: str  # "compra" o "venta"
    cantidad: float
    coste: float | None
    antes: Posicion | None
    cuando: datetime
    nota: str | None = None  # el porqué; las de antes no la tienen
    comision: float | None = None  # ya va dentro de coste; las de antes no la guardaban
    emocion: str | None = None  # con qué ánimo, de los botones; las de antes, sin


def en_orden(lista: list[Movimiento] | tuple) -> list[Movimiento]:
    """Del más viejo al más nuevo. Por fecha y no por número: puedes apuntar hoy
    una compra de hace un mes."""
    return sorted(lista, key=lambda m: (m.cuando, m.id))


# Dos iguales en menos de esto suelen ser la misma, mandada dos veces.
MARGEN_REPETIDA = timedelta(minutes=10)


def repetida(lista: list[Movimiento], numero: int) -> Movimiento | None:
    """Otra igual que la número tal y casi a la vez, o None. El importe no cuenta:
    sin ponerlo, la segunda sale al precio de un minuto después."""
    nueva = next((m for m in lista if m.id == numero), None)
    if nueva is None:
        return None
    for m in lista:
        if (
            m.id < numero
            and (m.coin_id, m.tipo) == (nueva.coin_id, nueva.tipo)
            and abs(m.cantidad - nueva.cantidad) < 1e-12
            and abs(m.cuando - nueva.cuando) <= MARGEN_REPETIDA
        ):
            return m
    return None


TIPOS = {
    "compra": "compra",
    "compras": "compra",
    "venta": "venta",
    "ventas": "venta",
    "recompensa": "recompensa",
    "recompensas": "recompensa",
    "traspaso": "traspaso",
    "traspasos": "traspaso",
}


POR_PAGINA = 10


@dataclass(frozen=True)
class Filtro:
    """Lo que pides en /movimientos. Todo a None son los últimos, sin más."""

    coin_id: str | None = None
    año: int | None = None
    tipo: str | None = None
    texto: str | None = None  # algo de la nota


def interpretar_filtro(argumento: str, tienes: set[str]) -> Filtro:
    """'btc ventas 2025 halving' -> las ventas de bitcoin de 2025 con esa nota.

    tienes son las criptos con algo apuntado: las que no son de las conocidas solo
    se distinguen así de una palabra de la nota."""
    coin_id = año = tipo = None
    resto = []
    for parte in argumento.split():
        id_ = a_id(parte)
        if año is None and re.fullmatch(r"20\d\d", parte):
            año = int(parte)
        elif tipo is None and parte.lower() in TIPOS:
            tipo = TIPOS[parte.lower()]
        elif coin_id is None and (id_ in tienes or id_ in IDS.values()):
            coin_id = id_
        else:
            resto.append(parte)
    return Filtro(coin_id, año, tipo, " ".join(resto) or None)


def separar_pagina(argumento: str) -> tuple[str, int]:
    """'btc ventas p2' -> ('btc ventas', 2). Sin nada, la primera."""
    partes = argumento.split()
    # Solo al final y con la p, que un número suelto puede ser de la nota.
    if partes and (m := re.fullmatch(r"p(\d{1,4})", partes[-1].lower())):
        return " ".join(partes[:-1]), int(m[1])
    return argumento, 1


def pagina(lista: list[Movimiento], cual: int) -> tuple[list[Movimiento], int, int]:
    """(los de esa página, cuál es, cuántas hay). Si te pasas, la última."""
    hay = max(1, -(-len(lista) // POR_PAGINA))
    # Puede pasar con un botón viejo, si entre medias has deshecho alguna.
    cual = min(max(cual, 1), hay)
    return lista[(cual - 1) * POR_PAGINA : cual * POR_PAGINA], cual, hay


def filtrar(lista: list[Movimiento], f: Filtro) -> list[Movimiento]:
    return [
        m
        for m in lista
        if (f.coin_id is None or m.coin_id == f.coin_id)
        and (f.año is None or m.cuando.astimezone().year == f.año)
        and (f.tipo is None or m.tipo == f.tipo)
        and (f.texto is None or _llano(f.texto) in _llano(m.nota or ""))
    ]


def _llano(texto: str) -> str:
    """Sin acentos ni mayúsculas, que en el móvil nadie los pone."""
    partes = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in partes if not unicodedata.combining(c))


def interpretar_deshacer(argumento: str) -> int | None:
    """'' -> None (la ultima). '12' -> 12, el numero que lleva el boton."""
    if not argumento:
        return None
    if not argumento.isdigit():
        raise MovimientoError(
            "Escribe /deshacer a secas para quitar la última compra o venta."
        )
    return int(argumento)


def interpretar_compra(argumento: str) -> tuple[str, float, float | None]:
    """'bitcoin 0.01 600' -> ('bitcoin', 0.01, 600). Sin coste, None.

    Con @ va el precio de cada una, como sale en el exchange: 'bitcoin 0.01 @60000'.
    """
    partes = argumento.replace("@ ", "@").split()
    if len(partes) not in (2, 3) or partes[-1] == "@":
        raise MovimientoError(
            f"Escríbelo así: {EJEMPLO_COMPRA} (cripto, cantidad y lo que te costó) "
            "o /compra bitcoin 0.01 @60000 (a cuánto te salió cada una). "
            "Sin lo que te costó, la apunto al precio de ahora."
        )

    cantidad = _cantidad(partes[1], EJEMPLO_COMPRA)
    coste = None
    if len(partes) == 3:
        por_unidad = partes[2].startswith("@")
        coste = _numero(partes[2].removeprefix("@"), EJEMPLO_COMPRA)
        if coste < 0:
            raise MovimientoError("Lo que te costó no puede ser negativo.")
        if por_unidad:
            coste *= cantidad
    return a_id(partes[0]), cantidad, coste


def interpretar_venta(argumento: str) -> tuple[str, float | None, str | None]:
    """'bitcoin 0.005' -> ('bitcoin', 0.005, None). 'bitcoin todo' -> cantidad None.

    Lo tercero es a cuánto vendiste, sin leer: con 'todo @60000' aún no sé cuánto es.
    """
    partes = argumento.replace("@ ", "@").split()
    if len(partes) not in (2, 3) or partes[-1] == "@":
        raise MovimientoError(f"Escríbelo así: {EJEMPLO_VENTA}")

    precio = partes[2] if len(partes) == 3 else None
    if partes[1].lower() == "todo":
        return a_id(partes[0]), None, precio
    return a_id(partes[0]), _cantidad(partes[1], EJEMPLO_VENTA), precio


def cobrado(precio: str, vendido: float) -> float:
    """'700' es lo que te dieron en total; '@70000', lo de cada una."""
    valor = _numero(precio.removeprefix("@"), EJEMPLO_VENTA)
    if valor < 0:
        raise MovimientoError("Lo que te dieron no puede ser negativo.")
    return valor * vendido if precio.startswith("@") else valor


def comprar(
    posicion: Posicion | None, coin_id: str, cantidad: float, coste: float
) -> Posicion:
    if posicion is None:
        return Posicion(coin_id, cantidad, coste)
    # Si no sé lo que costó lo de antes, sumarle esto daría una ganancia falsa.
    invertido = None if posicion.invertido is None else posicion.invertido + coste
    return Posicion(coin_id, posicion.cantidad + cantidad, invertido)


def precio_medio(posicion: Posicion | None) -> float | None:
    """A cuanto te sale cada una. None si no sabes lo que costo."""
    if posicion is None or posicion.invertido is None or not posicion.cantidad:
        return None
    return posicion.invertido / posicion.cantidad


def descuadre(cantidad: float, coste: float, precio: float | None) -> float | None:
    """Cuanto se aleja lo pagado por unidad del precio de ahora, en %, si es mucho."""
    if not precio or cantidad <= 0:
        return None
    diferencia = (coste / cantidad / precio - 1) * 100
    return diferencia if abs(diferencia) > DESCUADRE else None


def vender(
    posicion: Posicion | None, coin_id: str, cantidad: float | None
) -> Posicion | None:
    """Lo que te queda. None si lo vendes todo."""
    if posicion is None:
        raise MovimientoError(f"No tienes {coin_id} en la cartera. Mira /cartera")
    if cantidad is None:
        return None
    if cantidad > posicion.cantidad + RESTO:
        raise MovimientoError(
            f"Solo tienes {texto_cantidad(posicion.cantidad)} de {coin_id}."
        )

    queda = posicion.cantidad - cantidad
    if queda <= RESTO:
        return None
    # Lo invertido baja en proporción: lo vendido se lleva su parte de lo que costó.
    invertido = (
        None
        if posicion.invertido is None
        else posicion.invertido * queda / posicion.cantidad
    )
    return Posicion(coin_id, queda, invertido)


def interpretar_traspaso(argumento: str) -> tuple[str, float]:
    """'btc 0.0002' -> ('bitcoin', 0.0002), lo que se ha quedado la red."""
    partes = argumento.split()
    if len(partes) != 2:
        raise MovimientoError(
            f"Escríbelo así: {EJEMPLO_TRASPASO} (cripto y lo que se ha quedado la "
            "red, no lo que has movido)."
        )
    return a_id(partes[0]), _cantidad(partes[1], EJEMPLO_TRASPASO)


def traspasar(posicion: Posicion | None, coin_id: str, cantidad: float) -> Posicion:
    """Quita lo que se queda la red. Lo que te costó no cambia: lo pagaste igual."""
    queda = vender(posicion, coin_id, cantidad)
    if queda is None:
        raise MovimientoError(
            "Con eso te quedarías sin nada. Pon solo lo que se ha quedado la red, "
            "no lo que has movido."
        )
    return Posicion(coin_id, queda.cantidad, posicion.invertido)


def combinar(
    base: tuple[Posicion, ...], cambios: dict[str, Posicion | None]
) -> tuple[Posicion, ...]:
    """Aplica lo de Telegram al .env. None en un cambio es que la vendiste toda."""
    resultado = [cambios.get(p.coin_id, p) for p in base]
    del_env = {p.coin_id for p in base}
    resultado += [p for c, p in cambios.items() if c not in del_env]
    return tuple(p for p in resultado if p is not None)


def totales(lista: list[Movimiento]) -> tuple[float, float]:
    """Lo que has metido comprando y lo que has sacado vendiendo."""
    # Las que no dicen lo que costaron no suman: no hay de donde sacarlo.
    comprado = sum(m.coste for m in lista if m.tipo == "compra" and m.coste)
    vendido = sum(m.coste for m in lista if m.tipo == "venta" and m.coste)
    return comprado, vendido


def recibido(lista: list[Movimiento]) -> float:
    """Lo que valían las recompensas cuando te llegaron."""
    return sum(m.coste for m in lista if m.tipo == "recompensa" and m.coste)


def interpretar_recompensa(argumento: str) -> tuple[str, float, float | None]:
    """'eth 0.02 50' -> ('ethereum', 0.02, 50). Sin valor, None."""
    try:
        return interpretar_compra(argumento)
    except MovimientoError:
        raise MovimientoError(
            f"Escríbelo así: {EJEMPLO_RECOMPENSA} (cripto, cantidad y, si quieres, "
            "lo que valía al llegarte)."
        ) from None


def marcas(
    lista: list[Movimiento], desde: datetime, hasta: datetime | None = None
) -> list[tuple[datetime, float, str]]:
    """Las compras y ventas de esas fechas y a cuánto salió cada una."""
    # Las que no dicen lo que costaron no tienen dónde ir en la gráfica.
    return sorted(
        (m.cuando, m.coste / m.cantidad, m.tipo)
        for m in lista
        if m.tipo in ("compra", "venta")
        and m.coste
        and m.cantidad > 0
        and m.cuando >= desde
        and (hasta is None or m.cuando < hasta)
    )


def buscar(posiciones: tuple[Posicion, ...], coin_id: str) -> Posicion | None:
    return next((p for p in posiciones if p.coin_id == coin_id), None)


def texto_cantidad(valor: float) -> str:
    """0,016 o 1.500: todos los decimales que tenga, hasta 8, como los satoshis."""
    texto = f"{valor:,.8f}".rstrip("0").rstrip(".")
    return texto.replace(",", "@").replace(".", ",").replace("@", ".")


def _cantidad(texto: str, ejemplo: str) -> float:
    valor = _numero(texto, ejemplo)
    if valor <= 0:
        raise MovimientoError("La cantidad tiene que ser mayor que 0.")
    return valor


def _numero(texto: str, ejemplo: str) -> float:
    valor = numero(texto)
    if valor is None:
        raise MovimientoError(f"'{texto}' no es un número. Ejemplo: {ejemplo}")
    return valor
