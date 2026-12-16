"""/backup: la base de datos en un zip, y /restaurar para volver a ponerla."""

import io
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from . import database

DIAS = 7

# Lo máximo que Telegram deja subir a un bot.
MAX_BYTES = 50 * 1024 * 1024

GRANDE = (
    "📦 La copia pasa de 50 MB y Telegram no me deja mandarla. "
    "Baja HISTORY_DAYS o cópiala a mano del servidor."
)
FALLO = "No he podido mandarte la copia. Prueba en un rato."

# Para bajar un archivo, Telegram les deja a los bots bastante menos que para subirlo.
MAX_BAJAR = 20 * 1024 * 1024
# Ya descomprimida. Un zip pequeño puede traer dentro gigas de ceros.
MAX_ABIERTA = 500 * 1024 * 1024

PESA = (
    "📦 Esa copia pasa de 20 MB y Telegram no me deja bajarla. Descomprímela y pon "
    "el prices.db a mano en la carpeta data/ del servidor, con el bot parado."
)

# Con estas me vale para saber que es mía; las demás las crea init_db si faltan.
TABLAS = {"prices", "ajustes", "alertas_puntuales"}


class CopiaError(Exception):
    """El zip que me mandas no es una copia mía, o está rota."""


@dataclass(frozen=True)
class Contenido:
    """Lo que trae una copia, para que la reconozcas antes de ponerla."""

    movimientos: int
    alertas: int
    precios: int
    hasta: datetime | None  # el último precio guardado


def toca(ultima: date | None, hoy: date) -> bool:
    return ultima is None or (hoy - ultima).days >= DIAS


def nombre(hoy: date) -> str:
    return f"copia-cryptotracker-{hoy:%Y-%m-%d}.zip"


def pie(hoy: date) -> str:
    return (
        f"📦 <b>Copia de seguridad del {hoy:%d/%m/%Y}</b>\n"
        "Precios, compras, ventas y alertas. Lo del .env no va aquí: eso, con /copia."
    )


def crear(db_path: str) -> bytes:
    """El zip con la base de datos. Zip y no gz porque Windows lo abre solo."""
    with tempfile.TemporaryDirectory() as carpeta:
        copia = Path(carpeta) / Path(db_path).name
        database.volcar(db_path, str(copia))
        salida = io.BytesIO()
        with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as archivo:
            archivo.write(copia, copia.name)
    return salida.getvalue()


AYUDA = (
    "♻️ <b>Volver a poner una copia</b>\n"
    "1. Busca en este chat el zip de /backup (o el que llega cada semana)\n"
    "2. Mándamelo o reenvíamelo aquí, sin descomprimir\n"
    "3. Te digo lo que trae y, si te cuadra, pulsas Restaurar"
)


def _cuantos(n: int, uno: str, varios: str) -> str:
    return f"1 {uno}" if n == 1 else f"{n:,} {varios}".replace(",", ".")


def _lista(c: Contenido) -> str:
    return (
        f"🧾 {_cuantos(c.movimientos, 'compra o venta', 'compras y ventas')}\n"
        f"🔔 {_cuantos(c.alertas, 'alerta', 'alertas')}\n"
        f"📈 {_cuantos(c.precios, 'precio guardado', 'precios guardados')}"
    )


def pregunta(c: Contenido) -> str:
    """Lo que trae el zip, antes de pulsar Restaurar."""
    hasta = ""
    if c.hasta:
        hasta = f"\n🕐 El último, del {c.hasta.astimezone():%d/%m/%Y a las %H:%M}"
    return (
        f"♻️ <b>Copia leída</b>\n{_lista(c)}{hasta}\n\n"
        "⚠️ Si la restauras, cambia <b>todo</b> lo de ahora por esto: lo apuntado "
        "después de esa copia se quita. Lo de ahora lo guardo aparte en el servidor."
    )


def hecha(c: Contenido, db_path: str) -> str:
    return (
        f"✅ <b>Copia restaurada</b>\n{_lista(c)}\n\n"
        f"Lo que tenías antes está en <code>{Path(apartada(db_path)).name}</code>, en "
        "la carpeta de datos del servidor. Mira que esté todo con /cartera"
    )


def es_copia(contenido: bytes) -> bool:
    """Si en el zip hay una base de datos. El de Kraken, por ejemplo, trae CSV."""
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as archivo:
            return any(n.endswith(".db") for n in archivo.namelist())
    except zipfile.BadZipFile:
        return False


def _abrir(contenido: bytes, carpeta: str) -> str:
    """Deja la base del zip en carpeta y dice dónde."""
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as archivo:
            bases = [i for i in archivo.infolist() if i.filename.endswith(".db")]
            if len(bases) != 1:
                raise CopiaError("En ese zip no hay una copia mía.")
            if bases[0].file_size > MAX_ABIERTA:
                raise CopiaError("Esa copia es demasiado grande.")
            # Con mi nombre y no con el suyo: un ../ lo sacaría de la carpeta.
            ruta = Path(carpeta) / "copia.db"
            ruta.write_bytes(archivo.read(bases[0]))
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as e:
        raise CopiaError("Ese zip está roto o lleva contraseña.") from e
    return str(ruta)


def _mirar(ruta: str) -> Contenido:
    try:
        with closing(sqlite3.connect(ruta)) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise CopiaError("Esa copia está dañada, no me fío de ponerla.")
            hay = dict(conn.execute("SELECT name, type FROM sqlite_master"))
            # Las mías no llevan disparadores ni vistas: con ellos, la han tocado.
            if not hay.keys() >= TABLAS or {"trigger", "view"} & set(hay.values()):
                raise CopiaError("En ese zip no hay una copia mía.")

            def cuantos(tabla: str) -> int:
                if tabla not in hay:
                    return 0
                return conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]

            hasta = conn.execute("SELECT MAX(created_at) FROM prices").fetchone()[0]
            return Contenido(
                cuantos("movimientos"),
                cuantos("alertas_puntuales"),
                cuantos("prices"),
                datetime.fromisoformat(hasta) if hasta else None,
            )
    except (sqlite3.Error, ValueError, TypeError) as e:
        raise CopiaError("Esa copia está dañada, no me fío de ponerla.") from e


def leer(contenido: bytes) -> Contenido:
    """Lo que hay en el zip, sin tocar nada todavía."""
    with tempfile.TemporaryDirectory() as carpeta:
        return _mirar(_abrir(contenido, carpeta))


def apartada(db_path: str) -> str:
    """Dónde dejo lo que tenías: data/prices-antes.db."""
    ruta = Path(db_path)
    return str(ruta.with_name(f"{ruta.stem}-antes{ruta.suffix}"))


def restaurar(contenido: bytes, db_path: str) -> Contenido:
    """Cambia la base por la del zip. La de ahora la aparto antes, por si acaso."""
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = _abrir(contenido, carpeta)
        trae = _mirar(ruta)
        # Al día antes de ponerla: una copia vieja no trae las columnas nuevas.
        database.init_db(ruta)
        database.volcar(db_path, apartada(db_path))
        # Se vuelca dentro y no se cambia el archivo: el panel puede tenerlo abierto.
        database.volcar(ruta, db_path)
    return trae
