"""Guarda el historico de precios en SQLite."""

import json
import logging
import sqlite3
from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from ..avisos.alerta_media import AlertaMedia
from ..avisos.alerta_media import guardar as texto_medias
from ..avisos.alerta_media import leer as leer_medias
from ..avisos.alertaratio import AlertaRatio
from ..avisos.avisados import Aviso
from ..avisos.aviso_altseason import Estado as EstadoAltseason
from ..avisos.aviso_altseason import guardar as texto_altseason
from ..avisos.aviso_altseason import leer as leer_altseason
from ..avisos.aviso_dominancia import AvisoDominancia
from ..avisos.aviso_dominancia import a_texto as texto_dominancia
from ..avisos.aviso_dominancia import de_texto as leer_dominancia
from ..avisos.aviso_maximo import AvisoMaximo
from ..avisos.aviso_maximo import guardar as texto_maximos
from ..avisos.aviso_maximo import leer as leer_maximos
from ..avisos.aviso_miedo import Estado as EstadoMiedo
from ..avisos.aviso_miedo import guardar as texto_miedo
from ..avisos.aviso_miedo import leer as leer_miedo
from ..avisos.aviso_patron import guardar as texto_patrones
from ..avisos.aviso_patron import leer as leer_patrones
from ..avisos.aviso_puesto import AvisoPuesto
from ..avisos.aviso_puesto import a_texto as texto_puesto
from ..avisos.aviso_puesto import de_texto as leer_puesto
from ..avisos.aviso_racha import AvisoRacha
from ..avisos.aviso_racha import guardar as texto_rachas
from ..avisos.aviso_racha import leer as leer_rachas
from ..avisos.aviso_semaforo import AvisoSemaforo
from ..avisos.aviso_semaforo import guardar as texto_semaforos
from ..avisos.aviso_semaforo import leer as leer_semaforos
from ..avisos.aviso_supertrend import AvisoSupertrend
from ..avisos.aviso_supertrend import guardar as texto_supertrend
from ..avisos.aviso_supertrend import leer as leer_supertrend
from ..avisos.aviso_tendencias import Estado as EstadoTendencias
from ..avisos.aviso_tendencias import a_texto as texto_tendencias
from ..avisos.aviso_tendencias import de_texto as leer_tendencias
from ..avisos.cada import Programado
from ..avisos.cada import a_texto as texto_cada
from ..avisos.cada import de_texto as leer_cada
from ..avisos.condicion import Condicion
from ..avisos.condicion import leer as leer_condicion
from ..avisos.juntas import Pareja
from ..avisos.luego import Luego
from ..avisos.luego import a_texto as texto_luego
from ..avisos.luego import de_texto as leer_luego
from ..avisos.puntuales import Puntual, Saltada
from ..avisos.recordar import Recordatorio, a_texto, de_texto
from ..avisos.rezagada import Rezagada
from ..avisos.voto import Voto
from ..curiosidades.prediccion import Prediccion
from ..indicadores.dominancia import Foto
from ..indicadores.funding import Vigilado
from ..indicadores.longshort import Vigilado as VigiladoLongShort
from ..inversion.fantasma import Fantasma
from ..inversion.fantasma import a_texto as texto_fantasma
from ..inversion.fantasma import de_texto as leer_fantasma
from ..inversion.movimientos import Movimiento
from ..inversion.pienso import Pienso
from ..inversion.pienso import a_texto as texto_pienso
from ..inversion.pienso import de_texto as leer_pienso
from ..inversion.tesis import Tesis
from ..inversion.tesis import a_texto as texto_tesis
from ..inversion.tesis import de_texto as leer_tesis
from .config import Posicion
from .usuarios import Invitado

logger = logging.getLogger(__name__)

# Guardamos la hora en UTC para que el historico no de saltos raros
# con los cambios de hora de verano.
SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    coin_id    TEXT    NOT NULL,
    price      REAL    NOT NULL,
    currency   TEXT    NOT NULL,
    created_at TEXT    NOT NULL,
    volume     REAL
);

CREATE INDEX IF NOT EXISTS idx_prices_coin_fecha
    ON prices (coin_id, created_at DESC);

-- Por donde iba cada cripto la ultima vez: la zona (bajo/normal/alto) si
-- vigila un rango, el ultimo nivel si va por pasos, o "%precio" si va por %.
-- Guardarlo aqui evita repetir el mismo aviso al reiniciar el programa.
CREATE TABLE IF NOT EXISTS alert_state (
    coin_id    TEXT PRIMARY KEY,
    estado     TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Ajustes sueltos: el silencio, la de cada cripto callada, el ultimo resumen...
-- Una tabla de clave/valor evita tener que migrar cada vez que anada algo.
CREATE TABLE IF NOT EXISTS ajustes (
    clave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

-- Las de /alerta: avisan una vez y se borran. sube = 1 si espera a que suba.
-- caduca_at NULL es que no caduca.
CREATE TABLE IF NOT EXISTS alertas_puntuales (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    coin_id    TEXT    NOT NULL,
    objetivo   REAL    NOT NULL,
    sube       INTEGER NOT NULL,
    currency   TEXT    NOT NULL,
    created_at TEXT    NOT NULL,
    caduca_at  TEXT,
    nota       TEXT,
    condicion  TEXT,
    repite     INTEGER,
    dormida    INTEGER,
    pausada    INTEGER,
    pausada_hasta TEXT
);

-- Las de /alerta que ya avisaron, para /alertas saltadas.
CREATE TABLE IF NOT EXISTS alertas_saltadas (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    coin_id    TEXT    NOT NULL,
    objetivo   REAL    NOT NULL,
    sube       INTEGER NOT NULL,
    precio     REAL    NOT NULL,
    currency   TEXT    NOT NULL,
    salto_at   TEXT    NOT NULL,
    created_at TEXT,
    nota       TEXT
);

-- Lo que cambias por Telegram encima del WATCHLIST del .env. regla va con el
-- mismo formato (solana:%5.0), y NULL es que la dejaste. de_cero = 1 hasta
-- que un ciclo olvide por donde iba con la regla vieja.
CREATE TABLE IF NOT EXISTS watchlist_cambios (
    coin_id    TEXT PRIMARY KEY,
    regla      TEXT,
    de_cero    INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

-- Lo que cambias de la cartera por Telegram encima del PORTFOLIO del .env.
-- cantidad NULL es que la vendiste toda.
CREATE TABLE IF NOT EXISTS cartera_cambios (
    coin_id    TEXT PRIMARY KEY,
    cantidad   REAL,
    invertido  REAL,
    updated_at TEXT NOT NULL
);

-- Cada /compra y /venta con como estaba la cripto justo antes, que es lo que
-- se vuelve a poner al deshacerla. antes_cantidad NULL es que no la tenias.
CREATE TABLE IF NOT EXISTS movimientos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    coin_id         TEXT NOT NULL,
    tipo            TEXT NOT NULL,
    cantidad        REAL NOT NULL,
    coste           REAL,
    antes_cantidad  REAL,
    antes_invertido REAL,
    created_at      TEXT NOT NULL,
    nota            TEXT,
    comision        REAL,
    emocion         TEXT
);

-- Las de /prediccion. real NULL es que aún no ha llegado el domingo.
CREATE TABLE IF NOT EXISTS predicciones (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    coin_id    TEXT NOT NULL,
    currency   TEXT NOT NULL,
    hecha_at   TEXT NOT NULL,
    cierre_at  TEXT NOT NULL,
    entonces   REAL NOT NULL,
    predicho   REAL NOT NULL,
    real       REAL
);

-- Una foto al día de qué parte del mercado es cada una, para /dominancia.
-- CoinGecko solo da la de ahora.
CREATE TABLE IF NOT EXISTS dominancia (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    bitcoin    REAL NOT NULL,
    ethereum   REAL,
    estables   REAL
);

-- La gente a la que has invitado. Sus cosas van en data/usuarios/<chat>.db;
-- estas dos tablas solo están en la tuya.
CREATE TABLE IF NOT EXISTS invitados (
    chat_id  TEXT PRIMARY KEY,
    nombre   TEXT,
    alta_at  TEXT NOT NULL
);

-- Los códigos de /invitar que aún no ha usado nadie.
CREATE TABLE IF NOT EXISTS invitaciones (
    codigo     TEXT PRIMARY KEY,
    caduca_at  TEXT NOT NULL
);
"""

# Clave donde se guarda hasta cuando callamos, en ISO y UTC.
SILENCIO = "silenciado_hasta"
# Desde cuándo, para contarte al volver lo que te has perdido.
SILENCIO_DESDE = "silenciado_desde"
# El % del /mute ... salvo 10%. Sin fila, callado del todo.
SILENCIO_SALVO = "silenciado_salvo"

# Dia del ultimo resumen diario, para no mandarlo dos veces si se reinicia.
ULTIMO_RESUMEN = "ultimo_resumen"
ULTIMO_SEMANAL = "ultimo_semanal"
ULTIMO_MENSUAL = "ultimo_mensual"
ULTIMO_ANUAL = "ultimo_anual"
ULTIMA_COPIA = "ultima_copia"

# La hora del resumen puesta con /horario, encima de la del .env. Vacio es sin resumen.
HORA_RESUMEN = "hora_resumen"
# Lo quitado con /resumen sin miedo, separado por comas. Sin fila, sale todo.
RESUMEN_SIN = "resumen_sin"
# Las horas sin sonido puestas con /dormir, encima de HORAS_TRANQUILAS. Vacío es nunca.
HORAS_DORMIR = "horas_dormir"
# Las de /dormir findes. Sin fila, las mismas que los demás días.
HORAS_FINDE = "horas_dormir_finde"
MAX_SALTADAS = 200
# Los encendidos y apagados con /avisos, encima de los del .env: "rsi=1,calma=0".
AVISOS_CAMBIADOS = "avisos_cambiados"
IMAGENES = "imagenes"
BAJON = "bajon_cartera"
# La cifra redonda más alta que ya pasó la cartera. Sin fila, aún no se ha mirado.
HITO = "hito_cartera"
# Lo que te permites comprar al mes, puesto con /limite. Sin fila, sin límite.
LIMITE_COMPRAS = "limite_compras"
# La cripto de la que ya se avisó que pesaba demasiado. Sin fila, de ninguna.
CONCENTRADA = "concentracion_cartera"
# El día que se mandó en diciembre lo de /compensar, para no repetirlo.
AVISO_COMPENSAR = "aviso_compensar"
# El día que se avisó en abril de que ya se puede hacer la Renta.
AVISO_RENTA = "aviso_renta"
# El día que se avisó de que la cartera pasaba del límite del modelo 721.
AVISO_721 = "aviso_721"
# La cartera de mentira de /fantasma, entera en JSON.
FANTASMA = "fantasma"
# Con el *, ninguna cripto se puede llamar así.
NOTA_HERENCIA = "*nota"
# El reparto de /ideal, en JSON, y si ya se avisó de que la cartera se alejó.
IDEAL = "reparto_ideal"
IDEAL_AVISADO = "reparto_ideal_avisado"
# La cifra de /meta y si ya se avisó de que llegaste, como 'cifra|avisada'.
META = "meta"
# Las de /meta btc 0.1, en JSON: la cantidad y si ya se avisó.
METAS_CRIPTO = "metas_cripto"
# A cuántos sat/vB avisar de que mover bitcoin está barato. Sin fila, sin aviso.
AVISO_COMISIONRED = "aviso_comisionred"
# Lo mismo con el gas de Ethereum, en gwei: lleva decimales.
AVISO_GWEI = "aviso_gwei"
# Lo de /tendencias avisa, en JSON. Sin fila, no está puesto.
AVISO_TENDENCIAS = "aviso_tendencias"
# Lo de /miedo avisa, en JSON. Sin fila, no está puesto.
AVISO_MIEDO = "aviso_miedo"
# Lo de /altseason avisa, en JSON. Sin fila, no está puesto.
AVISO_ALTSEASON = "aviso_altseason"
# Las de /puesto sol avisa 10 y cuándo se miró, en JSON. Sin fila, ninguna.
AVISOS_PUESTO = "avisos_puesto"
# El de /dominancia avisa: nivel|sube o baja|cuándo se puso. Sin fila, no está.
AVISO_DOMINANCIA = "aviso_dominancia"
# Las de /alerta btc media200, en JSON. Sin fila, ninguna.
ALERTAS_MEDIA = "alertas_media"
# Las de /racha btc avisa 5, en JSON. Sin fila, ninguna.
AVISOS_RACHA = "avisos_racha"
# Las de /ath btc avisa y el máximo que sé de cada una, en JSON.
AVISOS_MAXIMO = "avisos_maximo"
# Las de /semaforo btc avisa, en JSON. Sin fila, ninguna.
AVISOS_SEMAFORO = "avisos_semaforo"
# Las de /supertrend btc avisa y hacia dónde iba cada una, en JSON.
AVISOS_SUPERTREND = "avisos_supertrend"
# Las de /patron btc avisa y el último día que miré cada una, en JSON.
AVISOS_PATRON = "avisos_patron"
# La última encuesta de /encuesta, en JSON. Sin fila, no la tienes puesta.
ENCUESTA = "encuesta"
# Los de /atajo, en JSON. Sin fila, ninguno.
ATAJOS = "atajos"
# El id del mensaje fijado de /envivo. Sin fila, no hay ninguno.
ENVIVO = "envivo"
# Las del último /quitar, en JSON, para el botón de deshacer.
QUITADAS = "alertas_quitadas"
# Lo que una alerta lleva aparte, en ajustes: tipo:número de la alerta.
EXTRAS_ALERTA = ("movil", "stop", "pareja")


class DatabaseError(Exception):
    """Algo fallo al hablar con SQLite."""


@contextmanager
def _connect(db_path: str):
    """Abre la conexion, hace commit si va bien y la cierra siempre."""
    try:
        conn = sqlite3.connect(db_path)
        # Devuelve filas tipo dict (row["price"]) en vez de tuplas.
        conn.row_factory = sqlite3.Row
    except sqlite3.Error as e:
        raise DatabaseError(f"No se pudo abrir la base de datos: {e}") from e

    try:
        yield conn
        conn.commit()
    except sqlite3.Error as e:
        conn.rollback()
        raise DatabaseError(f"Error en la base de datos: {e}") from e
    finally:
        conn.close()


def primer_dia(db_path: str, coin_ids: list[str], currency: str) -> date | None:
    """Desde cuándo tengo el precio de todas esas a la vez. None si falta alguna."""
    with _connect(db_path) as conn:
        fechas = [
            conn.execute(
                "SELECT MIN(created_at) FROM prices WHERE coin_id = ? AND currency = ?",
                (c, currency),
            ).fetchone()[0]
            for c in coin_ids
        ]
    if not fechas or None in fechas:
        return None
    return max(datetime.fromisoformat(f).astimezone().date() for f in fechas)


def huella(db_path: str) -> int:
    """Cambia si se guarda algo tuyo: una compra, una alerta, un ajuste..."""
    with _connect(db_path) as conn:
        tablas = [
            f["name"]
            for f in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            # Los precios los guarda cualquier consulta, hasta /status.
            if f["name"] not in ("prices", "dominancia", "sqlite_sequence")
        ]
        return hash(
            tuple(
                (t, tuple(tuple(f) for f in conn.execute(f'SELECT * FROM "{t}"')))
                for t in tablas
            )
        )


def init_db(db_path: str) -> None:
    """Crea el archivo y la tabla si no existen. Se puede llamar siempre."""
    # Si DATABASE_PATH apunta a data/prices.db, hay que crear data/ antes.
    parent = Path(db_path).parent
    if parent and not parent.exists():
        try:
            parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise DatabaseError(f"No se pudo crear la carpeta {parent}: {e}") from e

    with _connect(db_path) as conn:
        conn.executescript(SCHEMA)
        _columnas_nuevas(conn)

    logger.debug("Base de datos lista en %s", db_path)


# Las que se han añadido despues: el CREATE TABLE no las mete en una tabla
# que ya existia, asi que se añaden aqui al arrancar.
COLUMNAS_NUEVAS = [
    ("alertas_puntuales", "caduca_at", "TEXT"),
    ("alertas_puntuales", "nota", "TEXT"),
    ("movimientos", "nota", "TEXT"),
    ("prices", "volume", "REAL"),
    ("movimientos", "comision", "REAL"),
    ("alertas_puntuales", "condicion", "TEXT"),
    ("movimientos", "emocion", "TEXT"),
    # Las de /alerta ... siempre. En las de antes quedan a NULL: una vez y se borran.
    ("alertas_puntuales", "repite", "INTEGER"),
    ("alertas_puntuales", "dormida", "INTEGER"),
    # Las de /pausar. A NULL, como estaban: avisando.
    ("alertas_puntuales", "pausada", "INTEGER"),
    # Hasta cuándo, si lo dijiste. A NULL, hasta que mandes /reanudar.
    ("alertas_puntuales", "pausada_hasta", "TEXT"),
]


def _columnas_nuevas(conn: sqlite3.Connection) -> None:
    for tabla, columna, tipo in COLUMNAS_NUEVAS:
        tiene = {f["name"] for f in conn.execute(f"PRAGMA table_info({tabla})")}
        if columna not in tiene:
            conn.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {tipo}")
            logger.info("Añadida la columna %s a %s", columna, tabla)


def save_prices(
    db_path: str,
    prices: dict[str, float],
    currency: str,
    volumenes: dict[str, float] | None = None,
) -> int:
    """Guarda una tanda de precios. Devuelve cuantas filas metio."""
    if not prices:
        return 0

    # Misma marca de tiempo para toda la tanda: son de la misma consulta.
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    volumenes = volumenes or {}
    filas = [
        (coin_id, precio, currency, ahora, volumenes.get(coin_id))
        for coin_id, precio in prices.items()
    ]

    with _connect(db_path) as conn:
        conn.executemany(
            "INSERT INTO prices (coin_id, price, currency, created_at, volume) "
            "VALUES (?, ?, ?, ?, ?)",
            filas,
        )

    logger.debug("Guardados %d precios", len(filas))
    return len(filas)


def volcar(db_path: str, destino: str) -> None:
    """Copia la base entera. El archivo a pelo se puede pillar a media escritura."""
    with _connect(db_path) as conn:
        copia = sqlite3.connect(destino)
        try:
            conn.backup(copia)
        finally:
            copia.close()


def guardar_serie(
    db_path: str, coin_id: str, puntos: list[tuple[datetime, float]], currency: str
) -> int:
    """Guarda precios con su fecha, los de /rellenar. Devuelve cuantos metio."""
    filas = [
        (coin_id, precio, currency, cuando.isoformat(timespec="seconds"))
        for cuando, precio in puntos
    ]
    with _connect(db_path) as conn:
        conn.executemany(
            "INSERT INTO prices (coin_id, price, currency, created_at) "
            "VALUES (?, ?, ?, ?)",
            filas,
        )
    return len(filas)


def purge_old_prices(db_path: str, dias: int) -> int:
    """Borra los precios mas viejos que `dias`. Devuelve cuantos borro."""
    if dias <= 0:
        return 0

    corte = (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat(
        timespec="seconds"
    )

    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM prices WHERE created_at < ?", (corte,))
        borradas = cursor.rowcount

    if borradas > 0:
        logger.info("Purgados %d precios de mas de %d dias", borradas, dias)

    return borradas


def get_last_price(db_path: str, coin_id: str) -> float | None:
    """Ultimo precio guardado de una cripto, o None si no hay ninguno."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT price FROM prices WHERE coin_id = ? "
            "ORDER BY created_at DESC, id DESC LIMIT 1",
            (coin_id,),
        ).fetchone()

    return fila["price"] if fila else None


def precio_antes(db_path: str, coin_id: str, antes: datetime) -> float | None:
    """El último guardado antes de ese momento: el del ciclo anterior."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT price FROM prices WHERE coin_id = ? AND created_at < ? "
            "ORDER BY created_at DESC, id DESC LIMIT 1",
            (coin_id, antes.isoformat(timespec="seconds")),
        ).fetchone()
    return fila["price"] if fila else None


def ultimo_guardado(db_path: str) -> datetime | None:
    """Cuando se guardo el ultimo precio, de la cripto que sea."""
    with _connect(db_path) as conn:
        fila = conn.execute("SELECT MAX(created_at) AS cuando FROM prices").fetchone()

    return datetime.fromisoformat(fila["cuando"]) if fila["cuando"] else None


def guardados(db_path: str) -> tuple[int, datetime | None]:
    """Cuantos precios hay guardados y de cuando es el mas viejo."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT COUNT(*) AS cuantos, MIN(created_at) AS desde FROM prices"
        ).fetchone()

    desde = datetime.fromisoformat(fila["desde"]) if fila["desde"] else None
    return fila["cuantos"], desde


def get_price_at(
    db_path: str, coin_id: str, horas: int, margen: int = 12
) -> float | None:
    """Precio guardado mas cercano a hace `horas`, mirando solo hacia atras.

    Solo vale si es de esa franja: `margen` horas antes como mucho. Si el
    bot ha estado parado una semana, lo mas reciente es de hace siete dias
    y llamar a eso "variacion en 24h" seria mentira. Mejor no decir nada.
    """
    ahora = datetime.now(timezone.utc)
    corte = (ahora - timedelta(hours=horas)).isoformat(timespec="seconds")
    limite = (ahora - timedelta(hours=horas + margen)).isoformat(timespec="seconds")

    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT price FROM prices WHERE coin_id = ? "
            "AND created_at <= ? AND created_at >= ? "
            "ORDER BY created_at DESC, id DESC LIMIT 1",
            (coin_id, corte, limite),
        ).fetchone()

    return fila["price"] if fila else None


def get_prices_since(
    db_path: str, coin_id: str, horas: int, currency: str
) -> list[float]:
    """Precios de las ultimas `horas`, del mas viejo al mas nuevo."""
    desde = datetime.now(timezone.utc) - timedelta(hours=horas)
    return get_prices_desde(db_path, coin_id, desde, currency)


def get_serie(
    db_path: str, coin_id: str, horas: float, currency: str
) -> list[tuple[datetime, float]]:
    """Como get_prices_since, pero con la hora de cada precio, para dibujarlo."""
    desde = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat(
        timespec="seconds"
    )

    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT created_at, price FROM prices WHERE coin_id = ? AND currency = ? "
            "AND created_at >= ? ORDER BY created_at, id",
            (coin_id, currency, desde),
        ).fetchall()

    return [(datetime.fromisoformat(f["created_at"]), f["price"]) for f in filas]


def get_volumenes(
    db_path: str,
    coin_id: str,
    horas: float,
    currency: str,
    cada: int | None = None,
) -> list[tuple[datetime, float]]:
    """Como get_serie, con lo negociado en 24 h. Lo de antes de guardarlo no sale.
    cada, como en get_series."""
    desde = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat(
        timespec="seconds"
    )

    with _connect(db_path) as conn:
        filas = conn.execute(
            f"SELECT {'MAX(created_at) AS ' if cada else ''}created_at, volume "
            "FROM prices WHERE coin_id = ? "
            "AND currency = ? AND prices.created_at >= ? AND volume IS NOT NULL "
            f"{_por_trozos(cada)}ORDER BY prices.created_at, id",
            (coin_id, currency, desde),
        ).fetchall()

    return [(datetime.fromisoformat(f["created_at"]), f["volume"]) for f in filas]


def guardar_dominancia(db_path: str, foto: Foto) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO dominancia (created_at, bitcoin, ethereum, estables) "
            "VALUES (?, ?, ?, ?)",
            (
                foto.cuando.isoformat(timespec="seconds"),
                foto.bitcoin,
                foto.ethereum,
                foto.estables,
            ),
        )


def get_dominancia(db_path: str, horas: float) -> list[Foto]:
    desde = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat(
        timespec="seconds"
    )
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT * FROM dominancia WHERE created_at >= ? ORDER BY created_at",
            (desde,),
        ).fetchall()
    return [
        Foto(
            datetime.fromisoformat(f["created_at"]),
            f["bitcoin"],
            f["ethereum"],
            f["estables"],
        )
        for f in filas
    ]


def ultima_dominancia(db_path: str) -> datetime | None:
    with _connect(db_path) as conn:
        fila = conn.execute("SELECT MAX(created_at) AS c FROM dominancia").fetchone()
    return datetime.fromisoformat(fila["c"]) if fila["c"] else None


def _por_trozos(cada: int | None) -> str:
    """El GROUP BY para quedarse con una fila cada tantas horas."""
    if not cada:
        return ""
    return (
        "GROUP BY coin_id, substr(prices.created_at, 1, 10), "
        f"substr(prices.created_at, 12, 2) / {int(cada)} "
    )


def get_series(
    db_path: str,
    coin_ids: list[str],
    horas: float,
    currency: str,
    cada: int | None = None,
) -> list[tuple[datetime, str, float]]:
    """(cuando, cripto, precio) de varias criptos a la vez, por orden de fecha.

    Con cada, solo el último de cada tantas horas: los elige SQLite, que traerse un
    año entero para dibujar una línea es mucho."""
    if not coin_ids:
        return []

    desde = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat(
        timespec="seconds"
    )
    huecos = ", ".join("?" * len(coin_ids))
    with _connect(db_path) as conn:
        filas = conn.execute(
            f"SELECT {'MAX(created_at) AS ' if cada else ''}created_at, coin_id, price "
            "FROM prices "
            f"WHERE coin_id IN ({huecos}) AND currency = ? AND prices.created_at >= ? "
            f"{_por_trozos(cada)}ORDER BY prices.created_at, id",
            (*coin_ids, currency, desde),
        ).fetchall()

    return [
        (datetime.fromisoformat(f["created_at"]), f["coin_id"], f["price"])
        for f in filas
    ]


def cierres_diarios(
    db_path: str, coin_ids: list[str], dias: int, currency: str
) -> list[tuple[date, str, float]]:
    """(día, cripto, último precio de ese día), en la hora de aquí.

    Lo hace SQLite: para un año de precios cada cinco minutos, traerlos todos a
    Python en cada refresco del panel sería mucho para quedarse con uno al día."""
    if not coin_ids:
        return []
    desde = (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat(
        timespec="seconds"
    )
    huecos = ", ".join("?" * len(coin_ids))
    with _connect(db_path) as conn:
        # Con MAX() en un GROUP BY, SQLite da el precio de esa misma fila.
        filas = conn.execute(
            f"SELECT date(created_at, 'localtime') AS dia, coin_id, price, "
            f"MAX(created_at) FROM prices "
            f"WHERE coin_id IN ({huecos}) AND currency = ? AND created_at >= ? "
            "GROUP BY coin_id, dia ORDER BY dia",
            (*coin_ids, currency, desde),
        ).fetchall()
    return [(date.fromisoformat(f["dia"]), f["coin_id"], f["price"]) for f in filas]


def medias_por_hora(
    db_path: str, coin_id: str, dias: int, currency: str
) -> list[tuple[datetime, float]]:
    """(hora de aquí, precio medio en esa hora). Para el mapa de horas del panel:
    igual que cierres_diarios, que lo agrupe SQLite y no Python en cada refresco."""
    desde = (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat(
        timespec="seconds"
    )
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT strftime('%Y-%m-%d %H:00', created_at, 'localtime') AS hora, "
            "AVG(price) AS precio FROM prices "
            "WHERE coin_id = ? AND currency = ? AND created_at >= ? "
            "GROUP BY hora ORDER BY hora",
            (coin_id, currency, desde),
        ).fetchall()
    # Sin zona: ya es la hora de aquí, y astimezone() la deja tal cual.
    return [(datetime.fromisoformat(f["hora"]), f["precio"]) for f in filas]


def get_prices_desde(
    db_path: str, coin_id: str, desde: datetime, currency: str
) -> list[float]:
    """Precios guardados a partir de `desde`, del mas viejo al mas nuevo."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT price FROM prices WHERE coin_id = ? AND currency = ? "
            "AND created_at >= ? ORDER BY created_at, id",
            (coin_id, currency, desde.isoformat(timespec="seconds")),
        ).fetchall()

    return [fila["price"] for fila in filas]


def load_state(db_path: str) -> dict[str, str]:
    """Lee por donde quedo cada cripto la ultima vez."""
    with _connect(db_path) as conn:
        filas = conn.execute("SELECT coin_id, estado FROM alert_state").fetchall()

    return {fila["coin_id"]: fila["estado"] for fila in filas}


def save_state(db_path: str, estado: dict[str, str]) -> None:
    """Guarda por donde va cada cripto, pisando lo anterior."""
    if not estado:
        return

    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    filas = [(coin_id, zona, ahora) for coin_id, zona in estado.items()]

    with _connect(db_path) as conn:
        # REPLACE actualiza si el coin_id ya existe, inserta si no.
        conn.executemany(
            "INSERT OR REPLACE INTO alert_state (coin_id, estado, updated_at) "
            "VALUES (?, ?, ?)",
            filas,
        )


def silenciar_hasta(
    db_path: str, cuando: datetime | None, salvo: float | None = None
) -> None:
    """Guarda hasta cuando no se avisa. None quita el silencio.

    Un /mute nuevo sin salvo quita el de antes: si no, uno de hace meses
    seguiría colándose."""
    with _connect(db_path) as conn:
        if salvo is None or cuando is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (SILENCIO_SALVO,))
        else:
            conn.execute(
                "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
                (SILENCIO_SALVO, repr(salvo)),
            )
        if cuando is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (SILENCIO,))
            return

        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (SILENCIO, cuando.isoformat(timespec="seconds")),
        )
        # IGNORE: si alargas el silencio, sigue contando desde el principio.
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        conn.execute(
            "INSERT OR IGNORE INTO ajustes (clave, valor) VALUES (?, ?)",
            (SILENCIO_DESDE, ahora),
        )


def inicio_silencio(db_path: str) -> datetime | None:
    """Cuándo empezó el último silencio, si aún no te he contado lo que pasó."""
    return _leer_fecha(db_path, SILENCIO_DESDE)


def acabar_silencio(db_path: str) -> datetime | None:
    """Como inicio_silencio, pero lo borra: ya está contado."""
    desde = inicio_silencio(db_path)
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM ajustes WHERE clave = ?", (SILENCIO_DESDE,))
    return desde


def silenciado_hasta(db_path: str) -> datetime | None:
    """Hasta cuando estan callados los avisos, o None si no lo estan."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (SILENCIO,)
        ).fetchone()

    if not fila:
        return None

    try:
        cuando = datetime.fromisoformat(fila["valor"])
    except ValueError:
        logger.warning("El silencio guardado no se entiende: %r", fila["valor"])
        return None

    # Ya paso la hora: se acabo el silencio.
    if cuando <= datetime.now(timezone.utc):
        return None

    return cuando


def silencio_salvo(db_path: str) -> float | None:
    """El % a partir del cual aviso aunque esté callado, si lo hay."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (SILENCIO_SALVO,)
        ).fetchone()
    try:
        return float(fila["valor"]) if fila else None
    except ValueError:
        return None


def ultimo_salvo(db_path: str, coin_id: str) -> datetime | None:
    return _leer_fecha(db_path, f"salvo:{coin_id}")


def guardar_salvo(db_path: str, coin_id: str, cuando: datetime) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"salvo:{coin_id}", cuando.isoformat(timespec="seconds")),
        )


def callar_cripto(db_path: str, coin_id: str, cuando: datetime | None) -> None:
    """Hasta cuando no se avisa de esta. None la vuelve a activar."""
    with _connect(db_path) as conn:
        if cuando is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (f"callada:{coin_id}",))
            return

        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"callada:{coin_id}", cuando.isoformat(timespec="seconds")),
        )


def criptos_calladas(db_path: str) -> dict[str, datetime]:
    """Las que tienen su propio /mute, con hasta cuando. Las ya pasadas no salen."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'callada:%'"
        ).fetchall()

    ahora = datetime.now(timezone.utc)
    calladas = {}
    for fila in filas:
        try:
            cuando = datetime.fromisoformat(fila["valor"])
        except ValueError:
            continue
        if cuando > ahora:
            calladas[fila["clave"].removeprefix("callada:")] = cuando
    return calladas


def descallar_todas(db_path: str) -> int:
    """Quita el /mute de todas las criptos. Devuelve cuantas lo tenian."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM ajustes WHERE clave LIKE 'callada:%'")
    return cursor.rowcount


def guardar_hora_resumen(db_path: str, hora: time | None) -> None:
    """La hora de /horario. None es que no quieres resumen."""
    valor = hora.strftime("%H:%M") if hora is not None else ""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (HORA_RESUMEN, valor),
        )


def hora_resumen(db_path: str) -> tuple[bool, time | None]:
    """(si la cambiaste con /horario, la hora). Sin cambiar, manda la del .env."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (HORA_RESUMEN,)
        ).fetchone()

    if not fila:
        return False, None
    if not fila["valor"]:
        return True, None
    try:
        return True, time.fromisoformat(fila["valor"])
    except ValueError:
        logger.warning("La hora del resumen no se entiende: %r", fila["valor"])
        return False, None


def guardar_dormir(
    db_path: str, tramo: tuple[time, time] | None, clave: str = HORAS_DORMIR
) -> None:
    """Lo de /dormir. None es que suenen siempre."""
    valor = f"{tramo[0]:%H:%M}-{tramo[1]:%H:%M}" if tramo else ""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (clave, valor),
        )


def finde_igual(db_path: str) -> None:
    """Quita lo de /dormir findes: los sábados y domingos, como los demás días."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM ajustes WHERE clave = ?", (HORAS_FINDE,))


def horas_dormir(
    db_path: str, clave: str = HORAS_DORMIR
) -> tuple[bool, tuple[time, time] | None]:
    """(si la cambiaste con /dormir, el tramo). Sin cambiar, manda el del .env."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (clave,)
        ).fetchone()

    if not fila:
        return False, None
    if not fila["valor"]:
        return True, None
    try:
        inicio, fin = fila["valor"].split("-")
        return True, (time.fromisoformat(inicio), time.fromisoformat(fin))
    except ValueError:
        logger.warning("Las horas de /dormir no se entienden: %r", fila["valor"])
        return False, None


def guardar_imagenes_oscuras(db_path: str, oscuras: bool) -> None:
    """Lo de /imagenes. Sin nada guardado van en claro, como siempre."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (IMAGENES, "oscuro" if oscuras else "claro"),
        )


def imagenes_oscuras(db_path: str) -> bool:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (IMAGENES,)
        ).fetchone()
    return bool(fila) and fila["valor"] == "oscuro"


def ultimo_resumen(db_path: str, clave: str = ULTIMO_RESUMEN) -> date | None:
    """Dia en que se mando el ultimo resumen: el diario, el semanal o el mensual."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (clave,)
        ).fetchone()

    if not fila:
        return None

    try:
        return date.fromisoformat(fila["valor"])
    except ValueError:
        return None


def guardar_resumen(db_path: str, dia: date, clave: str = ULTIMO_RESUMEN) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (clave, dia.isoformat()),
        )


def ultimo_brusco(db_path: str, coin_id: str) -> datetime | None:
    """Cuando se aviso del ultimo movimiento brusco de esta cripto."""
    return _leer_fecha(db_path, f"brusco:{coin_id}")


def ultimo_extremo(db_path: str, coin_id: str, estado: str) -> datetime | None:
    """Cuando se aviso del ultimo maximo (estado alto) o minimo (bajo)."""
    return _leer_fecha(db_path, f"extremo:{coin_id}:{estado}")


def guardar_extremo(db_path: str, coin_id: str, estado: str, cuando: datetime) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"extremo:{coin_id}:{estado}", cuando.isoformat(timespec="seconds")),
        )


def get_rango(
    db_path: str, coin_id: str, desde: datetime, hasta: datetime, currency: str
) -> tuple[datetime, float, float] | None:
    """(primer precio guardado, maximo, minimo) entre desde y hasta, sin hasta."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT MIN(created_at) AS primero, MAX(price) AS techo, "
            "MIN(price) AS suelo FROM prices WHERE coin_id = ? AND currency = ? "
            "AND created_at >= ? AND created_at < ?",
            (
                coin_id,
                currency,
                desde.isoformat(timespec="seconds"),
                hasta.isoformat(timespec="seconds"),
            ),
        ).fetchone()

    if fila["primero"] is None:
        return None
    return datetime.fromisoformat(fila["primero"]), fila["techo"], fila["suelo"]


def _leer_fecha(db_path: str, clave: str) -> datetime | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (clave,)
        ).fetchone()

    if not fila:
        return None

    try:
        return datetime.fromisoformat(fila["valor"])
    except ValueError:
        return None


def guardar_brusco(db_path: str, coin_id: str, cuando: datetime) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"brusco:{coin_id}", cuando.isoformat(timespec="seconds")),
        )


def ultimo_bajon(db_path: str) -> tuple[datetime, int] | None:
    """(cuándo fue el récord, escalón) del último aviso de CAIDA_CARTERA."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (BAJON,)
        ).fetchone()

    if not fila:
        return None

    cuando, _, escalon = fila["valor"].partition("|")
    try:
        return datetime.fromisoformat(cuando), int(escalon)
    except ValueError:
        return None


def guardar_bajon(db_path: str, record: datetime, escalon: int) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (BAJON, f"{record.isoformat()}|{escalon}"),
        )


def ultimo_hito(db_path: str) -> float | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (HITO,)
        ).fetchone()
    return float(fila["valor"]) if fila else None


def guardar_hito(db_path: str, hito: float) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (HITO, repr(hito)),
        )


def ultima_concentracion(db_path: str) -> str | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (CONCENTRADA,)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_concentracion(db_path: str, coin_id: str | None) -> None:
    with _connect(db_path) as conn:
        if coin_id is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (CONCENTRADA,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (CONCENTRADA, coin_id),
        )


def reparto_ideal(db_path: str) -> str | None:
    """Lo guardado con /ideal, tal cual. None si no hay."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (IDEAL,)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_reparto_ideal(db_path: str, texto: str | None) -> None:
    """None lo quita. Uno nuevo empieza sin avisar: el aviso era del de antes."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM ajustes WHERE clave = ?", (IDEAL_AVISADO,))
        if texto is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (IDEAL,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (IDEAL, texto),
        )


def meta(db_path: str) -> str | None:
    """Lo guardado con /meta, tal cual. None si no hay."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (META,)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_meta(db_path: str, texto: str | None) -> None:
    """None la quita."""
    with _connect(db_path) as conn:
        if texto is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (META,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (META, texto),
        )


def resumen_sin(db_path: str) -> frozenset[str]:
    """Las partes que no quieres en el resumen del día."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (RESUMEN_SIN,)
        ).fetchone()
    return frozenset(fila["valor"].split(",")) if fila else frozenset()


def guardar_resumen_sin(db_path: str, partes: frozenset[str]) -> None:
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM ajustes WHERE clave = ?", (RESUMEN_SIN,))
        if partes:
            conn.execute(
                "INSERT INTO ajustes (clave, valor) VALUES (?, ?)",
                (RESUMEN_SIN, ",".join(sorted(partes))),
            )


def avisos_cambiados(db_path: str) -> str:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISOS_CAMBIADOS,)
        ).fetchone()
    return fila["valor"] if fila else ""


def guardar_avisos_cambiados(db_path: str, texto: str) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISOS_CAMBIADOS, texto),
        )


def metas_cripto(db_path: str) -> str | None:
    """Lo guardado con /meta btc 0.1, tal cual. None si no hay."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (METAS_CRIPTO,)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_metas_cripto(db_path: str, texto: str) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (METAS_CRIPTO, texto),
        )


def atajos(db_path: str) -> str | None:
    """Lo guardado con /atajo, tal cual. None si no hay."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (ATAJOS,)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_atajos(db_path: str, texto: str) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (ATAJOS, texto),
        )


def ideal_avisado(db_path: str) -> bool:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT 1 FROM ajustes WHERE clave = ?", (IDEAL_AVISADO,)
        ).fetchone()
    return fila is not None


def marcar_ideal_avisado(db_path: str, avisado: bool) -> None:
    with _connect(db_path) as conn:
        if not avisado:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (IDEAL_AVISADO,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (IDEAL_AVISADO, "1"),
        )


def estables_avisadas(db_path: str) -> set[str]:
    """Las estables de las que ya se avisó que estaban fuera de su dólar."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave FROM ajustes WHERE clave LIKE 'estable:%'"
        ).fetchall()
    return {f["clave"].removeprefix("estable:") for f in filas}


def guardar_estable(db_path: str, coin_id: str, fuera: bool) -> None:
    with _connect(db_path) as conn:
        if not fuera:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (f"estable:{coin_id}",))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, '1')",
            (f"estable:{coin_id}",),
        )


def esperando_equilibrio(db_path: str) -> set[str]:
    """Las que estaban en pérdidas, para avisar cuando vuelvan a lo que costaron."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave FROM ajustes WHERE clave LIKE 'equilibrio:%'"
        ).fetchall()
    return {f["clave"].removeprefix("equilibrio:") for f in filas}


def guardar_equilibrio(db_path: str, coin_id: str, esperando: bool) -> None:
    clave = f"equilibrio:{coin_id}"
    with _connect(db_path) as conn:
        if not esperando:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (clave,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, '1')", (clave,)
        )


def limite_compras(db_path: str) -> float | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (LIMITE_COMPRAS,)
        ).fetchone()
    return float(fila["valor"]) if fila else None


def guardar_limite_compras(db_path: str, limite: float | None) -> None:
    with _connect(db_path) as conn:
        if limite is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (LIMITE_COMPRAS,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (LIMITE_COMPRAS, repr(limite)),
        )


def aviso_tendencias(db_path: str) -> EstadoTendencias | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISO_TENDENCIAS,)
        ).fetchone()
    return leer_tendencias(fila["valor"]) if fila else None


def guardar_aviso_tendencias(db_path: str, e: EstadoTendencias | None) -> None:
    with _connect(db_path) as conn:
        if e is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISO_TENDENCIAS,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISO_TENDENCIAS, texto_tendencias(e)),
        )


def aviso_miedo(db_path: str) -> EstadoMiedo | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISO_MIEDO,)
        ).fetchone()
    return leer_miedo(fila["valor"]) if fila else None


def guardar_aviso_miedo(db_path: str, e: EstadoMiedo | None) -> None:
    with _connect(db_path) as conn:
        if e is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISO_MIEDO,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISO_MIEDO, texto_miedo(e)),
        )


def aviso_altseason(db_path: str) -> EstadoAltseason | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISO_ALTSEASON,)
        ).fetchone()
    return leer_altseason(fila["valor"]) if fila else None


def guardar_aviso_altseason(db_path: str, e: EstadoAltseason | None) -> None:
    with _connect(db_path) as conn:
        if e is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISO_ALTSEASON,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISO_ALTSEASON, texto_altseason(e)),
        )


def avisos_puesto(db_path: str) -> tuple[list[AvisoPuesto], datetime | None]:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISOS_PUESTO,)
        ).fetchone()
    return leer_puesto(fila["valor"]) if fila else ([], None)


def guardar_avisos_puesto(
    db_path: str, lista: list[AvisoPuesto], mirado: datetime | None
) -> None:
    with _connect(db_path) as conn:
        if not lista:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISOS_PUESTO,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISOS_PUESTO, texto_puesto(lista, mirado)),
        )


def alertas_media(db_path: str) -> list[AlertaMedia]:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (ALERTAS_MEDIA,)
        ).fetchone()
    return leer_medias(fila["valor"]) if fila else []


def guardar_alertas_media(db_path: str, lista: list[AlertaMedia]) -> None:
    with _connect(db_path) as conn:
        if not lista:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (ALERTAS_MEDIA,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (ALERTAS_MEDIA, texto_medias(lista)),
        )


def avisos_racha(db_path: str) -> list[AvisoRacha]:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISOS_RACHA,)
        ).fetchone()
    return leer_rachas(fila["valor"]) if fila else []


def guardar_avisos_racha(db_path: str, lista: list[AvisoRacha]) -> None:
    with _connect(db_path) as conn:
        if not lista:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISOS_RACHA,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISOS_RACHA, texto_rachas(lista)),
        )


def avisos_maximo(db_path: str) -> list[AvisoMaximo]:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISOS_MAXIMO,)
        ).fetchone()
    return leer_maximos(fila["valor"]) if fila else []


def guardar_avisos_maximo(db_path: str, lista: list[AvisoMaximo]) -> None:
    with _connect(db_path) as conn:
        if not lista:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISOS_MAXIMO,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISOS_MAXIMO, texto_maximos(lista)),
        )


def avisos_supertrend(db_path: str) -> list[AvisoSupertrend]:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISOS_SUPERTREND,)
        ).fetchone()
    return leer_supertrend(fila["valor"]) if fila else []


def guardar_avisos_supertrend(db_path: str, lista: list[AvisoSupertrend]) -> None:
    with _connect(db_path) as conn:
        if not lista:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISOS_SUPERTREND,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISOS_SUPERTREND, texto_supertrend(lista)),
        )


def avisos_semaforo(db_path: str) -> list[AvisoSemaforo]:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISOS_SEMAFORO,)
        ).fetchone()
    return leer_semaforos(fila["valor"]) if fila else []


def guardar_avisos_semaforo(db_path: str, lista: list[AvisoSemaforo]) -> None:
    with _connect(db_path) as conn:
        if not lista:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISOS_SEMAFORO,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISOS_SEMAFORO, texto_semaforos(lista)),
        )


def avisos_patron(db_path: str) -> dict[str, date]:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISOS_PATRON,)
        ).fetchone()
    return leer_patrones(fila["valor"]) if fila else {}


def guardar_avisos_patron(db_path: str, miradas: dict[str, date]) -> None:
    with _connect(db_path) as conn:
        if not miradas:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISOS_PATRON,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISOS_PATRON, texto_patrones(miradas)),
        )


def aviso_dominancia(db_path: str) -> AvisoDominancia | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISO_DOMINANCIA,)
        ).fetchone()
    return leer_dominancia(fila["valor"]) if fila else None


def guardar_aviso_dominancia(db_path: str, a: AvisoDominancia | None) -> None:
    with _connect(db_path) as conn:
        if a is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISO_DOMINANCIA,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISO_DOMINANCIA, texto_dominancia(a)),
        )


def aviso_comisionred(db_path: str) -> int | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISO_COMISIONRED,)
        ).fetchone()
    try:
        return int(fila["valor"]) if fila else None
    except ValueError:
        return None


def guardar_aviso_comisionred(db_path: str, limite: int | None) -> None:
    with _connect(db_path) as conn:
        if limite is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISO_COMISIONRED,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISO_COMISIONRED, str(limite)),
        )


def aviso_gwei(db_path: str) -> float | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (AVISO_GWEI,)
        ).fetchone()
    try:
        return float(fila["valor"]) if fila else None
    except ValueError:
        return None


def guardar_aviso_gwei(db_path: str, limite: float | None) -> None:
    with _connect(db_path) as conn:
        if limite is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (AVISO_GWEI,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (AVISO_GWEI, str(limite)),
        )


def encuesta(db_path: str) -> str | None:
    """Lo guardado de /encuesta, tal cual. None si no la tienes puesta."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (ENCUESTA,)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_encuesta(db_path: str, texto: str | None) -> None:
    with _connect(db_path) as conn:
        if texto is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (ENCUESTA,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (ENCUESTA, texto),
        )


def envivo(db_path: str) -> int | None:
    """El id del mensaje de /envivo, o None si no lo tienes puesto."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (ENVIVO,)
        ).fetchone()
    try:
        return int(fila["valor"]) if fila else None
    except ValueError:
        return None


def guardar_envivo(db_path: str, message_id: int | None) -> None:
    with _connect(db_path) as conn:
        if message_id is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (ENVIVO,))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (ENVIVO, str(message_id)),
        )


def direcciones(db_path: str) -> dict[str, str]:
    """Las de /direccion: {dirección: lo guardado}, por orden de alta."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'direccion:%' "
            "ORDER BY rowid"
        ).fetchall()
    return {f["clave"].removeprefix("direccion:"): f["valor"] for f in filas}


def guardar_direccion(db_path: str, direccion: str, valor: str | None) -> None:
    """None la quita."""
    with _connect(db_path) as conn:
        if valor is None:
            conn.execute(
                "DELETE FROM ajustes WHERE clave = ?", (f"direccion:{direccion}",)
            )
            return
        # UPDATE y no REPLACE: REPLACE borra la fila y la pone al final de la lista.
        cursor = conn.execute(
            "UPDATE ajustes SET valor = ? WHERE clave = ?",
            (valor, f"direccion:{direccion}"),
        )
        if cursor.rowcount == 0:
            conn.execute(
                "INSERT INTO ajustes (clave, valor) VALUES (?, ?)",
                (f"direccion:{direccion}", valor),
            )


def lado_cruce(db_path: str, coin_id: str) -> str | None:
    """Dónde estaba la media de 50 la última vez. Sin fila, aún no se ha mirado."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (f"cruce:{coin_id}",)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_lado_cruce(db_path: str, coin_id: str, lado: str) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"cruce:{coin_id}", lado),
        )


def zona_rsi(db_path: str, coin_id: str) -> str | None:
    """La zona de la que ya se avisó. Sin fila, de ninguna."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (f"rsi:{coin_id}",)
        ).fetchone()
    return fila["valor"] if fila else None


def guardar_zona_rsi(db_path: str, coin_id: str, zona: str | None) -> None:
    with _connect(db_path) as conn:
        if zona is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (f"rsi:{coin_id}",))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"rsi:{coin_id}", zona),
        )


def volumen_avisado(db_path: str, coin_id: str) -> bool:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT 1 FROM ajustes WHERE clave = ?", (f"volumen:{coin_id}",)
        ).fetchone()
    return fila is not None


def guardar_volumen_avisado(db_path: str, coin_id: str, avisado: bool) -> None:
    with _connect(db_path) as conn:
        if not avisado:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (f"volumen:{coin_id}",))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, '1')",
            (f"volumen:{coin_id}",),
        )


def calma_avisada(db_path: str, coin_id: str) -> bool:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT 1 FROM ajustes WHERE clave = ?", (f"calma:{coin_id}",)
        ).fetchone()
    return fila is not None


def guardar_calma_avisada(db_path: str, coin_id: str, avisada: bool) -> None:
    with _connect(db_path) as conn:
        if not avisada:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (f"calma:{coin_id}",))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, '1')",
            (f"calma:{coin_id}",),
        )


def guardar_avisos(
    db_path: str, avisos: list[tuple[str, float, bool]], cuando: datetime
) -> None:
    """(coin_id, precio, sube) de cada aviso mandado, para /ultimo."""
    fecha = cuando.isoformat(timespec="seconds")
    with _connect(db_path) as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            [
                (f"aviso:{c}", f"{fecha}|{precio!r}|{'sube' if sube else 'baja'}")
                for c, precio, sube in avisos
            ],
        )


def guardar_voto(db_path: str, v: Voto) -> None:
    """Uno por aviso: pulsar el otro botón cambia el voto, no suma otro."""
    clave = f"voto:{v.coin_id}:{int(v.cuando.timestamp())}"
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (clave, "1" if v.util else "0"),
        )


def get_votos(db_path: str) -> list[Voto]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'voto:%'"
        ).fetchall()
    votos = []
    for f in filas:
        # El id puede llevar guiones pero no dos puntos: la hora es lo último.
        _, coin_id, segundos = f["clave"].rsplit(":", 2)
        try:
            cuando = datetime.fromtimestamp(int(segundos), timezone.utc)
        except (ValueError, OverflowError, OSError):
            continue
        votos.append(Voto(coin_id, cuando, f["valor"] == "1"))
    return sorted(votos, key=lambda v: v.cuando)


def guardar_saltadas(db_path: str, saltadas: list[Saltada], currency: str) -> None:
    with _connect(db_path) as conn:
        conn.executemany(
            "INSERT INTO alertas_saltadas (coin_id, objetivo, sube, precio, currency, "
            "salto_at, created_at, nota) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    s.coin_id,
                    s.objetivo,
                    int(s.sube),
                    s.precio,
                    currency,
                    s.cuando.isoformat(timespec="seconds"),
                    s.creada.isoformat(timespec="seconds") if s.creada else None,
                    s.nota,
                )
                for s in saltadas
            ],
        )
        # Una de "siempre" puede saltar cada poco: que no crezca sin fin.
        conn.execute(
            "DELETE FROM alertas_saltadas WHERE id <= "
            "(SELECT MAX(id) FROM alertas_saltadas) - ?",
            (MAX_SALTADAS,),
        )


def get_saltadas(db_path: str, currency: str) -> list[Saltada]:
    """La que saltó hace menos, primero."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT * FROM alertas_saltadas WHERE currency = ? ORDER BY id DESC",
            (currency,),
        ).fetchall()
    return [
        Saltada(
            f["coin_id"],
            f["objetivo"],
            bool(f["sube"]),
            f["precio"],
            datetime.fromisoformat(f["salto_at"]),
            datetime.fromisoformat(f["created_at"]) if f["created_at"] else None,
            f["nota"],
        )
        for f in filas
    ]


def ultimos_avisos(db_path: str) -> dict[str, Aviso]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'aviso:%'"
        ).fetchall()

    avisos = {}
    for fila in filas:
        try:
            fecha, precio, lado = fila["valor"].split("|")
            aviso = Aviso(datetime.fromisoformat(fecha), float(precio), lado == "sube")
        except ValueError:
            logger.warning("Aviso guardado que no se entiende: %r", fila["valor"])
            continue
        avisos[fila["clave"].removeprefix("aviso:")] = aviso
    return avisos


def guardar_recordatorio(db_path: str, r: Recordatorio) -> None:
    """Uno por cripto: poner otro de la misma cambia el que había."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"recordar:{r.coin_id}", a_texto(r)),
        )


def get_recordatorios(db_path: str) -> list[Recordatorio]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'recordar:%' "
            "ORDER BY clave"
        ).fetchall()

    lista = []
    for fila in filas:
        r = de_texto(fila["clave"].removeprefix("recordar:"), fila["valor"])
        if r is None:
            logger.warning("Recordatorio que no se entiende: %r", fila["valor"])
            continue
        lista.append(r)
    return lista


def quitar_recordatorio(db_path: str, coin_id: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"recordar:{coin_id}",)
        )
    return cursor.rowcount > 0


def guardar_programado(db_path: str, p: Programado) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"cada:{p.numero}", texto_cada(p)),
        )


def get_programados(db_path: str) -> list[Programado]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'cada:%'"
        ).fetchall()

    lista = []
    for fila in filas:
        p = leer_cada(int(fila["clave"].removeprefix("cada:")), fila["valor"])
        if p is None:
            logger.warning("Un /cada que no se entiende: %r", fila["valor"])
            continue
        lista.append(p)
    return sorted(lista, key=lambda p: p.numero)


def quitar_programado(db_path: str, numero: int) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"cada:{numero}",)
        )
    return cursor.rowcount > 0


def guardar_luego(db_path: str, x: Luego) -> None:
    """Uno por cripto: posponerla otra vez cambia la hora, no suma otro."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"luego:{x.coin_id}", texto_luego(x)),
        )


def get_luegos(db_path: str) -> list[Luego]:
    """El que toca antes, primero."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'luego:%'"
        ).fetchall()

    lista = []
    for fila in filas:
        x = leer_luego(fila["clave"].removeprefix("luego:"), fila["valor"])
        if x is None:
            logger.warning("Un /luego que no se entiende: %r", fila["valor"])
            continue
        lista.append(x)
    return sorted(lista, key=lambda x: x.toca)


def quitar_luego(db_path: str, coin_id: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"luego:{coin_id}",)
        )
    return cursor.rowcount > 0


def guardar_rezagada(db_path: str, r: Rezagada) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"rezagada:{r.coin_id}:{r.contra}", f"{r.porcentaje!r}|{int(r.avisada)}"),
        )


def get_rezagadas(db_path: str) -> list[Rezagada]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'rezagada:%' "
            "ORDER BY clave"
        ).fetchall()
    lista = []
    for f in filas:
        try:
            _, coin_id, contra = f["clave"].split(":")
            pct, avisada = f["valor"].split("|")
            lista.append(Rezagada(coin_id, contra, float(pct), avisada == "1"))
        except ValueError:
            logger.warning("Una /rezagada que no se entiende: %r", f["valor"])
    return lista


def quitar_rezagada(db_path: str, coin_id: str, contra: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"rezagada:{coin_id}:{contra}",)
        )
    return cursor.rowcount > 0


def guardar_funding(db_path: str, v: Vigilado) -> None:
    mirado = v.mirado.isoformat(timespec="seconds") if v.mirado else ""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"funding:{v.par}", f"{v.coin_id}|{v.extremo}|{mirado}"),
        )


def get_funding(db_path: str) -> list[Vigilado]:
    """Los de /funding btc avisa."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'funding:%' "
            "ORDER BY clave"
        ).fetchall()
    lista = []
    for f in filas:
        try:
            coin_id, donde, mirado = f["valor"].split("|")
            cuando = datetime.fromisoformat(mirado) if mirado else None
        except ValueError:
            logger.warning("Un aviso de funding que no se entiende: %r", f["valor"])
            continue
        lista.append(Vigilado(f["clave"].split(":", 1)[1], coin_id, donde, cuando))
    return lista


def quitar_funding(db_path: str, par: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"funding:{par}",)
        )
    return cursor.rowcount > 0


def guardar_longshort(db_path: str, v: VigiladoLongShort) -> None:
    mirado = v.mirado.isoformat(timespec="seconds") if v.mirado else ""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"longshort:{v.par}", f"{v.coin_id}|{v.extremo}|{mirado}"),
        )


def get_longshort(db_path: str) -> list[VigiladoLongShort]:
    """Los de /longshort btc avisa."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'longshort:%' "
            "ORDER BY clave"
        ).fetchall()
    lista = []
    for f in filas:
        try:
            coin_id, donde, mirado = f["valor"].split("|")
            cuando = datetime.fromisoformat(mirado) if mirado else None
        except ValueError:
            logger.warning("Un aviso de largos y cortos raro: %r", f["valor"])
            continue
        par = f["clave"].split(":", 1)[1]
        lista.append(VigiladoLongShort(par, coin_id, donde, cuando))
    return lista


def quitar_longshort(db_path: str, par: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"longshort:{par}",)
        )
    return cursor.rowcount > 0


def guardar_juntas(db_path: str, p: Pareja) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"juntas:{p.una}:{p.otra}", str(int(p.avisada))),
        )


def get_juntas(db_path: str) -> list[Pareja]:
    """Las de /juntas."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'juntas:%' "
            "ORDER BY clave"
        ).fetchall()
    lista = []
    for f in filas:
        try:
            _, una, otra = f["clave"].split(":")
        except ValueError:
            logger.warning("Una /juntas que no se entiende: %r", f["clave"])
            continue
        lista.append(Pareja(una, otra, f["valor"] == "1"))
    return lista


def quitar_juntas(db_path: str, una: str, otra: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"juntas:{una}:{otra}",)
        )
    return cursor.rowcount > 0


def guardar_alerta_ratio(db_path: str, a: AlertaRatio) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"ratio:{a.coin_id}:{a.contra}", f"{a.objetivo!r}|{int(a.sube)}"),
        )


def get_alertas_ratio(db_path: str) -> list[AlertaRatio]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'ratio:%' ORDER BY clave"
        ).fetchall()
    lista = []
    for f in filas:
        try:
            _, coin_id, contra = f["clave"].split(":")
            objetivo, sube = f["valor"].split("|")
            lista.append(AlertaRatio(coin_id, contra, float(objetivo), sube == "1"))
        except ValueError:
            logger.warning("Una alerta de ratio que no se entiende: %r", f["valor"])
    return lista


def quitar_alerta_ratio(db_path: str, coin_id: str, contra: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"ratio:{coin_id}:{contra}",)
        )
    return cursor.rowcount > 0


def guardar_herencia(db_path: str, clave: str, texto: str | None) -> None:
    """clave es la cripto, o NOTA_HERENCIA para la nota general. None la borra."""
    with _connect(db_path) as conn:
        if texto is None:
            conn.execute("DELETE FROM ajustes WHERE clave = ?", (f"herencia:{clave}",))
            return
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"herencia:{clave}", texto),
        )


def get_herencia(db_path: str) -> tuple[dict[str, str], str | None]:
    """(dónde está cada cripto, la nota general)."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'herencia:%'"
        ).fetchall()
    donde = {f["clave"].removeprefix("herencia:"): f["valor"] for f in filas}
    return donde, donde.pop(NOTA_HERENCIA, None)


def get_fantasma(db_path: str) -> Fantasma | None:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (FANTASMA,)
        ).fetchone()
    if fila is None:
        return None
    f = leer_fantasma(fila["valor"])
    if f is None:
        logger.warning("La cartera fantasma no se entiende: %r", fila["valor"])
    return f


def guardar_fantasma(db_path: str, f: Fantasma) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (FANTASMA, texto_fantasma(f)),
        )


def guardar_pienso(db_path: str, p: Pienso) -> None:
    """Uno por cripto: pensarte otra vez la misma cambia la de antes."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"pienso:{p.coin_id}", texto_pienso(p)),
        )


def get_piensos(db_path: str) -> list[Pienso]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'pienso:%' "
            "ORDER BY clave"
        ).fetchall()

    lista = []
    for fila in filas:
        p = leer_pienso(fila["clave"].removeprefix("pienso:"), fila["valor"])
        if p is None:
            logger.warning("Un /pienso que no se entiende: %r", fila["valor"])
            continue
        lista.append(p)
    return lista


def guardar_tesis(db_path: str, t: Tesis) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"tesis:{t.numero}", texto_tesis(t)),
        )


def get_tesis(db_path: str) -> list[Tesis]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE 'tesis:%'"
        ).fetchall()

    lista = []
    for fila in filas:
        numero = fila["clave"].removeprefix("tesis:")
        t = leer_tesis(int(numero), fila["valor"]) if numero.isdigit() else None
        if t is None:
            logger.warning("Una /tesis que no se entiende: %r", fila["valor"])
            continue
        lista.append(t)
    # Por número y no por clave: como texto, la 10 iría antes que la 2.
    return sorted(lista, key=lambda t: t.numero)


def quitar_tesis(db_path: str, numero: int) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"tesis:{numero}",)
        )
    return cursor.rowcount > 0


def quitar_pienso(db_path: str, coin_id: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM ajustes WHERE clave = ?", (f"pienso:{coin_id}",)
        )
    return cursor.rowcount > 0


def guardar_prediccion(db_path: str, p: Prediccion, currency: str) -> Prediccion:
    """Una pendiente por cripto: cambiarla quita la de antes."""
    with _connect(db_path) as conn:
        conn.execute(
            "DELETE FROM predicciones WHERE coin_id = ? AND currency = ? "
            "AND real IS NULL",
            (p.coin_id, currency),
        )
        cursor = conn.execute(
            "INSERT INTO predicciones "
            "(coin_id, currency, hecha_at, cierre_at, entonces, predicho) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                p.coin_id,
                currency,
                p.hecha.isoformat(timespec="seconds"),
                p.cierre.isoformat(timespec="seconds"),
                p.entonces,
                p.predicho,
            ),
        )
    return replace(p, id=cursor.lastrowid)


def get_predicciones(db_path: str, currency: str) -> list[Prediccion]:
    """Todas, de la más vieja a la más nueva. Las de otra moneda no cuentan."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT * FROM predicciones WHERE currency = ? ORDER BY cierre_at, id",
            (currency,),
        ).fetchall()
    return [
        Prediccion(
            f["id"],
            f["coin_id"],
            datetime.fromisoformat(f["hecha_at"]),
            datetime.fromisoformat(f["cierre_at"]),
            f["entonces"],
            f["predicho"],
            f["real"],
        )
        for f in filas
    ]


def quitar_prediccion(db_path: str, coin_id: str, currency: str) -> bool:
    """Solo la pendiente: las de domingos pasados son tu marcador."""
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM predicciones WHERE coin_id = ? AND currency = ? "
            "AND real IS NULL",
            (coin_id, currency),
        )
    return cursor.rowcount > 0


def cerrar_prediccion(db_path: str, prediccion_id: int, real: float) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE predicciones SET real = ? WHERE id = ?", (real, prediccion_id)
        )


def crear_puntual(
    db_path: str,
    coin_id: str,
    objetivo: float,
    sube: bool,
    currency: str,
    caduca: datetime | None = None,
    nota: str | None = None,
    condicion: Condicion | None = None,
    repite: bool = False,
) -> Puntual:
    ahora = datetime.now(timezone.utc).replace(microsecond=0)
    created_at = ahora.isoformat()
    caduca_at = caduca.isoformat(timespec="seconds") if caduca else None
    guardada = condicion.guardar() if condicion else None
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO alertas_puntuales "
            "(coin_id, objetivo, sube, currency, created_at, caduca_at, nota, "
            "condicion, repite) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                coin_id,
                objetivo,
                int(sube),
                currency,
                created_at,
                caduca_at,
                nota,
                guardada,
                int(repite) if repite else None,
            ),
        )
    return Puntual(
        cursor.lastrowid,
        coin_id,
        objetivo,
        sube,
        caduca,
        nota,
        ahora,
        condicion,
        repite,
    )


def get_puntuales(db_path: str, currency: str) -> list[Puntual]:
    """Las alertas pendientes. Las de otra moneda no cuentan, saltarian mal."""
    ahora = datetime.now(timezone.utc)
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT id, coin_id, objetivo, sube, caduca_at, nota, created_at, "
            "condicion, repite, dormida, pausada, pausada_hasta FROM alertas_puntuales "
            "WHERE currency = ? ORDER BY id",
            (currency,),
        ).fetchall()

    def pausa(f: sqlite3.Row) -> tuple[bool, datetime | None]:
        """Las de /pausar 3 2d vuelven solas: pasada la hora, ya no está en pausa."""
        if not f["pausada"] or not f["pausada_hasta"]:
            return bool(f["pausada"]), None
        hasta = datetime.fromisoformat(f["pausada_hasta"])
        return (True, hasta) if hasta > ahora else (False, None)

    return [
        Puntual(
            f["id"],
            f["coin_id"],
            f["objetivo"],
            bool(f["sube"]),
            datetime.fromisoformat(f["caduca_at"]) if f["caduca_at"] else None,
            f["nota"],
            datetime.fromisoformat(f["created_at"]),
            leer_condicion(f["condicion"]),
            bool(f["repite"]),
            bool(f["dormida"]),
            *pausa(f),
        )
        for f in filas
    ]


def guardar_movil(db_path: str, alerta_id: int, porcentaje: float) -> None:
    """Un /stop movil es una /alerta más; aquí va el % con el que sube."""
    _guardar_pct(db_path, "movil", alerta_id, porcentaje)


def moviles(db_path: str) -> dict[int, float]:
    """{número de la alerta: %}. De paso quita los de alertas que ya no están."""
    return _leer_pct(db_path, "movil")


def guardar_stop(db_path: str, alerta_id: int, porcentaje: float) -> None:
    """El % de un /stop, para moverlo cuando cambie tu precio medio."""
    _guardar_pct(db_path, "stop", alerta_id, porcentaje)


def stops(db_path: str) -> dict[int, float]:
    """{número de la alerta: %}. Los /stop de antes de esto no salen y no se mueven."""
    return _leer_pct(db_path, "stop")


def guardar_pareja(db_path: str, una: int, otra: int) -> None:
    """Las dos de /alerta bitcoin 60000 o 80000: cuando salta una, se quita la otra."""
    _guardar_pct(db_path, "pareja", una, otra)
    _guardar_pct(db_path, "pareja", otra, una)


def parejas(db_path: str) -> dict[int, int]:
    """{número de la alerta: el de su pareja}, en los dos sentidos."""
    return {i: int(otra) for i, otra in _leer_pct(db_path, "pareja").items()}


def guardar_por_caducar(db_path: str, alertas: list[Puntual]) -> None:
    """Las que ya te he dicho que caducan, con la fecha que tenían."""
    for a in alertas:
        _guardar_pct(db_path, "porcaducar", a.id, a.caduca.timestamp())


def avisadas_por_caducar(db_path: str) -> dict[int, float]:
    return _leer_pct(db_path, "porcaducar")


def _guardar_pct(db_path: str, tipo: str, alerta_id: int, porcentaje: float) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (f"{tipo}:{alerta_id}", repr(porcentaje)),
        )


def _leer_pct(db_path: str, tipo: str) -> dict[int, float]:
    prefijo = f"{tipo}:"
    with _connect(db_path) as conn:
        # Al saltar o con /quitar se borra la alerta, y esto se quedaría huérfano.
        conn.execute(
            "DELETE FROM ajustes WHERE clave LIKE ? AND "
            "CAST(substr(clave, ?) AS INTEGER) NOT IN "
            "(SELECT id FROM alertas_puntuales)",
            (prefijo + "%", len(prefijo) + 1),
        )
        filas = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave LIKE ?", (prefijo + "%",)
        ).fetchall()

    salen = {}
    for f in filas:
        try:
            salen[int(f["clave"].removeprefix(prefijo))] = float(f["valor"])
        except ValueError:
            continue
    return salen


def subir_puntual(db_path: str, alerta_id: int, objetivo: float) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE alertas_puntuales SET objetivo = ? WHERE id = ?",
            (objetivo, alerta_id),
        )


def mover_puntual(db_path: str, alerta: Puntual) -> None:
    """Guarda lo que cambia /mover: el precio, el lado, la nota y la caducidad."""
    caduca_at = alerta.caduca.isoformat(timespec="seconds") if alerta.caduca else None
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE alertas_puntuales SET objetivo = ?, sube = ?, nota = ?, "
            "caduca_at = ?, dormida = ? WHERE id = ?",
            (
                alerta.objetivo,
                int(alerta.sube),
                alerta.nota,
                caduca_at,
                int(alerta.dormida),
                alerta.id,
            ),
        )


def dormir_puntual(db_path: str, alerta_id: int, dormida: bool) -> None:
    """Una de "siempre" que ha saltado, o que vuelve a vigilar."""
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE alertas_puntuales SET dormida = ? WHERE id = ?",
            (int(dormida), alerta_id),
        )


def pausar_puntual(
    db_path: str, alerta_id: int, pausada: bool, hasta: datetime | None = None
) -> None:
    """Sin hasta, en pausa hasta que la reanudes."""
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE alertas_puntuales SET pausada = ?, pausada_hasta = ? WHERE id = ?",
            (int(pausada), hasta.isoformat() if hasta else None, alerta_id),
        )


def borrar_puntual(db_path: str, alerta_id: int) -> bool:
    """Quita una alerta. False si no existia."""
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM alertas_puntuales WHERE id = ?", (alerta_id,)
        )
        return cursor.rowcount > 0


def quitar_puntuales(db_path: str, alertas: list[int]) -> list[int]:
    """Las de /quitar. Devuelve las que había, y las guarda por si te arrepientes."""
    huecos = ",".join("?" * len(alertas))
    with _connect(db_path) as conn:
        filas = conn.execute(
            f"SELECT * FROM alertas_puntuales WHERE id IN ({huecos}) ORDER BY id",
            alertas,
        ).fetchall()
        numeros = [f["id"] for f in filas]
        if not numeros:
            return []
        # Con lo suyo: sin el %, un /stop recuperado ya no se movería.
        claves = [f"{tipo}:{n}" for tipo in EXTRAS_ALERTA for n in numeros]
        extras = conn.execute(
            "SELECT clave, valor FROM ajustes WHERE clave IN "
            f"({','.join('?' * len(claves))})",
            claves,
        ).fetchall()
        guardado = {
            "alertas": [dict(f) for f in filas],
            "extras": {e["clave"]: e["valor"] for e in extras},
        }
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (QUITADAS, json.dumps(guardado)),
        )
        conn.execute(f"DELETE FROM alertas_puntuales WHERE id IN ({huecos})", alertas)
    return numeros


def recuperar_puntuales(db_path: str, primera: int) -> list[int]:
    """Vuelve a poner las del último /quitar, con su número. primera es la menor de
    ellas: así el botón de un /quitar viejo no recupera las de otro."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (QUITADAS,)
        ).fetchone()
        guardado = json.loads(fila["valor"]) if fila else {"alertas": []}
        alertas = guardado["alertas"]
        if not alertas or alertas[0]["id"] != primera:
            return []
        for a in alertas:
            conn.execute(
                f"INSERT INTO alertas_puntuales ({', '.join(a)}) "
                f"VALUES ({', '.join('?' * len(a))})",
                list(a.values()),
            )
        conn.executemany(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            list(guardado["extras"].items()),
        )
        conn.execute("DELETE FROM ajustes WHERE clave = ?", (QUITADAS,))
    return [a["id"] for a in alertas]


def guardar_cambio(db_path: str, coin_id: str, regla: str | None) -> None:
    """Apunta un /vigilar o un /dejar. None es que la dejas."""
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO watchlist_cambios "
            "(coin_id, regla, de_cero, updated_at) VALUES (?, ?, 1, ?)",
            (coin_id, regla, ahora),
        )


def get_cambios(db_path: str) -> dict[str, str | None]:
    """Los cambios de Telegram, en el orden en que los hiciste."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT coin_id, regla FROM watchlist_cambios ORDER BY rowid"
        ).fetchall()

    return {f["coin_id"]: f["regla"] for f in filas}


def tomar_de_cero(db_path: str) -> set[str]:
    """Las que acaban de cambiar de regla. Las devuelve una sola vez."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT coin_id FROM watchlist_cambios WHERE de_cero = 1"
        ).fetchall()
        conn.execute("UPDATE watchlist_cambios SET de_cero = 0 WHERE de_cero = 1")

    return {f["coin_id"] for f in filas}


def guardar_posicion(db_path: str, coin_id: str, posicion: Posicion | None) -> None:
    """Apunta como queda una cripto tras un /compra o /venta. None, vendida."""
    with _connect(db_path) as conn:
        _escribir_posicion(conn, coin_id, posicion)


def _escribir_posicion(
    conn: sqlite3.Connection, coin_id: str, posicion: Posicion | None
) -> None:
    cantidad = invertido = None
    if posicion is not None:
        cantidad, invertido = posicion.cantidad, posicion.invertido

    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.execute(
        "INSERT OR REPLACE INTO cartera_cambios "
        "(coin_id, cantidad, invertido, updated_at) VALUES (?, ?, ?, ?)",
        (coin_id, cantidad, invertido, ahora),
    )


def apuntar_movimiento(
    db_path: str,
    coin_id: str,
    tipo: str,
    cantidad: float,
    coste: float | None,
    antes: Posicion | None,
    ahora: Posicion | None,
    nota: str | None = None,
    comision: float | None = None,
    cuando: datetime | None = None,
    detras: Sequence[Movimiento] = (),
) -> int:
    """Guarda como queda la cripto y el movimiento. Devuelve su numero.

    detras son los que ya estaban y van después por fecha, ya rehechos."""
    # cuando lo pasan /importar y las que apuntas con fecha
    cuando = (cuando or datetime.now(timezone.utc)).isoformat(timespec="seconds")
    # En la misma transaccion: si uno se guardara sin el otro, deshacer
    # pondria la cripto como estaba antes de algo que no llego a pasar.
    with _connect(db_path) as conn:
        _escribir_posicion(conn, coin_id, ahora)
        cursor = conn.execute(
            "INSERT INTO movimientos (coin_id, tipo, cantidad, coste, "
            "antes_cantidad, antes_invertido, created_at, nota, comision) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                coin_id,
                tipo,
                cantidad,
                coste,
                antes.cantidad if antes else None,
                antes.invertido if antes else None,
                cuando,
                nota,
                comision,
            ),
        )
        _reescribir(conn, detras)
    return cursor.lastrowid


def ultimo_movimiento(db_path: str) -> datetime | None:
    """La fecha más nueva de las apuntadas, o None si no hay ninguna."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT created_at FROM movimientos ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
    return datetime.fromisoformat(fila["created_at"]) if fila else None


def ya_apuntado(
    db_path: str, coin_id: str, tipo: str, cantidad: float, cuando: datetime
) -> bool:
    """Si ya está, para no meter dos veces el mismo CSV."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT 1 FROM movimientos WHERE coin_id = ? AND tipo = ? "
            "AND created_at = ? AND abs(cantidad - ?) < 1e-12",
            (coin_id, tipo, cuando.isoformat(timespec="seconds"), cantidad),
        ).fetchone()
    return fila is not None


def get_movimientos(
    db_path: str, limite: int | None = 10, coin_id: str | None = None
) -> list[Movimiento]:
    """Los ultimos, el mas reciente primero. Con coin_id, solo los de esa."""
    # En SQLite un LIMIT -1 es sin limite.
    limite = -1 if limite is None else limite
    with _connect(db_path) as conn:
        if coin_id is None:
            filas = conn.execute(
                "SELECT * FROM movimientos ORDER BY id DESC LIMIT ?", (limite,)
            ).fetchall()
        else:
            filas = conn.execute(
                "SELECT * FROM movimientos WHERE coin_id = ? ORDER BY id DESC LIMIT ?",
                (coin_id, limite),
            ).fetchall()
    return [_movimiento(f) for f in filas]


def apuntar_emocion(db_path: str, movimiento_id: int, emocion: str) -> bool:
    """False si no hay ningún movimiento con ese número."""
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "UPDATE movimientos SET emocion = ? WHERE id = ?", (emocion, movimiento_id)
        )
    return cursor.rowcount > 0


def get_ventas(db_path: str) -> list[Movimiento]:
    """Todas, sin limite: lo ganado sale de sumarlas."""
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT * FROM movimientos WHERE tipo = 'venta' ORDER BY id"
        ).fetchall()
    return [_movimiento(f) for f in filas]


def deshacer_ultimo(
    db_path: str,
    rehecho: tuple[list[Movimiento], Posicion | None] | None = None,
) -> Movimiento | None:
    """Deja la cripto como estaba antes del ultimo y lo borra. None si no hay.

    Si lo apuntaste con fecha y hay otros detrás, rehecho es como quedan sin él."""
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT * FROM movimientos ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if fila is None:
            return None
        movimiento = _movimiento(fila)
        detras, queda = rehecho or ([], movimiento.antes)
        _reescribir(conn, detras)
        _escribir_posicion(conn, movimiento.coin_id, queda)
        conn.execute("DELETE FROM movimientos WHERE id = ?", (movimiento.id,))
    return movimiento


def borrar_movimiento(
    db_path: str, m: Movimiento, detras: list[Movimiento], final: Posicion | None
) -> None:
    """Uno cualquiera. detras y final son como queda todo sin él."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM movimientos WHERE id = ?", (m.id,))
        _reescribir(conn, detras)
        _escribir_posicion(conn, m.coin_id, final)


def reescribir_movimientos(
    db_path: str, coin_id: str, historia: list[Movimiento], final: Posicion | None
) -> None:
    """Todo o nada: a medias, deshacer dejaría la cripto como no estuvo nunca."""
    with _connect(db_path) as conn:
        _reescribir(conn, historia)
        _escribir_posicion(conn, coin_id, final)


def cambiar_nota(db_path: str, numero: int, nota: str | None) -> None:
    with _connect(db_path) as conn:
        conn.execute("UPDATE movimientos SET nota = ? WHERE id = ?", (nota, numero))


def _reescribir(conn: sqlite3.Connection, historia: Sequence[Movimiento]) -> None:
    conn.executemany(
        "UPDATE movimientos SET cantidad = ?, coste = ?, antes_cantidad = ?, "
        "antes_invertido = ?, created_at = ? WHERE id = ?",
        [
            (
                m.cantidad,
                m.coste,
                m.antes.cantidad if m.antes else None,
                m.antes.invertido if m.antes else None,
                m.cuando.isoformat(timespec="seconds"),
                m.id,
            )
            for m in historia
        ],
    )


def _movimiento(f: sqlite3.Row) -> Movimiento:
    antes = None
    if f["antes_cantidad"] is not None:
        antes = Posicion(f["coin_id"], f["antes_cantidad"], f["antes_invertido"])
    return Movimiento(
        f["id"],
        f["coin_id"],
        f["tipo"],
        f["cantidad"],
        f["coste"],
        antes,
        datetime.fromisoformat(f["created_at"]),
        f["nota"],
        f["comision"],
        f["emocion"],
    )


def get_cambios_cartera(db_path: str) -> dict[str, Posicion | None]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT coin_id, cantidad, invertido FROM cartera_cambios ORDER BY rowid"
        ).fetchall()

    return {
        f["coin_id"]: None
        if f["cantidad"] is None
        else Posicion(f["coin_id"], f["cantidad"], f["invertido"])
        for f in filas
    }


def sumar_consultas(db_path: str, mes: str, cuantas: int) -> int:
    """Suma consultas a las del mes y devuelve el total."""
    clave = f"consultas:{mes}"
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (clave,)
        ).fetchone()
        total = _entero(fila["valor"] if fila else None) + cuantas
        conn.execute(
            "INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)",
            (clave, str(total)),
        )
    return total


def get_consultas(db_path: str, mes: str) -> int:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT valor FROM ajustes WHERE clave = ?", (f"consultas:{mes}",)
        ).fetchone()
    return _entero(fila["valor"] if fila else None)


def _entero(valor: str | None) -> int:
    try:
        return int(valor) if valor else 0
    except ValueError:
        return 0


def get_history(db_path: str, coin_id: str, limit: int = 50) -> list[sqlite3.Row]:
    """Historico de una cripto, del mas reciente al mas antiguo."""
    with _connect(db_path) as conn:
        return conn.execute(
            "SELECT coin_id, price, currency, created_at FROM prices "
            "WHERE coin_id = ? ORDER BY created_at DESC, id DESC LIMIT ?",
            (coin_id, limit),
        ).fetchall()


def guardar_invitacion(db_path: str, codigo: str, caduca: datetime) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO invitaciones (codigo, caduca_at) VALUES (?, ?)",
            (codigo, caduca.isoformat(timespec="seconds")),
        )


def canjear_invitacion(db_path: str, codigo: str, ahora: datetime) -> bool:
    """True si el código valía. Se gasta al usarlo, y de paso tiro los caducados."""
    momento = ahora.isoformat(timespec="seconds")
    with _connect(db_path) as conn:
        borrado = conn.execute(
            "DELETE FROM invitaciones WHERE codigo = ? AND caduca_at > ?",
            (codigo, momento),
        ).rowcount
        conn.execute("DELETE FROM invitaciones WHERE caduca_at <= ?", (momento,))
    return borrado > 0


def guardar_invitado(db_path: str, invitado: Invitado) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO invitados (chat_id, nombre, alta_at) "
            "VALUES (?, ?, ?)",
            (
                invitado.chat_id,
                invitado.nombre,
                invitado.alta.isoformat(timespec="seconds"),
            ),
        )


def get_invitados(db_path: str) -> list[Invitado]:
    with _connect(db_path) as conn:
        filas = conn.execute(
            "SELECT chat_id, nombre, alta_at FROM invitados ORDER BY alta_at"
        ).fetchall()
    return [
        Invitado(f["chat_id"], f["nombre"], datetime.fromisoformat(f["alta_at"]))
        for f in filas
    ]


def es_invitado(db_path: str, chat_id: str) -> bool:
    with _connect(db_path) as conn:
        fila = conn.execute(
            "SELECT 1 FROM invitados WHERE chat_id = ?", (chat_id,)
        ).fetchone()
    return fila is not None


def quitar_invitado(db_path: str, chat_id: str) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM invitados WHERE chat_id = ?", (chat_id,))
    return cursor.rowcount > 0
