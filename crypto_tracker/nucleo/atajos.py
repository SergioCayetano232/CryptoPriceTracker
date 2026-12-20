"""/atajo: varios comandos con un nombre tuyo, como /repaso."""

import json
import re
from dataclasses import dataclass

EJEMPLO = "/atajo repaso = /cartera + /alertas"
QUITAR = {"quitar", "no", "borrar"}

MAXIMO = 20
# Cada uno es un mensaje: con más, el chat se llena de golpe.
MAX_COMANDOS = 5

# Lo que Telegram deja pulsar en un mensaje: con tilde o guion se quedaría a medias.
_NOMBRE = re.compile(r"[a-z0-9_]{1,32}")


class AtajoError(Exception):
    """Lo que escribiste en /atajo no se entiende."""


@dataclass(frozen=True)
class Atajo:
    nombre: str
    comandos: tuple[str, ...]


def interpretar(argumento: str) -> Atajo:
    """'noche = /cartera + /alertas' -> Atajo('noche', ('/cartera', '/alertas'))."""
    nombre, _, resto = argumento.strip().partition(" ")
    nombre = nombre.lower().lstrip("/")
    if nombre.endswith("="):
        nombre, resto = nombre[:-1], f"= {resto}"
    resto = resto.strip().removeprefix("=").strip()
    if not resto.startswith("/"):
        raise AtajoError(f"Escríbelo así: {EJEMPLO}")
    if not _NOMBRE.fullmatch(nombre):
        raise AtajoError("El nombre, solo con letras sin tilde, números y _")

    # El + solo separa si detrás viene otro comando: /alerta btc +10% lleva uno.
    comandos = tuple(c.strip() for c in re.split(r"\s*\+\s*(?=/)", resto))
    if len(comandos) > MAX_COMANDOS:
        raise AtajoError(f"Como mucho {MAX_COMANDOS} comandos en cada uno.")
    return Atajo(nombre, comandos)


def para_quitar(argumento: str) -> str | None:
    """'quitar noche' o 'noche no' -> 'noche'. None si no es para quitar."""
    partes = argumento.lower().split()
    if len(partes) != 2:
        return None
    if partes[0] in QUITAR:
        return partes[1].lstrip("/")
    return partes[0].lstrip("/") if partes[1] in QUITAR else None


def con(lista: list[Atajo], nuevo: Atajo) -> list[Atajo]:
    """Con el nuevo; si ya había uno con ese nombre, lo cambia."""
    otros = [a for a in lista if a.nombre != nuevo.nombre]
    return sorted([*otros, nuevo], key=lambda a: a.nombre)


def a_texto(lista: list[Atajo]) -> str:
    return json.dumps({a.nombre: a.comandos for a in lista}, ensure_ascii=False)


def de_texto(texto: str | None) -> list[Atajo]:
    try:
        datos = json.loads(texto or "{}")
        return [Atajo(nombre, tuple(suyos)) for nombre, suyos in datos.items()]
    except (ValueError, TypeError, AttributeError):
        return []
