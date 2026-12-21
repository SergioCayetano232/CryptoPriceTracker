"""/avisos: encender y apagar los avisos del .env sin entrar a tocarlo."""

from dataclasses import dataclass, replace

from ..indicadores.rsi import PERIODO
from ..nucleo.config import MIN_DIAS_CALMA, MIN_DIAS_VOLUMEN, Config
from .cruce import LARGA

SI = ("si", "sí", "on")
NO = ("no", "off")


class AvisoError(Exception):
    """No existe ese aviso, o ahora mismo no se puede encender."""


@dataclass(frozen=True)
class Interruptor:
    nombre: str
    # Lo que se cambia en Config al encenderlo, si en el .env no hay nada puesto.
    valores: dict
    apagado: dict
    dias: int = 0  # los que tiene que guardar HISTORY_DAYS para que salte


def _de_si_o_no(nombre: str, campo: str, dias: int = 0) -> Interruptor:
    return Interruptor(nombre, {campo: True}, {campo: False}, dias)


AVISOS = {
    "brusco": Interruptor(
        "⚡ Se mueve de golpe",
        {"brusco_porcentaje": 8.0, "brusco_minutos": 60},
        {"brusco_porcentaje": None},
    ),
    "maximos": Interruptor(
        "📈 Máximos y mínimos", {"extremos_dias": 30}, {"extremos_dias": None}, 30
    ),
    "rsi": _de_si_o_no("🔥 RSI", "aviso_rsi", PERIODO + 1),
    "cruce": _de_si_o_no("🌟 Cruz dorada", "aviso_cruce", LARGA),
    "volumen": _de_si_o_no("📢 Volumen", "aviso_volumen", MIN_DIAS_VOLUMEN + 1),
    "calma": _de_si_o_no("🤫 Demasiada calma", "aviso_calma", MIN_DIAS_CALMA),
    "caida": Interruptor(
        "📉 Cae la cartera", {"caida_cartera": 20.0}, {"caida_cartera": None}
    ),
    "concentracion": Interruptor(
        "⚖️ Una pesa mucho", {"concentracion": 70.0}, {"concentracion": None}
    ),
    "721": _de_si_o_no("🧾 Modelo 721", "aviso_721"),
}

OTROS = {"caída": "caida", "concentración": "concentracion", "máximos": "maximos"}


def encendido(config: Config, clave: str) -> bool:
    campo = next(iter(AVISOS[clave].valores))
    return bool(getattr(config, campo))


def aplicar(config: Config, cambios: dict[str, bool]) -> Config:
    """La config con lo de /avisos encima. Lo que no has tocado, como en el .env."""
    for clave, quiere in cambios.items():
        # Si ya estaba encendido no toco nada: puede llevar tu 5% y no mi 8%.
        if clave not in AVISOS or quiere == encendido(config, clave):
            continue
        aviso = AVISOS[clave]
        config = replace(config, **(aviso.valores if quiere else aviso.apagado))
    return config


def interpretar(argumento: str) -> tuple[str, bool] | None:
    """'rsi si' -> ('rsi', True). None si solo quieres verlos."""
    partes = argumento.lower().split()
    if not partes:
        return None
    clave = OTROS.get(partes[0], partes[0])
    if clave not in AVISOS:
        raise AvisoError(f"No tengo ese aviso. Están: {', '.join(AVISOS)}")
    if len(partes) != 2 or partes[1] not in SI + NO:
        raise AvisoError(f"Dime si lo quieres o no: /avisos {clave} si")
    return clave, partes[1] in SI


def comprobar(config: Config, clave: str) -> None:
    """Las mismas pegas que pone el .env: encendido así no saltaría nunca."""
    dias = AVISOS[clave].dias
    if config.history_days and config.history_days < dias:
        raise AvisoError(
            f"Ese necesita {dias} días de precios y guardo {config.history_days}. "
            "Sube HISTORY_DAYS en el .env."
        )
    minutos = AVISOS[clave].valores.get("brusco_minutos")
    if minutos and minutos * 60 <= config.check_interval:
        raise AvisoError(
            "Consulto los precios muy de tarde en tarde para pillar eso. "
            "Baja CHECK_INTERVAL en el .env."
        )
    if clave == "721" and config.vs_currency != "eur":
        raise AvisoError("El del modelo 721 va en euros, y tu moneda es otra.")


def a_texto(cambios: dict[str, bool]) -> str:
    return ",".join(f"{c}={int(v)}" for c, v in sorted(cambios.items()))


def de_texto(texto: str) -> dict[str, bool]:
    pares = (p.split("=") for p in texto.split(",") if "=" in p)
    return {c: v == "1" for c, v in pares}
