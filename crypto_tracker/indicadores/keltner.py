"""/keltner: el canal de la media y el ATR, y si las de Bollinger se meten dentro."""

from dataclasses import dataclass
from statistics import mean, pstdev

from .bollinger import DESVIACIONES
from .bollinger import PERIODO as PERIODO_BOLLINGER
from .estocastico import Vela

# Los de Chester Keltner en la versión de Linda Raschke, la que trae casi todo:
# media exponencial de 20 días y dos ATR de 10 a cada lado.
PERIODO = 20
PERIODO_ATR = 10
VECES = 2.0
# El "squeeze" de John Carter mira el canal más estrecho, a 1,5 ATR.
VECES_SQUEEZE = 1.5

HORAS = 90 * 24
# La media exponencial arranca con la normal de 20 días: con menos no se asienta.
MINIMO = PERIODO + PERIODO_ATR


@dataclass(frozen=True)
class Keltner:
    alta: float
    media: float
    baja: float
    ahora: float
    atr: float
    apretada: bool  # las de Bollinger, dentro del canal: el "squeeze"
    dias_apretada: int  # cuántos días seguidos lleva así, hoy incluido
    suelta: bool  # ayer apretada y hoy ya no: suele venir un movimiento fuerte
    dias: int

    @property
    def zona(self) -> str:
        if self.ahora > self.alta:
            return "encima"
        return "debajo" if self.ahora < self.baja else "dentro"

    @property
    def posicion(self) -> float:
        """0 en la banda baja y 100 en la alta. Si se sale, menos de 0 o más de 100."""
        return (self.ahora - self.baja) / (self.alta - self.baja) * 100


def _rango(vela: Vela, cierre_antes: float) -> float:
    return max(
        vela.alto - vela.bajo,
        abs(vela.alto - cierre_antes),
        abs(vela.bajo - cierre_antes),
    )


def calcular(lista: list[Vela]) -> Keltner | None:
    """None sin MINIMO + 1 días seguidos, o si el precio no se ha movido nada."""
    inicio = len(lista) - 1
    while inicio > 0 and (lista[inicio].dia - lista[inicio - 1].dia).days == 1:
        inicio -= 1
    lista = lista[inicio:]
    if len(lista) < MINIMO + 1:
        return None

    cierres = [v.cierre for v in lista]
    rangos = [_rango(v, a.cierre) for a, v in zip(lista, lista[1:], strict=False)]

    k = 2 / (PERIODO + 1)
    media = mean(cierres[:PERIODO])
    # El rango de un día necesita el cierre del anterior: el ATR va uno por detrás.
    atr = mean(rangos[:PERIODO_ATR])
    medias, atrs = {PERIODO - 1: media}, {PERIODO_ATR: atr}
    for i in range(PERIODO, len(cierres)):
        media = cierres[i] * k + media * (1 - k)
        medias[i] = media
    for i in range(PERIODO_ATR, len(rangos)):
        atr = (atr * (PERIODO_ATR - 1) + rangos[i]) / PERIODO_ATR
        atrs[i + 1] = atr

    apretados = []
    for i in range(MINIMO, len(cierres)):
        ventana = cierres[i - PERIODO_BOLLINGER + 1 : i + 1]
        desvio = pstdev(ventana) * DESVIACIONES
        centro = mean(ventana)
        hueco = atrs[i] * VECES_SQUEEZE
        apretados.append(
            centro + desvio < medias[i] + hueco and centro - desvio > medias[i] - hueco
        )

    fin = len(cierres) - 1
    if atrs[fin] == 0:
        return None
    seguidos = 0
    for a in reversed(apretados):
        if not a:
            break
        seguidos += 1
    suelta = len(apretados) >= 2 and apretados[-2] and not apretados[-1]
    return Keltner(
        alta=medias[fin] + VECES * atrs[fin],
        media=medias[fin],
        baja=medias[fin] - VECES * atrs[fin],
        ahora=cierres[-1],
        atr=atrs[fin],
        apretada=apretados[-1],
        dias_apretada=seguidos,
        suelta=suelta,
        dias=len(lista),
    )
