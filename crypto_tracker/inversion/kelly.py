"""/kelly: con lo que has ganado y perdido al vender, qué parte meter en cada compra."""

from dataclasses import dataclass

from .ganancias import coste_de, de_venta
from .movimientos import Movimiento

# Con menos, dos ventas con suerte deciden por ti.
MINIMO = 5


@dataclass(frozen=True)
class Kelly:
    ganadas: int
    perdidas: int
    media_gana: float  # en %, lo que sube de media una venta con ganancia
    media_pierde: float  # en %, positivo, lo que baja de media una con pérdida

    @property
    def acierto(self) -> float:
        return self.ganadas / (self.ganadas + self.perdidas) * 100

    @property
    def fraccion(self) -> float | None:
        """La de Kelly, en %. None si no has perdido nunca: saldría meterlo todo."""
        if not self.perdidas:
            return None
        # Sin ninguna con ganancia, ni hace falta la cuenta: no metas nada.
        if not self.ganadas:
            return -100.0
        p = self.ganadas / (self.ganadas + self.perdidas)
        cociente = self.media_gana / self.media_pierde
        return (p - (1 - p) / cociente) * 100

    @property
    def mitad(self) -> float | None:
        """La que se usa de verdad: la entera da unos bandazos que no aguanta nadie."""
        f = self.fraccion
        return None if f is None else max(f, 0) / 2


def calcular(ventas: list[Movimiento]) -> Kelly | None:
    """None con menos de MINIMO ventas que digan lo que costaron."""
    gana, pierde = [], []
    for v in ventas:
        ganancia = de_venta(v.antes, v.cantidad, v.coste)
        coste = coste_de(v.antes, v.cantidad)
        if ganancia is None or not coste:
            continue
        # Las que quedan justo en lo que costaron no enseñan nada: ni van ni vienen.
        if ganancia > 0:
            gana.append(ganancia / coste * 100)
        elif ganancia < 0:
            pierde.append(-ganancia / coste * 100)
    if len(gana) + len(pierde) < MINIMO:
        return None
    return Kelly(len(gana), len(pierde), _media(gana), _media(pierde))


def _media(valores: list[float]) -> float:
    return sum(valores) / len(valores) if valores else 0.0
