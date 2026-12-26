"""/sobres: dos rayas a un tanto por ciento por encima y por debajo de la media."""

from dataclasses import dataclass
from datetime import date

from ..nucleo.simbolos import a_id

PERIODO = 20
# Lo normal en bolsa es un 2,5 %; aquí se mueve el doble, y con menos se sale cada
# dos por tres.
POR_DEFECTO = 5.0
MAXIMO = 50.0
# Los días en los que mira cuánto se sale, para ver si el % le va bien.
CUENTA = 60
# Uno más para saber dónde estaba ayer.
MINIMO = PERIODO + 1
HORAS = 90 * 24
EJEMPLO = "/sobres bitcoin 5"


class SobresError(ValueError):
    pass


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 2,5' -> ('bitcoin', 2.5). Sin %, POR_DEFECTO; sin cripto, ''."""
    partes = argumento.split()
    pct = POR_DEFECTO
    if partes:
        try:
            pct = float(partes[-1].rstrip("%").replace(",", "."))
            partes.pop()
        except ValueError:
            pass
    if len(partes) > 1:
        raise SobresError(f"Escríbelo así: {EJEMPLO}")
    if not 0 < pct <= MAXIMO:
        raise SobresError(f"Entre un 0 y un {MAXIMO:.0f} %, por ejemplo {EJEMPLO}")
    return (a_id(partes[0]) if partes else ""), pct


def _zona(precio: float, media: float, pct: float) -> str:
    if precio > media * (1 + pct / 100):
        return "arriba"
    if precio < media * (1 - pct / 100):
        return "abajo"
    return "dentro"


@dataclass(frozen=True)
class Sobres:
    media: float
    ahora: float
    pct: float
    zona_ayer: str
    fuera_arriba: int  # días de los contados que cerraron por encima
    fuera_abajo: int
    contados: int

    @property
    def arriba(self) -> float:
        return self.media * (1 + self.pct / 100)

    @property
    def abajo(self) -> float:
        return self.media * (1 - self.pct / 100)

    @property
    def zona(self) -> str:
        return _zona(self.ahora, self.media, self.pct)

    @property
    def cambio(self) -> str | None:
        """'sale_arriba', 'sale_abajo' o 'vuelve' si hoy ha cambiado; None si no."""
        if self.zona == self.zona_ayer:
            return None
        return "vuelve" if self.zona == "dentro" else f"sale_{self.zona}"

    @property
    def separado(self) -> float:
        """Lo que el precio se separa de la media, en %."""
        return (self.ahora / self.media - 1) * 100


def calcular(dias: list[tuple[date, float]], pct: float) -> Sobres | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    precios = [p for _, p in dias[inicio:]]
    if len(precios) < MINIMO:
        return None
    zonas = [
        _zona(precios[i], sum(precios[i - PERIODO + 1 : i + 1]) / PERIODO, pct)
        for i in range(PERIODO - 1, len(precios))
    ]
    contadas = zonas[-CUENTA:]
    return Sobres(
        sum(precios[-PERIODO:]) / PERIODO,
        precios[-1],
        pct,
        zonas[-2],
        contadas.count("arriba"),
        contadas.count("abajo"),
        len(contadas),
    )
