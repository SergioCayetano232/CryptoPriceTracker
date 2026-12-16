"""/ath btc avisa: un aviso cuando marque un nuevo máximo histórico."""

import json
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from ..indicadores.maximo import Maximo
from ..nucleo.simbolos import a_id
from .recordar import QUITAR

EJEMPLO = "/ath btc avisa"
AVISA = "avisa"
# En plena subida hay un máximo nuevo cada rato: con uno al día te enteras.
DESCANSO = timedelta(days=1)
# Si CoinGecko falla o no me da la razón, no le pregunto en cada ciclo.
ENTRE_MIRADAS = timedelta(hours=1)


class AvisoMaximoError(Exception):
    """Lo que escribiste en /ath ... avisa no se entiende."""


@dataclass(frozen=True)
class AvisoMaximo:
    coin_id: str
    moneda: str
    maximo: float  # el último que sé, en esa moneda
    avisado: datetime | None = None
    mirado: datetime | None = None


def es_aviso(argumento: str) -> bool:
    return AVISA in argumento.lower().split()


def interpretar(argumento: str) -> tuple[str | None, bool]:
    """'btc avisa' -> ('bitcoin', True) y con 'no', False. A secas 'avisa',
    (None, True): las que tienes puestas."""
    partes = argumento.lower().split()
    if partes == [AVISA]:
        return None, True
    if len(partes) == 2 and partes[1] == AVISA:
        return a_id(partes[0]), True
    if len(partes) == 3 and partes[1] == AVISA and partes[2] in QUITAR:
        return a_id(partes[0]), False
    raise AvisoMaximoError(f"Escríbelo así: {EJEMPLO}")


def toca_mirar(
    a: AvisoMaximo, precio: float | None, moneda: str, ahora: datetime
) -> bool:
    """Si vale la pena preguntarle a CoinGecko: solo cuando ya ha pasado el que sé."""
    if precio is None or (a.mirado and ahora - a.mirado < ENTRE_MIRADAS):
        return False
    if a.moneda != moneda:
        return True
    if a.avisado and ahora - a.avisado < DESCANSO:
        return False
    return precio > a.maximo


def revisar(
    a: AvisoMaximo, m: Maximo | None, moneda: str, ahora: datetime
) -> tuple[bool, AvisoMaximo]:
    """(si hay que avisar, el aviso puesto al día)."""
    mirado = replace(a, mirado=ahora)
    if m is None:
        return False, mirado
    maximo = max(m.maximo, m.precio)
    if a.moneda != moneda:
        # El de antes está en otra moneda y no se puede comparar: empiezo de cero.
        return False, replace(mirado, moneda=moneda, maximo=maximo)
    if maximo <= a.maximo:
        return False, mirado
    # Con el bot apagado se me pudo pasar uno: si ya es viejo, lo apunto sin más.
    reciente = m.precio >= m.maximo or ahora - m.fecha <= DESCANSO
    nuevo = replace(mirado, maximo=maximo)
    return reciente, replace(nuevo, avisado=ahora) if reciente else nuevo


def poner(lista: list[AvisoMaximo], nuevo: AvisoMaximo) -> list[AvisoMaximo]:
    return [*sin(lista, nuevo.coin_id), nuevo]


def sin(lista: list[AvisoMaximo], coin_id: str) -> list[AvisoMaximo]:
    return [a for a in lista if a.coin_id != coin_id]


def guardar(lista: list[AvisoMaximo]) -> str:
    def texto(cuando: datetime | None) -> str | None:
        return cuando.isoformat() if cuando else None

    return json.dumps(
        [
            [a.coin_id, a.moneda, a.maximo, texto(a.avisado), texto(a.mirado)]
            for a in lista
        ]
    )


def leer(texto: str) -> list[AvisoMaximo]:
    """Lo que no se entienda se tira: mejor sin aviso que con uno loco."""
    try:
        filas = json.loads(texto)
    except ValueError:
        return []
    lista = []
    for fila in filas if isinstance(filas, list) else []:
        try:
            coin_id, moneda, maximo, avisado, mirado = fila
            lista.append(
                AvisoMaximo(
                    str(coin_id),
                    str(moneda),
                    float(maximo),
                    datetime.fromisoformat(avisado) if avisado else None,
                    datetime.fromisoformat(mirado) if mirado else None,
                )
            )
        except (ValueError, TypeError):
            continue
    return lista
