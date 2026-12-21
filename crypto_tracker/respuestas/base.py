"""Lo que comparten las respuestas a los comandos y el bucle."""

import logging
from dataclasses import replace
from datetime import datetime, time

from ..avisos import (
    alertaratio,
    alerts,
    diario,
    direccion,
    interruptores,
    juntas,
    puntuales,
)
from ..indicadores import estocastico, miedo, rsi, supertrend, volatilidad
from ..indicadores.miedo import Indice
from ..informes import grafica, panel
from ..inversion import cartera, movimientos
from ..nucleo import coingecko, comandos, database, telegram, vigiladas
from ..nucleo.config import Config, Posicion

logger = logging.getLogger("crypto_tracker")


# Con cuanto tiempo atras se compara el precio en el resumen.
HORAS_RESUMEN = 24


def _con_cambios(config: Config) -> Config:
    """La config de verdad: el .env mas lo que cambias por Telegram."""
    try:
        cambios = database.get_cambios(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer los cambios de /vigilar: %s", e)
        cambios = {}
    if cambios:
        config = replace(
            config, watchlist=vigiladas.combinar(config.watchlist, cambios)
        )

    try:
        de_cartera = database.get_cambios_cartera(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer las compras y ventas: %s", e)
        de_cartera = {}
    if de_cartera:
        config = replace(
            config, cartera=movimientos.combinar(config.cartera, de_cartera)
        )

    try:
        cambiada, hora = database.hora_resumen(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudo leer la hora del resumen: %s", e)
        cambiada = False
    if cambiada:
        config = replace(config, resumen_diario=hora)

    try:
        texto = database.avisos_cambiados(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudo leer lo de /avisos: %s", e)
        texto = ""
    config = interruptores.aplicar(config, interruptores.de_texto(texto))
    return _con_horas(config)


def _con_horas(config: Config) -> Config:
    """Con lo de /dormir puesto: las de siempre y, si van aparte, las del finde."""
    config = replace(config, horas_tranquilas=_horas_tranquilas(config))
    try:
        aparte, finde = database.horas_dormir(
            config.database_path, database.HORAS_FINDE
        )
    except database.DatabaseError as e:
        logger.error("No se pudieron leer las horas de los findes: %s", e)
        return config
    return replace(config, finde_aparte=aparte, horas_finde=finde)


def _horas_tranquilas(config: Config) -> tuple[time, time] | None:
    """Las de /dormir si las cambiaste por Telegram; si no, las del .env."""
    try:
        cambiada, tramo = database.horas_dormir(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer las horas de /dormir: %s", e)
        cambiada = False
    return tramo if cambiada else config.horas_tranquilas


Respuesta = str | comandos.Foto | comandos.Archivo | comandos.ConBotones


SIN_CARTERA = (
    "No tienes cartera puesta. Apunta lo que tienes con "
    "/compra bitcoin 0.016 1000, o añade al .env algo como:\n"
    "<code>PORTFOLIO=bitcoin:0.016:1000</code>"
)


def _precio_o_pedirlo(config: Config, coin_id: str) -> float | str:
    """El último guardado y, si no hay, una consulta. Un str es el error."""
    precio = database.get_last_price(config.database_path, coin_id)
    if precio:
        return precio
    # Si no la vigilas no la tengo guardada: una consulta y listo.
    try:
        precio = coingecko.get_prices([coin_id], config.vs_currency).get(coin_id)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirar el precio ahora mismo: {telegram.escape(str(e))}"
    if not precio:
        return alerts.formatear_no_encuentro([coin_id])
    return precio


def _valor_guardado(config: Config) -> float | str:
    """Lo que vale la cartera, con lo guardado si lo hay. Si no se puede, el porqué."""
    posiciones = list(_con_cambios(config).cartera)
    if not posiciones:
        return SIN_CARTERA
    precios = _precios_guardados(config, posiciones)
    valor = cartera.valor_total(posiciones, precios)
    if valor is None:
        return "No he podido consultar los precios. Prueba en un rato."
    return valor


def _precios_guardados(config: Config, posiciones: list[Posicion]) -> dict[str, float]:
    """Los últimos guardados y, de lo que falte, una consulta."""
    precios = {}
    for p in posiciones:
        precio = database.get_last_price(config.database_path, p.coin_id)
        if precio:
            precios[p.coin_id] = precio
    faltan = [p.coin_id for p in posiciones if p.coin_id not in precios]
    if faltan:
        precios.update(_consultar(config, faltan) or {})
    return precios


def _consultar(config: Config, coin_ids: list[str]) -> dict[str, float] | None:
    """Pide los precios y los guarda. None si no hay ninguno."""
    try:
        precios = coingecko.get_prices(coin_ids, config.vs_currency)
    except coingecko.CoinGeckoError as e:
        logger.error("No se pudieron consultar los precios: %s", e)
        return None

    if not precios:
        logger.error("La consulta no devolvio ningun precio")
        return None

    # Aprovechamos la consulta para guardarla, asi el resumen tambien
    # alimenta el historico con el que se compara la proxima vez.
    try:
        database.save_prices(config.database_path, precios, config.vs_currency)
    except database.DatabaseError as e:
        logger.error("No se pudo guardar en la base de datos: %s", e)

    return precios


def _variacion(config: Config, coin_id: str, precio: float) -> float | None:
    """Cuanto ha variado en porcentaje desde hace HORAS_RESUMEN horas."""
    # La de CoinGecko vale aunque el bot lleve poco funcionando o haya estado
    # apagado. El historico propio queda de reserva.
    cambio = coingecko.cambio_24h(coin_id)
    if cambio is not None:
        return cambio

    try:
        antes = database.get_price_at(config.database_path, coin_id, HORAS_RESUMEN)
    except database.DatabaseError as e:
        logger.warning("No se pudo leer el historico de %s: %s", coin_id, e)
        return None

    if not antes:
        return None

    return (precio - antes) / antes * 100


def _medir_pareja(config: Config, una: str, otra: str) -> juntas.Medida:
    """Cómo van dos criptos entre ellas, con lo guardado."""
    dias = [
        volatilidad.por_dias(
            database.get_serie(
                config.database_path, c, juntas.HORAS, config.vs_currency
            )
        )
        for c in (una, otra)
    ]
    return juntas.medir(*dias, datetime.now().astimezone().date())


def _luces_cerradas(
    config: Config, coin_ids: list[str], indice: Indice
) -> dict[str, panel.Semaforo]:
    """La luz de cada una sin contar el día de hoy, que a medias cambia de idea."""
    cierres = database.cierres_diarios(
        config.database_path, coin_ids, rsi.HORAS // 24, config.vs_currency
    )
    hoy = datetime.now().astimezone().date()
    return panel.semaforos([c for c in cierres if c[0] < hoy], indice)


def _supertrend_cerrado(config: Config, coin_id: str) -> supertrend.Supertrend | None:
    """El Supertrend sin el día de hoy, que a medias puede darse la vuelta y volver."""
    serie = database.get_serie(
        config.database_path, coin_id, supertrend.HORAS, config.vs_currency
    )
    hoy = datetime.now().astimezone().date()
    return supertrend.calcular([v for v in estocastico.velas(serie) if v.dia < hoy])


def _silenciado(config: Config) -> datetime | None:
    """Hasta cuando estan callados los avisos, si es que lo estan."""
    try:
        return database.silenciado_hasta(config.database_path)
    except database.DatabaseError as e:
        # Si no podemos leerlo, mejor avisar de mas que quedarnos mudos.
        logger.warning("No se pudo leer el silencio: %s", e)
        return None


def _sin_sonido(config: Config, ahora: datetime | None = None) -> bool:
    """True si estamos en las horas tranquilas: los avisos llegan, pero sin sonar."""
    config = _con_horas(config)
    normal = config.horas_tranquilas
    finde = config.horas_finde if config.finde_aparte else normal
    return diario.duerme(ahora or datetime.now().astimezone(), normal, finde)


def _alertas_ratio(config: Config) -> list[alertaratio.AlertaRatio]:
    try:
        return database.get_alertas_ratio(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer las alertas de ratio: %s", e)
        return []


def _direcciones_guardadas(config: Config) -> list[direccion.Vigilada]:
    guardadas = database.direcciones(config.database_path)
    lista = [direccion.cargar(d, v) for d, v in guardadas.items()]
    return [v for v in lista if v is not None]


def _puntuales(config: Config) -> list[puntuales.Puntual]:
    try:
        return database.get_puntuales(config.database_path, config.vs_currency)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer las alertas de /alerta: %s", e)
        return []


def _tinta(config: Config) -> grafica.Tinta:
    """Los colores de las imágenes, según lo que pusiste en /imagenes."""
    try:
        oscuras = database.imagenes_oscuras(config.database_path)
    except database.DatabaseError as e:
        logger.warning("Imágenes en claro, no puedo leer lo de /imagenes: %s", e)
        oscuras = False
    return grafica.OSCURA if oscuras else grafica.CLARA


def _indicador(config: Config, indicador: str, coin_id: str) -> float | None:
    """El miedo de hoy o el RSI de esa cripto. None si no se puede saber."""
    if indicador == "miedo":
        try:
            lista = miedo.pedir()
        except miedo.MiedoError as e:
            logger.warning("Alerta con miedo sin comprobar: %s", e)
            return None
        return lista[0].valor if lista else None

    try:
        serie = database.get_serie(
            config.database_path, coin_id, rsi.HORAS, config.vs_currency
        )
    except database.DatabaseError as e:
        logger.warning("Alerta con RSI sin comprobar: %s", e)
        return None
    resultado = rsi.calcular(volatilidad.por_dias(serie))
    return resultado.valor if resultado else None
