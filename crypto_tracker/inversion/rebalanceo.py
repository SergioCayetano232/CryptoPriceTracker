"""/rebalanceo y /aportar: qué mover o qué comprar para tener la cartera como digas."""

from dataclasses import dataclass

from ..avisos.puntuales import numero
from ..nucleo.simbolos import a_id
from .cartera import Valor

EJEMPLO = "/rebalanceo btc 60 eth 40"
EJEMPLO_APORTAR = "/aportar 200"

# Mover menos del 1% del total no compensa ni la comisión.
QUIETO = 1

# Una compra de menos de esta parte de lo que metes se la lleva la comisión.
MIGAJA = 0.02

# Con 33,3 + 33,3 + 33,3 sale 99,9 y no es culpa de nadie.
HOLGURA = 0.5


class RebalanceoError(Exception):
    """El reparto no se entiende o no suma 100."""


@dataclass(frozen=True)
class Paso:
    coin_id: str
    ahora: float  # lo que vale hoy lo que tienes
    peso: float  # el % que es ahora
    objetivo: float  # el % que quieres
    mover: float  # + comprar, - vender; 0 si ya está
    cantidad: float  # lo mismo en unidades de la cripto, siempre positivo


@dataclass(frozen=True)
class Compra:
    coin_id: str
    dinero: float
    cantidad: float
    peso: float  # el % que es ahora
    queda: float  # el % que sería después de comprar
    objetivo: float


def interpretar(argumento: str) -> dict[str, float] | None:
    """'btc 60 eth 40' -> {'bitcoin': 60, 'ethereum': 40}. Vacío es a partes iguales."""
    # La coma solo separa al final de un trozo: en 33,3 es un decimal.
    partes = [p.strip(",") for p in argumento.replace(":", " ").split()]
    partes = [p for p in partes if p]
    if not partes:
        return None
    if len(partes) % 2:
        raise RebalanceoError(f"Cada cripto con su %, así: {EJEMPLO}")

    reparto: dict[str, float] = {}
    for nombre, texto in zip(partes[::2], partes[1::2], strict=True):
        pct = numero(texto.rstrip("%"))
        if pct is None or pct < 0:
            raise RebalanceoError(f"No entiendo '{texto}' como un %. Así: {EJEMPLO}")
        coin_id = a_id(nombre)
        if coin_id in reparto:
            raise RebalanceoError(f"Has puesto {nombre} dos veces.")
        reparto[coin_id] = pct

    suma = sum(reparto.values())
    if abs(suma - 100) > HOLGURA:
        texto = f"{suma:g}".replace(".", ",")
        raise RebalanceoError(f"Tiene que sumar 100% y suma {texto}%.")
    return reparto


def iguales(coin_ids: list[str]) -> dict[str, float]:
    return {c: 100 / len(coin_ids) for c in coin_ids}


def calcular(
    valores: list[Valor], reparto: dict[str, float], precios: dict[str, float]
) -> list[Paso]:
    """Primero las ventas, que dan el dinero para las compras.

    Las que tienes y no están en el reparto van a 0: venderlas enteras.
    precios tiene que traer también las que no tienes y quieres comprar.
    """
    total = sum(v.valor for v in valores)
    if total <= 0:
        return []
    tienes = {v.coin_id: v.valor for v in valores}

    pasos = []
    for coin_id in dict.fromkeys([*tienes, *reparto]):
        ahora = tienes.get(coin_id, 0.0)
        objetivo = reparto.get(coin_id, 0.0)
        mover = total * objetivo / 100 - ahora
        if abs(mover) < total * QUIETO / 100:
            mover = 0.0
        # Vender todo es vender todo, no lo que salga de la cuenta con decimales.
        if not objetivo:
            mover = -ahora
        pasos.append(
            Paso(
                coin_id,
                ahora,
                ahora / total * 100,
                objetivo,
                mover,
                abs(mover) / precios[coin_id],
            )
        )

    return sorted(pasos, key=lambda p: (p.mover >= 0, -abs(p.mover)))


def interpretar_aportar(argumento: str) -> tuple[float, dict[str, float] | None]:
    """'200' o '200 btc 60 eth 40'. Sin reparto, el de /ideal."""
    partes = argumento.replace("€", " ").split(maxsplit=1)
    dinero = numero(partes[0]) if partes else None
    if dinero is None or dinero <= 0:
        raise RebalanceoError(f"Dime cuánto vas a meter, así: {EJEMPLO_APORTAR}")
    if len(partes) == 1:
        return dinero, None
    try:
        return dinero, interpretar(partes[1])
    except RebalanceoError as e:
        ejemplo = f"{EJEMPLO_APORTAR} btc 60 eth 40"
        raise RebalanceoError(str(e).replace(EJEMPLO, ejemplo)) from None


def aportar(
    valores: list[Valor],
    reparto: dict[str, float],
    dinero: float,
    precios: dict[str, float],
) -> list[Compra]:
    """Cómo repartir lo que metes para acercarte al reparto sin vender nada."""
    tienes = {v.coin_id: v.valor for v in valores}
    quieres = {c: p for c, p in reparto.items() if p > 0}
    trozos = _rellenar(tienes, quieres, dinero)
    gordos = {c: d for c, d in trozos.items() if d >= dinero * MIGAJA}
    if len(gordos) < len(trozos):
        trozos = _rellenar(tienes, {c: quieres[c] for c in gordos}, dinero)

    total = sum(tienes.values())
    compras = [
        Compra(
            c,
            d,
            d / precios[c],
            tienes.get(c, 0.0) / total * 100 if total else 0.0,
            (tienes.get(c, 0.0) + d) / (total + dinero) * 100,
            quieres[c],
        )
        for c, d in trozos.items()
    ]
    return sorted(compras, key=lambda c: -c.dinero)


def _rellenar(
    tienes: dict[str, float], quieres: dict[str, float], dinero: float
) -> dict[str, float]:
    # Como echar agua: primero a la que más lejos está de lo suyo, y cuando llega
    # a la altura de la siguiente, a las dos.
    orden = sorted(quieres, key=lambda c: tienes.get(c, 0.0) / quieres[c])
    valor = peso = 0.0
    nivel = 0.0
    dentro = []
    for c in orden:
        if dentro and tienes.get(c, 0.0) / quieres[c] >= nivel:
            break
        dentro.append(c)
        valor += tienes.get(c, 0.0)
        peso += quieres[c]
        nivel = (valor + dinero) / peso
    return {c: nivel * quieres[c] - tienes.get(c, 0.0) for c in dentro}


def para_clavarlo(valores: list[Valor], reparto: dict[str, float]) -> float | None:
    """Lo que habría que meter para tener el reparto justo sin vender.

    None si tienes alguna que no entra en él: comprando no se quita.
    """
    if any(v.valor and not reparto.get(v.coin_id) for v in valores):
        return None
    suma = sum(reparto.values())
    hasta = max((v.valor / reparto[v.coin_id] for v in valores if v.valor), default=0)
    return hasta * suma - sum(v.valor for v in valores)
