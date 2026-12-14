"""Cuanto vale lo que tienes y cuanto llevas ganado o perdido."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from itertools import groupby

from ..nucleo.config import Posicion
from .movimientos import Movimiento, totales

# Si de una cripto no hay precio en este rato, ese punto no se dibuja: tirar de
# un precio de hace dias pintaria un valor que nunca tuviste.
HUECO_MAXIMO = timedelta(hours=1)


@dataclass(frozen=True)
class Valor:
    coin_id: str
    valor: float
    invertido: float | None = None
    cantidad: float | None = None  # None en el total, que mezcla criptos

    @property
    def ganancia(self) -> float | None:
        return None if self.invertido is None else self.valor - self.invertido

    @property
    def porcentaje(self) -> float | None:
        if not self.invertido:
            return None
        return self.ganancia / self.invertido * 100

    @property
    def precio_medio(self) -> float | None:
        """A cuanto te salio cada una, de media."""
        if not self.invertido or not self.cantidad:
            return None
        return self.invertido / self.cantidad

    @property
    def precio(self) -> float | None:
        return self.valor / self.cantidad if self.cantidad else None


def valorar(
    posiciones: list[Posicion], precios: dict[str, float]
) -> tuple[list[Valor], list[str]]:
    """Valora cada posicion. Devuelve tambien las que se quedaron sin precio."""
    valores, faltan = [], []

    for p in posiciones:
        precio = precios.get(p.coin_id)
        if precio is None:
            faltan.append(p.coin_id)
            continue
        valores.append(Valor(p.coin_id, p.cantidad * precio, p.invertido, p.cantidad))

    return valores, faltan


def de(posiciones: list[Posicion], coin_id: str, precio: float) -> Valor | None:
    """Lo que tienes de una sola, a ese precio. None si no la tienes."""
    valores, _ = valorar(
        [p for p in posiciones if p.coin_id == coin_id], {coin_id: precio}
    )
    return valores[0] if valores else None


def total(valores: list[Valor]) -> Valor:
    """La suma. Si alguna no dice lo que costo, el total tampoco puede."""
    invertido = None
    if valores and all(v.invertido is not None for v in valores):
        invertido = sum(v.invertido for v in valores)
    return Valor("total", sum(v.valor for v in valores), invertido)


def peso(valor: Valor, total: Valor) -> float | None:
    """Que parte del total es esta, en %."""
    return valor.valor / total.valor * 100 if total.valor else None


def mejor_y_peor(valores: list[Valor]) -> tuple[Valor, Valor] | None:
    """La que mejor va y la que peor, en %. None si no hay con que comparar."""
    con_coste = [v for v in valores if v.porcentaje is not None]
    # Con dos, las dos ya salen justo encima: seria repetirlas.
    if len(con_coste) < 3:
        return None
    ordenadas = sorted(con_coste, key=lambda v: v.porcentaje)
    if ordenadas[0].porcentaje == ordenadas[-1].porcentaje:
        return None
    return ordenadas[-1], ordenadas[0]


@dataclass(frozen=True)
class Entonces:
    """Tu cartera al cerrar un día pasado, contra la de hoy."""

    fecha: date
    valores: list[Valor]
    faltan: list[str]  # las que tenías y no sé a cuánto estaban
    hoy: float | None
    # Lo que has metido desde entonces menos lo que has sacado. None si alguna
    # compra o venta no dice lo que costó.
    puesto: float | None

    @property
    def total(self) -> Valor:
        return total(self.valores)

    @property
    def cambio(self) -> float | None:
        """Sin el precio de alguna no hay con qué comparar."""
        if self.hoy is None or self.faltan:
            return None
        return self.hoy - self.total.valor

    @property
    def del_precio(self) -> float | None:
        if self.cambio is None or self.puesto is None:
            return None
        return self.cambio - self.puesto


def fin_del_dia(fecha: date) -> datetime:
    """El último instante de ese día, en la hora de aquí."""
    siguiente = datetime.combine(fecha + timedelta(days=1), datetime.min.time())
    return siguiente.astimezone() - timedelta(microseconds=1)


def entonces(
    tenias: list[Posicion],
    cierres: dict[str, float],
    despues: list[Movimiento],
    fecha: date,
    hoy: float | None,
) -> Entonces:
    """despues son los movimientos que vinieron tras ese día."""
    valores, faltan = valorar(tenias, cierres)
    puesto = None
    # Una recompensa no la has puesto tú: cuenta como lo que se ha movido solo.
    tuyos = [m for m in despues if m.tipo in ("compra", "venta")]
    if all(m.coste is not None for m in tuyos):
        comprado, vendido = totales(tuyos)
        puesto = comprado - vendido
    return Entonces(fecha, valores, faltan, hoy, puesto)


def valor_total(posiciones: list[Posicion], precios: dict[str, float]) -> float | None:
    """Lo que vale todo junto. None si falta el precio de alguna."""
    # Un total sin una de ellas parece una caida, y daria una alerta falsa.
    valores, faltan = valorar(posiciones, precios)
    if not posiciones or faltan:
        return None
    return sum(v.valor for v in valores)


def serie_valor(
    posiciones: list[Posicion], filas: list[tuple[datetime, str, float]]
) -> list[tuple[datetime, float]]:
    """Lo que habria valido lo que tienes ahora en cada momento guardado.

    filas son (cuando, cripto, precio) ordenadas por fecha. Las de una misma
    consulta comparten hora, asi que se juntan por hora.
    """
    return [
        (cuando, sum(valores.values()))
        for cuando, valores in serie_por_cripto(posiciones, filas)
    ]


def serie_por_cripto(
    posiciones: list[Posicion], filas: list[tuple[datetime, str, float]]
) -> list[tuple[datetime, dict[str, float]]]:
    """Lo mismo que serie_valor, pero con lo que valía cada una por separado."""
    cantidades = {p.coin_id: p.cantidad for p in posiciones}
    if not cantidades:
        return []

    ultimo: dict[str, tuple[datetime, float]] = {}
    serie = []
    for cuando, grupo in groupby(filas, key=lambda f: f[0]):
        for _, coin_id, precio in grupo:
            if coin_id in cantidades:
                ultimo[coin_id] = (cuando, precio)

        al_dia = all(
            c in ultimo and cuando - ultimo[c][0] <= HUECO_MAXIMO for c in cantidades
        )
        if al_dia:
            serie.append(
                (cuando, {c: cantidades[c] * ultimo[c][1] for c in cantidades})
            )

    return serie
