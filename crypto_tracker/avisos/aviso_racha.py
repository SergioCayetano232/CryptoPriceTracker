"""/racha btc avisa 5: un aviso cuando lleve esos días seguidos subiendo o bajando."""

import json
from dataclasses import dataclass, replace
from datetime import date

from ..indicadores.racha import Racha
from ..nucleo.simbolos import a_id
from .recordar import QUITAR

EJEMPLO = "/racha btc avisa 5"
AVISA = "avisa"
POR_DEFECTO = 5
# Con 2 avisaría casi cada semana; más de un mes seguido no se ve nunca.
MINIMO, MAXIMO = 3, 30


class AvisoRachaError(Exception):
    """Lo que escribiste en /racha ... avisa no se entiende."""


@dataclass(frozen=True)
class AvisoRacha:
    coin_id: str
    dias: int
    # La racha de la que ya avisé, como 'sube:2026-12-01'. Así no repito la misma.
    avisada: str | None = None


def es_aviso(argumento: str) -> bool:
    return AVISA in argumento.lower().split()


def interpretar(argumento: str) -> tuple[str | None, int | None]:
    """'btc avisa 5' -> ('bitcoin', 5). Con 'no', días None: quitarlo. A secas
    'avisa', (None, None): las que tienes puestas."""
    partes = argumento.lower().split()
    if partes == [AVISA]:
        return None, None
    if len(partes) not in (2, 3) or partes[1] != AVISA:
        raise AvisoRachaError(f"Escríbelo así: {EJEMPLO}")
    coin_id = a_id(partes[0])
    if len(partes) == 2:
        return coin_id, POR_DEFECTO
    if partes[2] in QUITAR:
        return coin_id, None
    try:
        dias = int(partes[2].removesuffix("d"))
    except ValueError:
        raise AvisoRachaError(f"¿Cuántos días? Así: {EJEMPLO}") from None
    if not MINIMO <= dias <= MAXIMO:
        raise AvisoRachaError(f"De {MINIMO} a {MAXIMO} días. Así: {EJEMPLO}")
    return coin_id, dias


def clave(r: Racha) -> str:
    return f"{'sube' if r.sube else 'baja'}:{r.desde.isoformat()}"


def cerrados(dias: list[tuple[date, float]], hoy: date) -> list[tuple[date, float]]:
    """Sin el día de hoy: a medias puede cambiar de lado y avisaría en falso."""
    return [(d, p) for d, p in dias if d < hoy]


def revisar(a: AvisoRacha, r: Racha | None) -> AvisoRacha | None:
    """El aviso con la racha apuntada si toca avisar; None si no toca."""
    if r is None or r.dias < a.dias or clave(r) == a.avisada:
        return None
    return replace(a, avisada=clave(r))


def poner(lista: list[AvisoRacha], coin_id: str, dias: int) -> list[AvisoRacha]:
    """Una por cripto: poner otra cambia los días de la que había."""
    return [*sin(lista, coin_id), AvisoRacha(coin_id, dias)]


def sin(lista: list[AvisoRacha], coin_id: str) -> list[AvisoRacha]:
    return [a for a in lista if a.coin_id != coin_id]


def guardar(lista: list[AvisoRacha]) -> str:
    return json.dumps([[a.coin_id, a.dias, a.avisada] for a in lista])


def leer(texto: str) -> list[AvisoRacha]:
    """Lo que no se entienda se tira: mejor sin aviso que con uno loco."""
    try:
        filas = json.loads(texto)
    except ValueError:
        return []
    lista = []
    for fila in filas if isinstance(filas, list) else []:
        try:
            coin_id, dias, avisada = fila
            lista.append(AvisoRacha(str(coin_id), int(dias), avisada))
        except (ValueError, TypeError):
            continue
    return lista
