"""/herencia: lo que tienes y dónde, para tu familia, sin ninguna clave."""

import re
from dataclasses import dataclass
from datetime import date

from ..avisos.recordar import QUITAR
from ..nucleo.simbolos import a_id

EJEMPLO = "/herencia btc Ledger en el cajón del escritorio"
EJEMPLO_NOTA = "/herencia nota Pregunta a mi hermana, sabe dónde está todo"
MAX = 200

# Una frase de recuperación son 12 o 24 palabras en inglés, todas de 3 a 8 letras.
# Una frase normal en español casi siempre lleva "el", "en", "de"... o tildes.
_PALABRA_SEMILLA = re.compile(r"[a-z]{3,8}")
_MIN_PALABRAS = 12
# Las claves privadas sueltas son largas: 51-52 en WIF, 64 en hexadecimal.
# Las direcciones bc1 pueden llegar a 62 y son públicas, así que esas pasan.
_LARGO_CLAVE = 50
_EXTENDIDAS = ("xprv", "yprv", "zprv", "tprv")


class HerenciaError(Exception):
    """Lo que escribiste en /herencia no se entiende o no se puede guardar."""


@dataclass(frozen=True)
class Linea:
    coin_id: str
    cantidad: float
    valor: float | None  # al precio de hoy; None si no hay precio
    donde: str | None


def parece_clave(texto: str) -> bool:
    """Si lo que quieres guardar tiene pinta de frase de recuperación o de clave."""
    palabras = texto.lower().split()
    if len(palabras) >= _MIN_PALABRAS and all(
        _PALABRA_SEMILLA.fullmatch(p) for p in palabras
    ):
        return True
    for p in texto.split():
        if p.lower().startswith(_EXTENDIDAS):
            return True
        if len(p) >= _LARGO_CLAVE and not p.lower().startswith("bc1"):
            return True
    return False


def interpretar(argumento: str) -> tuple:
    """('ver',), ('donde', id, texto o None) o ('nota', texto o None)."""
    partes = argumento.split(maxsplit=1)
    if not partes:
        return ("ver",)
    if len(partes) == 1:
        raise HerenciaError(f"Escríbelo así: {EJEMPLO}, o {EJEMPLO_NOTA}")

    primera, resto = partes[0].lower(), partes[1].strip()
    borrar = resto.lower() in QUITAR
    if not borrar:
        _comprobar(resto)
    if primera == "nota":
        return ("nota", None if borrar else resto)
    return ("donde", a_id(primera), None if borrar else resto)


def _comprobar(texto: str) -> None:
    if parece_clave(texto):
        raise HerenciaError(
            "⛔ Eso parece una frase de recuperación o una clave, y no la guardo. "
            "Aquí va solo DÓNDE está (en qué cajón, qué app, quién lo sabe), nunca "
            "la clave: este chat no es un sitio seguro para eso."
        )
    if len(texto) > MAX:
        raise HerenciaError(f"Es muy largo, como mucho {MAX} letras.")


def lineas(
    cartera: list,  # las Posicion de la cartera
    precios: dict[str, float],
    donde: dict[str, str],
) -> list[Linea]:
    """Lo que tienes, de lo que más vale a lo que menos."""
    lista = [
        Linea(
            p.coin_id,
            p.cantidad,
            p.cantidad * precios[p.coin_id] if p.coin_id in precios else None,
            donde.get(p.coin_id),
        )
        for p in cartera
        if p.cantidad > 0
    ]
    return sorted(lista, key=lambda x: -(x.valor or 0))


def nombre_archivo(hoy: date) -> str:
    return f"herencia-cripto-{hoy:%Y-%m-%d}.txt"


# Para el panel: el dónde es texto libre, así que busco nombres que conozco.
EXCHANGES = {
    "binance": "Binance",
    "coinbase": "Coinbase",
    "kraken": "Kraken",
    "bitpanda": "Bitpanda",
    "bit2me": "Bit2Me",
    "bitvavo": "Bitvavo",
    "kucoin": "KuCoin",
    "bybit": "Bybit",
    "okx": "OKX",
    "bitget": "Bitget",
    "bitstamp": "Bitstamp",
    "gemini": "Gemini",
    "crypto.com": "Crypto.com",
    "revolut": "Revolut",
    "trade republic": "Trade Republic",
}
MONEDEROS = {
    "ledger": "Ledger",
    "trezor": "Trezor",
    "bitbox": "BitBox",
    "coldcard": "Coldcard",
    "keystone": "Keystone",
    "tangem": "Tangem",
    "electrum": "Electrum",
    "sparrow": "Sparrow",
    "bluewallet": "BlueWallet",
    "blue wallet": "BlueWallet",
    "muun": "Muun",
    "metamask": "MetaMask",
    "phantom": "Phantom",
    "rabby": "Rabby",
    "trust wallet": "Trust Wallet",
    "exodus": "Exodus",
    "papel": "Papel",
}
OTROS = "Otros sitios"
SIN_APUNTAR = "Sin apuntar"


@dataclass(frozen=True)
class Sitio:
    nombre: str
    tipo: str  # "exchange", "monedero", "otro" o "nada"
    valor: float
    peso: float  # en % de lo que vale la cartera
    criptos: tuple[str, ...]


def sitio(texto: str | None) -> tuple[str, str]:
    """'Ledger en el cajón' -> ('Ledger', 'monedero'). El primero que salga."""
    if not texto:
        return SIN_APUNTAR, "nada"
    bajo = texto.lower()
    encontrados = []
    for nombres, tipo in ((EXCHANGES, "exchange"), (MONEDEROS, "monedero")):
        for clave, nombre in nombres.items():
            # Con bordes: "papel" no tiene que salir de "papeleta".
            hallado = re.search(rf"(?<![a-z0-9]){re.escape(clave)}(?![a-z0-9])", bajo)
            if hallado:
                encontrados.append((hallado.start(), nombre, tipo))
    if not encontrados:
        return OTROS, "otro"
    _, nombre, tipo = min(encontrados)
    return nombre, tipo


def sitios(lista: list[Linea]) -> list[Sitio]:
    """Lo que hay en cada sitio, del que más guarda al que menos.

    Vacío si no has apuntado dónde está ninguna: así no sale un "todo sin apuntar".
    """
    con_valor = [x for x in lista if x.valor]
    if not any(x.donde for x in con_valor):
        return []
    total = sum(x.valor for x in con_valor)
    grupos: dict[tuple[str, str], list[Linea]] = {}
    for x in con_valor:
        grupos.setdefault(sitio(x.donde), []).append(x)
    salen = [
        Sitio(
            nombre,
            tipo,
            sum(x.valor for x in lineas_),
            sum(x.valor for x in lineas_) / total * 100,
            tuple(x.coin_id for x in lineas_),
        )
        for (nombre, tipo), lineas_ in grupos.items()
    ]
    # Lo que falta por apuntar, al final, que es lo menos interesante.
    return sorted(salen, key=lambda s: (s.tipo == "nada", -s.valor))


def en_exchanges(lista: list[Sitio]) -> float:
    """El % de la cartera que está en un exchange."""
    return sum(s.peso for s in lista if s.tipo == "exchange")
