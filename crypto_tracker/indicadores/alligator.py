"""/alligator: las tres medias de Bill Williams, para saber si el mercado duerme o
está comiendo."""

from dataclasses import dataclass

from .estocastico import Vela

# (días de la media, días que se adelanta), de la mandíbula a los labios.
MANDIBULA = (13, 8)
DIENTES = (8, 5)
LABIOS = (5, 3)
MINIMO = MANDIBULA[0] + MANDIBULA[1]
HORAS = 90 * 24
# Más juntas que esto, en % del precio, cuentan como enredadas aunque vayan en orden.
JUNTAS = 0.5


@dataclass(frozen=True)
class Alligator:
    mandibula: float
    dientes: float
    labios: float
    ahora: float
    estados: list[str]  # 'arriba', 'abajo' o 'duerme', del más viejo a hoy

    @property
    def estado(self) -> str:
        return self.estados[-1]

    @property
    def dias(self) -> int:
        """Los días seguidos que lleva así, contando hoy."""
        n = 0
        for e in reversed(self.estados):
            if e != self.estado:
                break
            n += 1
        return n

    @property
    def despierta(self) -> bool:
        """Si hoy ha dejado de dormir."""
        return (
            len(self.estados) > 1
            and self.estados[-2] == "duerme"
            and self.estado != "duerme"
        )

    @property
    def abierta(self) -> float:
        """Lo que separa los labios de la mandíbula, en % del precio."""
        return abs(self.labios - self.mandibula) / self.ahora * 100


def _suavizada(valores: list[float], n: int) -> list[float | None]:
    """La media de Wilder, una por día; None hasta tener n."""
    salida: list[float | None] = [None] * (n - 1)
    media = sum(valores[:n]) / n
    salida.append(media)
    for v in valores[n:]:
        media = (media * (n - 1) + v) / n
        salida.append(media)
    return salida


def _linea(medios: list[float], periodo: int, adelanto: int) -> list[float | None]:
    # Adelantarla es usar hoy la que salió hace unos días.
    media = _suavizada(medios, periodo)
    return [None] * adelanto + media[: len(media) - adelanto]


def _estado(m: float, d: float, la: float, precio: float) -> str:
    if (max(m, d, la) - min(m, d, la)) / precio * 100 < JUNTAS:
        return "duerme"
    if la > d > m:
        return "arriba"
    if la < d < m:
        return "abajo"
    return "duerme"


def calcular(lista: list[Vela]) -> Alligator | None:
    """None si no hay MINIMO días seguidos con precio."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO:
        return None
    medios = [(v.alto + v.bajo) / 2 for v in lista]
    mandibula = _linea(medios, *MANDIBULA)
    dientes = _linea(medios, *DIENTES)
    labios = _linea(medios, *LABIOS)
    estados = [
        _estado(m, d, la, v.cierre)
        for m, d, la, v in zip(mandibula, dientes, labios, lista, strict=True)
        if m is not None and d is not None and la is not None
    ]
    m, d, la = mandibula[-1], dientes[-1], labios[-1]
    assert m is not None and d is not None and la is not None
    return Alligator(m, d, la, lista[-1].cierre, estados)
