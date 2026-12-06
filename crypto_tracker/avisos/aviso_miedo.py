"""/miedo avisa: un aviso cuando el mercado entra en pánico o en euforia."""

import json
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

ABAJO, ARRIBA = 20, 80
# El índice sale una vez al día: mirarlo en cada ciclo sería tirar consultas.
CADA = timedelta(hours=1)
# Para dar por salida una zona tiene que alejarse esto. Si no, un 20, 21, 20
# avisaría dos veces del mismo pánico.
MARGEN = 5

AVISA = {"avisa", "avisame", "avísame"}
NO = {"no", "quitar", "off"}
EJEMPLO = "/miedo avisa 20 80"


class AvisoMiedoError(Exception):
    """Lo que escribiste en /miedo avisa no se entiende."""


@dataclass(frozen=True)
class Estado:
    abajo: int = ABAJO
    arriba: int = ARRIBA
    zona: str | None = None  # "miedo" o "codicia" si ya avisé y sigue ahí
    mirado: datetime | None = None


def interpretar(argumento: str) -> Estado | bool | None:
    """'' -> None (solo el índice). 'avisa 25 75' -> Estado. 'avisa no' -> False."""
    palabras = argumento.lower().split()
    if not palabras:
        return None
    if palabras[0] not in AVISA and palabras[0] not in NO:
        raise AvisoMiedoError(f"No te entiendo. Así: {EJEMPLO}, o {EJEMPLO} no")
    resto = [p for p in palabras if p not in AVISA]
    if any(p in NO for p in resto):
        return False
    try:
        numeros = [int(p) for p in resto]
    except ValueError:
        raise AvisoMiedoError(f"Van dos números de 0 a 100. Así: {EJEMPLO}") from None
    if len(numeros) > 2:
        raise AvisoMiedoError(f"Como mucho dos números. Así: {EJEMPLO}")
    if not numeros:
        return Estado()
    abajo = numeros[0]
    # Con uno solo, el mismo trecho por arriba: 25 es 25 y 75.
    arriba = numeros[1] if len(numeros) == 2 else 100 - abajo
    if not 0 < abajo < arriba < 100:
        raise AvisoMiedoError(
            "El de miedo va primero y más bajo que el de codicia, los dos entre "
            f"1 y 99. Así: {EJEMPLO}"
        )
    return Estado(abajo, arriba)


def zona(valor: int, e: Estado) -> str | None:
    if valor <= e.abajo:
        return "miedo"
    if valor >= e.arriba:
        return "codicia"
    return None


def revisar(e: Estado, valor: int) -> tuple[str | None, Estado]:
    """(la zona de la que avisar o None, cómo queda el estado)."""
    ahora = zona(valor, e)
    if ahora and ahora != e.zona:
        return ahora, replace(e, zona=ahora)
    salido = (e.zona == "miedo" and valor > e.abajo + MARGEN) or (
        e.zona == "codicia" and valor < e.arriba - MARGEN
    )
    return None, replace(e, zona=None) if salido else e


def toca_mirar(e: Estado, ahora: datetime) -> bool:
    return e.mirado is None or ahora - e.mirado >= CADA


def guardar(e: Estado) -> str:
    return json.dumps(
        {
            "abajo": e.abajo,
            "arriba": e.arriba,
            "zona": e.zona,
            "mirado": e.mirado.isoformat() if e.mirado else None,
        }
    )


def leer(texto: str) -> Estado | None:
    """None si lo guardado está roto: mejor sin aviso que con uno loco."""
    try:
        d = json.loads(texto)
        mirado = datetime.fromisoformat(d["mirado"]) if d.get("mirado") else None
        return Estado(int(d["abajo"]), int(d["arriba"]), d.get("zona"), mirado)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
