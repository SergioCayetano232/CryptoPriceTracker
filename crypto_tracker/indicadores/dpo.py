"""/dpo: el oscilador sin tendencia. Quita la tendencia y deja ver los ciclos
cortos: cada día contra la media de los 21 de su alrededor."""

from dataclasses import dataclass
from datetime import date

# Impar para que la media quede centrada: diez días a cada lado. Con los 20 de
# los libros, en una recta saldría siempre un poco por debajo.
PERIODO = 21
# Los últimos días aún no tienen los de después, así que no tienen media.
RETRASO = PERIODO // 2
MINIMO = 40
HORAS = 120 * 24


@dataclass(frozen=True)
class Dpo:
    valor: float  # lo que se separaba de su media el último día que se puede, en %
    dia: date  # ese día: RETRASO días antes del último precio
    ciclo: float | None  # lo que dura un ciclo de media, en días; None con menos de 2
    ciclos: int  # los arranques que ha visto
    desde_arranque: int | None  # días desde el último arranque hasta hoy

    @property
    def proximo(self) -> float | None:
        """Días que faltarían para el siguiente arranque si el ciclo se repite."""
        if self.ciclo is None or self.desde_arranque is None:
            return None
        return self.ciclo - self.desde_arranque


def calcular(dias: list[tuple[date, float]]) -> Dpo | None:
    """None sin MINIMO días seguidos con precio. dias sale de por_dias."""
    inicio = len(dias) - 1
    while inicio > 0 and (dias[inicio][0] - dias[inicio - 1][0]).days == 1:
        inicio -= 1
    dias = dias[inicio:]
    if len(dias) < MINIMO:
        return None
    precios = [p for _, p in dias]
    serie = []
    for i in range(RETRASO, len(precios) - RETRASO):
        media = sum(precios[i - RETRASO : i + RETRASO + 1]) / PERIODO
        serie.append((i, (precios[i] / media - 1) * 100))

    # Un arranque es cuando pasa de debajo de su media a encima.
    arranques = [
        i
        for (_, ayer), (i, hoy) in zip(serie, serie[1:], strict=False)
        if ayer <= 0 < hoy
    ]
    ciclo = None
    if len(arranques) >= 2:
        ciclo = (arranques[-1] - arranques[0]) / (len(arranques) - 1)
    desde = len(precios) - 1 - arranques[-1] if arranques else None
    ultimo, valor = serie[-1]
    return Dpo(valor, dias[ultimo][0], ciclo, len(arranques), desde)
