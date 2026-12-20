"""Precios y mercado: lo que vale una cripto, el top, el miedo, la dominancia..."""

import logging
from datetime import date, datetime, timezone

from ..avisos import (
    alerts,
    avisados,
    aviso_altseason,
    aviso_dominancia,
    aviso_maximo,
    aviso_miedo,
    aviso_puesto,
    aviso_tendencias,
    direccion,
)
from ..curiosidades import aleatoria
from ..indicadores import (
    comisionred,
    dia,
    dificultad,
    dominancia,
    funding,
    gwei,
    hashribbons,
    hoy,
    kimchi,
    lightning,
    longshort,
    miedo,
    mvrv,
    oi,
    premium,
    profundidad,
    redondo,
    spread,
    top,
)
from ..indicadores.mercado import Mercado
from ..indicadores.precio import en_sats
from ..informes import grafica
from ..inversion import cartera, convertir
from ..nucleo import (
    binance,
    botones,
    coingecko,
    comandos,
    database,
    moneda,
    periodo,
    simbolos,
    telegram,
)
from ..nucleo.config import Config
from .base import (
    Respuesta,
    _con_cambios,
    _consultar,
    _direcciones_guardadas,
    _tinta,
    _variacion,
)

logger = logging.getLogger("crypto_tracker")


def _precio(config: Config, argumento: str) -> str | comandos.ConBotones:
    comando = f"/precio {argumento}".strip()
    argumento, otra = moneda.separar(argumento)
    currency = otra or config.vs_currency
    # Lo guardado y lo que te costó la cartera van en la del .env: no se mezclan.
    otra = currency != config.vs_currency
    coin_ids = simbolos.varias(argumento)
    if not argumento:
        # A secas, las que vigilas. Si son muchas, las primeras, que no caben.
        vigiladas = _con_cambios(config).watchlist
        coin_ids = [w.coin_id for w in vigiladas][: simbolos.MAX_VARIAS]
    if not coin_ids:
        return "¿De cuál? Por ejemplo: /precio solana o /precio btc eth sol"
    if len(coin_ids) > simbolos.MAX_VARIAS:
        return f"Como mucho {simbolos.MAX_VARIAS} a la vez."

    # Con una sola, bitcoin va en la misma consulta para dar lo que vale en sats.
    pedir = coin_ids
    if len(coin_ids) == 1 and coin_ids[0] != "bitcoin":
        pedir = [*coin_ids, "bitcoin"]
    try:
        precios = coingecko.precios_semana(pedir, currency)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirar el precio ahora mismo: {telegram.escape(str(e))}"

    lineas = []
    for c in coin_ids:
        p = precios.get(c)
        if p is None:
            continue
        en_24h = p.en_24h
        if en_24h is None and not otra:
            en_24h = _variacion(config, c, p.precio)
        lineas.append((c, p.precio, en_24h, p.en_7d))
    en_1h = {c: p.en_1h for c, p in precios.items()}
    faltan = [c for c in coin_ids if c not in precios]
    if not lineas:
        return alerts.formatear_no_encuentro(faltan)

    if len(coin_ids) == 1:
        coin_id, precio, en_24h, en_7d = lineas[0]
        # Va en la moneda del .env, pero la forma de la línea es la misma.
        serie = database.get_serie(
            config.database_path, coin_id, 24, config.vs_currency
        )
        dia = [p for _, p in serie]
        bitcoin = precios.get("bitcoin")
        p = precios[coin_id]
        # leer() ya deja los dos o ninguno.
        rango_24h = (p.minimo_24h, p.maximo_24h) if p.maximo_24h else None
        emitido = (p.emitido, p.tope) if p.tope else None
        texto = alerts.con_fuente(
            alerts.formatear_precio(
                coin_id,
                precio,
                en_24h,
                currency,
                en_7d,
                en_1h.get(coin_id),
                None
                if otra
                else cartera.de(list(_con_cambios(config).cartera), coin_id, precio),
                dia,
                precios[coin_id].volumen,
                precios[coin_id].puesto,
                en_sats(coin_id, precio, bitcoin.precio if bitcoin else None),
                rango_24h,
                emitido,
                p.maximo,
                en_30d=p.en_30d,
                capitalizacion=p.capitalizacion,
            )
        )
        teclado = botones.para_precio(coin_id, grafica=len(dia) >= 2)
        return comandos.ConBotones(texto, teclado) if teclado else texto
    texto = alerts.con_fuente(alerts.formatear_precios(lineas, faltan, currency))
    # Con diez ids largos no cabe en el boton, y entonces va sin el.
    if len(comando.encode()) > botones.MAX_DATOS:
        return texto
    return comandos.ConBotones(texto, botones.actualizar(comando))


def _ath_avisa(config: Config, argumento: str) -> str:
    try:
        coin_id, poner = aviso_maximo.interpretar(argumento)
    except aviso_maximo.AvisoMaximoError as e:
        return telegram.escape(str(e))
    lista = database.avisos_maximo(config.database_path)
    if coin_id is None:
        return alerts.formatear_avisos_maximo(lista)
    nombre = f"<b>{telegram.escape(coin_id)}</b>"
    if not poner:
        if not any(a.coin_id == coin_id for a in lista):
            return f"No tenías ningún aviso de máximos de {nombre}."
        database.guardar_avisos_maximo(
            config.database_path, aviso_maximo.sin(lista, coin_id)
        )
        return f"Hecho, ya no te aviso de los máximos de {nombre}."
    # Si no la miro en cada ciclo, no me enteraría de cuándo lo pasa.
    if database.get_last_price(config.database_path, coin_id) is None:
        return (
            f"No tengo precios guardados de {nombre}, así que no me enteraría. "
            "Solo sé de las que vigilo o tienes: ponla con /vigilar"
        )
    try:
        m = coingecko.maximos([coin_id], config.vs_currency).get(coin_id)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if m is None:
        return alerts.formatear_no_encuentro([coin_id])
    nuevo = aviso_maximo.AvisoMaximo(
        coin_id, config.vs_currency, max(m.maximo, m.precio)
    )
    database.guardar_avisos_maximo(
        config.database_path, aviso_maximo.poner(lista, nuevo)
    )
    return alerts.formatear_maximo_puesto(nuevo, m)


def _ath(config: Config, argumento: str) -> str:
    if aviso_maximo.es_aviso(argumento):
        return _ath_avisa(config, argumento)
    coin_ids = simbolos.varias(argumento)
    if not argumento:
        vigiladas = _con_cambios(config).watchlist
        coin_ids = [w.coin_id for w in vigiladas][: simbolos.MAX_VARIAS]
    if not coin_ids:
        return "¿De cuál? Por ejemplo: /ath bitcoin o /ath btc eth sol"
    if len(coin_ids) > simbolos.MAX_VARIAS:
        return f"Como mucho {simbolos.MAX_VARIAS} a la vez."

    try:
        maximos = coingecko.maximos(coin_ids, config.vs_currency)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    encontrados = [maximos[c] for c in coin_ids if c in maximos]
    faltan = [c for c in coin_ids if c not in maximos]
    if not encontrados:
        return alerts.formatear_no_encuentro(faltan)

    ahora = datetime.now(timezone.utc)
    if len(coin_ids) == 1:
        return alerts.con_fuente(
            alerts.formatear_maximo(encontrados[0], config.vs_currency, ahora)
        )
    return alerts.con_fuente(
        alerts.formatear_maximos(encontrados, faltan, config.vs_currency, ahora)
    )


def _tendencias(config: Config, argumento: str = "") -> str | comandos.ConBotones:
    try:
        avisar = aviso_tendencias.interpretar(argumento)
    except aviso_tendencias.AvisoError as e:
        return telegram.escape(str(e))
    if avisar is True:
        if database.aviso_tendencias(config.database_path) is None:
            database.guardar_aviso_tendencias(
                config.database_path, aviso_tendencias.Estado()
            )
        return (
            "🔥 Hecho. Si una de tu cartera o de las que vigilo entra en lo que más "
            "se busca, te aviso (lo miro cada 6 h y de cada una, una vez a la "
            "semana como mucho). Para quitarlo: /tendencias avisa no"
        )
    if avisar is False:
        database.guardar_aviso_tendencias(config.database_path, None)
        return "Hecho, ya no te aviso de las tendencias."

    try:
        lista = coingecko.tendencias_hoy(config.vs_currency)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    avisando = database.aviso_tendencias(config.database_path) is not None
    texto = alerts.formatear_tendencias(lista, avisando)
    if not lista:
        return texto
    return comandos.ConBotones(alerts.con_fuente(texto), botones.para_tendencias(lista))


def _top(config: Config, argumento: str = "") -> str | comandos.ConBotones:
    try:
        tramo = top.interpretar(argumento)
        if tramo == "24h":
            lista = coingecko.top_hoy(config.vs_currency)
        else:
            lista = coingecko.top_hoy(config.vs_currency, tramo)
    except top.TopError as e:
        return str(e)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    suben, bajan = top.separar(lista)
    texto = alerts.formatear_top(suben, bajan, config.vs_currency, tramo)
    if not suben and not bajan:
        return texto
    return comandos.ConBotones(alerts.con_fuente(texto), botones.para_top(tramo))


def _altseason(config: Config, argumento: str = "") -> str:
    try:
        pedido = aviso_altseason.interpretar(argumento)
    except aviso_altseason.AvisoAltseasonError as e:
        return telegram.escape(str(e))
    if pedido is False:
        if database.aviso_altseason(config.database_path) is None:
            return "No tenías puesto el aviso de la altseason."
        database.guardar_aviso_altseason(config.database_path, None)
        return "Hecho, ya no te aviso de la altseason."
    if pedido:
        return _avisar_altseason(config)
    try:
        temporada = coingecko.altseason_hoy()
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if temporada is None:
        return "CoinGecko no me ha dado la lista ahora mismo. Prueba en un rato."
    mias = [w.coin_id for w in _con_cambios(config).watchlist]
    return alerts.con_fuente(alerts.formatear_altseason(temporada, mias))


def _puesto(config: Config, argumento: str = "") -> str:
    try:
        coin_id, pedido = aviso_puesto.interpretar(argumento)
    except aviso_puesto.AvisoPuestoError as e:
        return telegram.escape(str(e))
    lista, mirado = database.avisos_puesto(config.database_path)
    if coin_id is None:
        return alerts.formatear_avisos_puesto(lista)
    nombre = f"<b>{telegram.escape(coin_id)}</b>"
    if pedido is False:
        if not any(a.coin_id == coin_id for a in lista):
            return f"No tenías aviso del puesto de {nombre}."
        database.guardar_avisos_puesto(
            config.database_path, aviso_puesto.sin(lista, coin_id), mirado
        )
        return f"Hecho, ya no te aviso del puesto de {nombre}."
    try:
        p = coingecko.precios_semana([coin_id], config.vs_currency).get(coin_id)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if p is None:
        return alerts.formatear_no_encuentro([coin_id])
    if p.puesto is None:
        return f"{nombre} aún no tiene puesto en CoinGecko: es muy nueva."
    if pedido is None:
        actual = next((a for a in lista if a.coin_id == coin_id), None)
        return alerts.formatear_puesto(coin_id, p.puesto, actual)
    nueva = aviso_puesto.poner(
        lista, coin_id, pedido, p.puesto, datetime.now(timezone.utc)
    )
    database.guardar_avisos_puesto(config.database_path, nueva, mirado)
    return alerts.formatear_puesto_puesto(nueva[-1], p.puesto)


def _avisar_altseason(config: Config) -> str:
    try:
        temporada = coingecko.altseason_hoy()
    except coingecko.CoinGeckoError:
        # Se pone igual: el aviso lo mirará en el siguiente ciclo.
        temporada = None
    e = aviso_altseason.Estado()
    if temporada is not None:
        # Si ya es temporada, no aviso de ella hasta que acabe y vuelva.
        e = aviso_altseason.Estado(
            aviso_altseason.zona(temporada.indice), datetime.now(timezone.utc)
        )
    database.guardar_aviso_altseason(config.database_path, e)
    return alerts.formatear_altseason_puesto(temporada, e.zona is not None)


def _mapa(config: Config) -> str | comandos.Foto:
    try:
        resultado = coingecko.mapa_hoy()
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if resultado is None:
        return "CoinGecko no me ha dado la lista ahora mismo. Prueba en un rato."
    texto = alerts.con_fuente(alerts.formatear_mapa(resultado))
    mias = {w.coin_id for w in _con_cambios(config).watchlist}
    mias |= {p.coin_id for p in _con_cambios(config).cartera}
    try:
        png = grafica.dibujar_mapa(resultado, mias)
    except Exception as e:
        logger.warning("Mando /mapa sin imagen: %s", e)
        return texto
    return comandos.Foto(png, texto, texto)


def _sectores(config: Config) -> str | comandos.ConBotones:
    try:
        lista = coingecko.sectores_hoy()
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if not lista:
        return "CoinGecko no me ha dado los sectores ahora mismo. Prueba en un rato."
    texto = alerts.con_fuente(alerts.formatear_sectores(lista))
    return comandos.ConBotones(texto, botones.actualizar("/sectores"))


def _ultimo(config: Config) -> str:
    vigiladas = [w.coin_id for w in _con_cambios(config).watchlist]
    if not vigiladas:
        return "No vigilas ninguna. Añade una con /vigilar"
    lista = avisados.juntar(
        vigiladas,
        database.ultimos_avisos(config.database_path),
        {c: database.get_last_price(config.database_path, c) for c in vigiladas},
    )
    return alerts.formatear_ultimo(lista, config.vs_currency)


def _aleatoria(config: Config) -> str | comandos.ConBotones:
    try:
        lista = coingecko.top_hoy(config.vs_currency)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    vigiladas = {w.coin_id for w in _con_cambios(config).watchlist}
    elegida = aleatoria.elegir(lista, vigiladas)
    if elegida is None:
        return "CoinGecko no me ha dado la lista ahora mismo. Prueba en un rato."
    puesto, m = elegida
    texto = alerts.formatear_aleatoria(puesto, m, config.vs_currency)
    return comandos.ConBotones(texto, botones.para_aleatoria(m.coin_id))


def _comisionred(config: Config, argumento: str = "") -> str | comandos.ConBotones:
    try:
        orden = comisionred.interpretar(argumento)
    except comisionred.ComisionRedError as e:
        return telegram.escape(str(e))
    if orden == comisionred.QUITAR:
        if database.aviso_comisionred(config.database_path) is None:
            return f"No tenías ningún aviso puesto. Para ponerlo: {comisionred.EJEMPLO}"
        database.guardar_aviso_comisionred(config.database_path, None)
        return "Hecho, ya no te aviso de la comisión de la red."

    try:
        ahora, semana = comisionred.pedir()
    except comisionred.ComisionRedError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    datos = comisionred.leer(ahora, semana)
    if orden is not None:
        return _avisar_comisionred(config, datos, orden)

    precio = database.get_last_price(config.database_path, "bitcoin")
    if precio is None:
        precio = (_consultar(config, ["bitcoin"]) or {}).get("bitcoin")
    aviso = database.aviso_comisionred(config.database_path)
    texto = alerts.formatear_comisionred(datos, precio, config.vs_currency, aviso)
    if datos is None:
        return texto
    return comandos.ConBotones(texto, botones.actualizar("/comisionred"))


def _gwei(config: Config, argumento: str = "") -> str | comandos.ConBotones:
    try:
        orden = gwei.interpretar(argumento)
    except gwei.GweiError as e:
        return telegram.escape(str(e))
    if orden == gwei.QUITAR:
        if database.aviso_gwei(config.database_path) is None:
            return f"No tenías ningún aviso puesto. Para ponerlo: {gwei.EJEMPLO}"
        database.guardar_aviso_gwei(config.database_path, None)
        return "Hecho, ya no te aviso del gas de Ethereum."

    try:
        datos = gwei.leer(gwei.pedir())
    except gwei.GweiError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if datos is None:
        return "El nodo de Ethereum no me ha dado el gas. Prueba en un rato."
    if orden is not None:
        return _avisar_gwei(config, datos, orden)
    precio = database.get_last_price(config.database_path, "ethereum")
    if precio is None:
        precio = (_consultar(config, ["ethereum"]) or {}).get("ethereum")
    aviso = database.aviso_gwei(config.database_path)
    texto = alerts.formatear_gwei(datos, precio, config.vs_currency, aviso)
    return comandos.ConBotones(texto, botones.actualizar("/gwei"))


def _avisar_gwei(config: Config, datos: gwei.Gas, limite: float) -> str:
    ahora = alerts.limite_gwei(round(datos.normal.gwei, 2))
    # Como en /comisionred: si ya está ahí, el aviso saltaría nada más ponerlo.
    if gwei.toca(datos, limite):
        return f"Ya está a <b>{ahora}</b>, no hace falta esperar. Míralo en /gwei"
    database.guardar_aviso_gwei(config.database_path, limite)
    return (
        f"🔔 Hecho. Ahora está a {ahora}: te aviso una vez cuando la normal baje a "
        f"<b>{alerts.limite_gwei(limite)}</b> o menos.\nPara quitarlo: /gwei no"
    )


def _dificultad(config: Config) -> str | comandos.ConBotones:
    try:
        ajuste, potencia = dificultad.pedir()
    except dificultad.DificultadError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    datos = dificultad.leer(ajuste, potencia)
    if datos is None:
        return "mempool.space no me ha dado el ajuste ahora mismo. Prueba en un rato."
    texto = alerts.formatear_dificultad(datos)
    return comandos.ConBotones(texto, botones.actualizar("/dificultad"))


def _mvrv(config: Config) -> str | comandos.ConBotones:
    try:
        datos = mvrv.leer(mvrv.pedir())
    except mvrv.MvrvError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if datos is None:
        return "CoinMetrics no me ha dado el MVRV. Prueba en un rato."
    return comandos.ConBotones(
        alerts.formatear_mvrv(datos), botones.actualizar("/mvrv")
    )


def _hashribbons(config: Config) -> str | comandos.ConBotones:
    try:
        datos = hashribbons.leer(hashribbons.pedir())
    except hashribbons.HashRibbonsError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if datos is None:
        return "mempool.space no me ha dado 60 días de hashrate. Prueba en un rato."
    texto = alerts.formatear_hashribbons(datos)
    return comandos.ConBotones(texto, botones.actualizar("/hashribbons"))


def _lightning(config: Config) -> str | comandos.ConBotones:
    try:
        datos = lightning.leer(lightning.pedir())
    except lightning.LightningError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if datos is None:
        return "1ml.com no me ha dado cómo está la red. Prueba en un rato."
    texto = alerts.formatear_lightning(datos)
    return comandos.ConBotones(texto, botones.actualizar("/lightning"))


def _avisar_comisionred(
    config: Config, datos: comisionred.ComisionRed | None, limite: int
) -> str:
    if datos is None:
        return "mempool.space no me ha dado las comisiones. Prueba en un rato."
    ahora = comisionred.media_hora(datos.tarifas).sats_vb
    # Avisar de algo que ya pasa sería un mensaje nada más ponerlo.
    if comisionred.toca(datos, limite):
        return (
            f"Ya está a <b>{ahora} sat/vB</b>, no hace falta esperar. "
            "Míralo en /comisionred"
        )
    database.guardar_aviso_comisionred(config.database_path, limite)
    return (
        f"🔔 Hecho. Ahora está a {ahora} sat/vB: te aviso una vez cuando la de "
        f"media hora baje a <b>{limite}</b> o menos.\nPara quitarlo: /comisionred no"
    )


def _precios_de(
    config: Config, vigiladas: list[direccion.Vigilada]
) -> dict[str, float]:
    """El precio de cada cripto que sale en la lista: lo guardado y, si no, lo pido."""
    precios, faltan = {}, []
    for c in dict.fromkeys(direccion.coin_id(v.direccion) for v in vigiladas):
        precio = database.get_last_price(config.database_path, c)
        if precio is None:
            faltan.append(c)
        else:
            precios[c] = precio
    if faltan:
        precios.update(_consultar(config, faltan) or {})
    return precios


def _direccion(config: Config, argumento: str) -> str:
    try:
        que, cual, nombre = direccion.interpretar(argumento)
    except direccion.DireccionError as e:
        return telegram.escape(str(e))
    vigiladas = _direcciones_guardadas(config)

    if que == "quitar":
        v = direccion.buscar(vigiladas, cual)
        if v is None:
            return f"No vigilo ninguna que se llame <b>{telegram.escape(cual)}</b>."
        database.guardar_direccion(config.database_path, v.direccion, None)
        return f"Ya no vigilo <b>{telegram.escape(v.nombre)}</b>."

    if que == "ver":
        # Con lo de ahora y no lo guardado, por si el bot no está en --loop. No se
        # guarda: si se ha movido, el aviso del ciclo se perdería.
        al_dia = []
        for v in vigiladas:
            try:
                saldo = direccion.pedir(v.direccion)
                v = direccion.Vigilada(v.direccion, v.nombre, saldo.sats, v.txs)
            except direccion.DireccionError as e:
                logger.warning("No se pudo mirar %s: %s", v.direccion, e)
            al_dia.append(v)
        return alerts.formatear_direcciones(
            al_dia, _precios_de(config, al_dia), config.vs_currency
        )

    ya = direccion.buscar(vigiladas, cual)
    if ya is not None:
        return f"Ya la vigilo como <b>{telegram.escape(ya.nombre)}</b>."
    if direccion.buscar(vigiladas, nombre) is not None:
        return (
            f"Ya tienes una llamada <b>{telegram.escape(nombre)}</b>. "
            "Ponle otro nombre."
        )
    if len(vigiladas) >= direccion.MAXIMO:
        return f"Como mucho vigilo {direccion.MAXIMO}. Quita alguna antes."
    try:
        saldo = direccion.pedir(cual)
    except direccion.DireccionError as e:
        return f"No he podido mirarla: {telegram.escape(str(e))}"

    nueva = direccion.Vigilada(cual, nombre, saldo.sats, saldo.txs)
    database.guardar_direccion(config.database_path, cual, nueva.guardar())
    return alerts.formatear_direccion_nueva(
        nueva, _precios_de(config, [nueva]), config.vs_currency
    )


def _oi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return f"De una en una. Por ejemplo: {oi.EJEMPLO}"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {oi.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    par = funding.par(coin_id, argumento)
    try:
        datos = oi.pedir(par)
    except funding.FundingError as e:
        if str(e) == "sin futuros":
            return (
                f"<b>{telegram.escape(coin_id)}</b> no tiene futuros en Binance. "
                "Prueba con su símbolo, como /oi btc"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = oi.leer(par, datos)
    if resultado is None:
        return "Binance no me ha dado lo apostado. Prueba en un rato."
    return alerts.formatear_oi(resultado, coin_id)


def _kimchi(config: Config, argumento: str) -> str | comandos.ConBotones:
    if len(argumento.split()) > 1:
        return f"De una en una. Por ejemplo: {kimchi.EJEMPLO}"
    coin_id = simbolos.a_id(argumento) if argumento else "bitcoin"
    simbolo = funding.par(coin_id, argumento).removesuffix("USDT")
    try:
        datos = kimchi.pedir(simbolo, date.today())
    except kimchi.KimchiError as e:
        if str(e) == "sin datos":
            return (
                f"<b>{telegram.escape(coin_id)}</b> no está en Upbit y en Binance "
                f"a la vez. Prueba con su símbolo, como {kimchi.EJEMPLO}"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = kimchi.leer(simbolo, *datos)
    if resultado is None:
        return (
            "Upbit, Binance y el cambio no me han dado días que cuadren. Prueba luego."
        )
    return comandos.ConBotones(
        alerts.formatear_kimchi(resultado),
        botones.actualizar(f"/kimchi {argumento}".strip()),
    )


def _premium(config: Config, argumento: str) -> str | comandos.ConBotones:
    if len(argumento.split()) > 1:
        return f"De una en una. Por ejemplo: {premium.EJEMPLO}"
    # Es cosa de bitcoin, que es lo que compran los fondos; a secas va con él.
    coin_id = simbolos.a_id(argumento) if argumento else "bitcoin"
    simbolo = funding.par(coin_id, argumento).removesuffix("USDT")
    try:
        velas = premium.pedir(simbolo)
    except premium.PremiumError as e:
        if str(e) == "sin datos":
            return (
                f"<b>{telegram.escape(coin_id)}</b> no está en Coinbase y en Binance "
                f"a la vez. Prueba con su símbolo, como {premium.EJEMPLO}"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = premium.leer(simbolo, *velas)
    if resultado is None:
        return (
            "Coinbase y Binance no me han dado precios que cuadren. Prueba en un rato."
        )
    return comandos.ConBotones(
        alerts.formatear_premium(resultado),
        botones.actualizar(f"/premium {argumento}".strip()),
    )


def _profundidad(config: Config, argumento: str) -> str | comandos.ConBotones:
    if len(argumento.split()) > 1:
        return f"De una en una. Por ejemplo: {profundidad.EJEMPLO}"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {profundidad.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    par = funding.par(coin_id, argumento)
    try:
        datos = profundidad.pedir(par)
    except profundidad.ProfundidadError as e:
        if str(e) == "sin datos":
            return (
                f"Binance no tiene <b>{telegram.escape(coin_id)}</b> contra el dólar. "
                f"Prueba con su símbolo, como {profundidad.EJEMPLO}"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = profundidad.leer(par, datos)
    if resultado is None:
        return "Binance no me ha dado las órdenes ahora mismo. Prueba en un rato."
    texto = alerts.formatear_profundidad(resultado, coin_id)
    return comandos.ConBotones(
        texto, botones.actualizar(f"/profundidad {argumento}".strip())
    )


def _longshort(config: Config, argumento: str) -> str:
    argumento, orden = funding.separar(argumento)
    if len(argumento.split()) > 1:
        return f"De una en una. Por ejemplo: {longshort.EJEMPLO}"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {longshort.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    par = funding.par(coin_id, argumento)
    if orden == funding.QUITAR:
        if database.quitar_longshort(config.database_path, par):
            return f"Hecho, ya no te aviso de los largos de {telegram.escape(coin_id)}."
        return f"No tenías ese aviso. Para ponerlo: {longshort.EJEMPLO_AVISO}"
    try:
        todos, grandes = longshort.pedir(par)
    except funding.FundingError as e:
        if str(e) == "sin futuros":
            return (
                f"<b>{telegram.escape(coin_id)}</b> no tiene futuros en Binance. "
                "Prueba con su símbolo, como /longshort btc"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = longshort.leer(par, todos, grandes)
    if resultado is None:
        return "Binance no me ha dado cuántos apuestan a cada lado. Prueba en un rato."
    if orden == funding.AVISA:
        # Si ya está en un lado lo apunto: avisar de lo que acabas de ver sobra.
        database.guardar_longshort(
            config.database_path,
            longshort.Vigilado(
                par, coin_id, longshort.extremo(resultado), datetime.now(timezone.utc)
            ),
        )
        _, ahora = longshort.lectura(resultado)
        return (
            f"🔔 Hecho: te aviso cuando en <b>{telegram.escape(coin_id)}</b> se vaya "
            "más gente de lo normal a apostar a un lado. Ahora: "
            f"{ahora.lower()}.\n"
            f"Para quitarlo: /longshort {telegram.escape(coin_id)} no"
        )
    avisa = any(v.par == par for v in database.get_longshort(config.database_path))
    return alerts.formatear_longshort(resultado, coin_id, avisa)


def _funding(config: Config, argumento: str) -> str | comandos.ConBotones:
    argumento, orden = funding.separar(argumento)
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /funding btc"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /funding btc"
        coin_id = vigiladas[0].coin_id

    par = funding.par(coin_id, argumento)
    if orden == funding.QUITAR:
        if database.quitar_funding(config.database_path, par):
            return f"Hecho, ya no te aviso del funding de {telegram.escape(coin_id)}."
        return f"No tenías ese aviso. Para ponerlo: {funding.EJEMPLO_AVISO}"
    try:
        ahora, antes = funding.pedir(par)
    except funding.FundingError as e:
        if str(e) == "sin futuros":
            return (
                f"<b>{telegram.escape(coin_id)}</b> no tiene futuros en Binance. "
                "Prueba con su símbolo, como /funding btc"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    resultado = funding.leer(par, ahora, antes)
    if resultado is None:
        return "Binance no me ha dado el funding. Prueba en un rato."
    if orden == funding.AVISA:
        # Si ya está en una punta lo apunto: avisar de lo que acabas de ver sobra.
        database.guardar_funding(
            config.database_path,
            funding.Vigilado(
                par, coin_id, funding.extremo(resultado), datetime.now(timezone.utc)
            ),
        )
        return (
            f"🔔 Hecho: te aviso cuando el funding de <b>{telegram.escape(coin_id)}"
            "</b> se vaya a un extremo, muy apalancado al alza o muchos apostando "
            f"a que baja. Ahora: {resultado.emoji} {resultado.nivel.lower()}.\n"
            f"Para quitarlo: /funding {telegram.escape(coin_id)} no"
        )
    avisa = any(v.par == par for v in database.get_funding(config.database_path))
    return comandos.ConBotones(
        alerts.formatear_funding(resultado, avisa),
        botones.actualizar(f"/funding {coin_id}"),
    )


def _spread(config: Config, argumento: str) -> str | comandos.ConBotones:
    try:
        coin_ids = spread.interpretar(argumento)
    except spread.SpreadError as e:
        return telegram.escape(str(e))
    if not coin_ids:
        vigiladas = _con_cambios(config).watchlist
        coin_ids = [w.coin_id for w in vigiladas][: simbolos.MAX_VARIAS]
    if not coin_ids:
        return f"¿De cuáles? Por ejemplo: {spread.EJEMPLO}"
    if config.vs_currency not in binance.MONEDAS:
        return "Binance solo me da precios en euros o en dólares."

    # Los dos de ahora y no lo guardado: si no, la diferencia sería de minutos.
    try:
        de_coingecko = coingecko.get_prices(coin_ids, config.vs_currency)
    except coingecko.CoinGeckoError as e:
        return f"CoinGecko no contesta ahora mismo: {telegram.escape(str(e))}"
    try:
        de_binance = binance.precios(coin_ids, config.vs_currency)
    except binance.BinanceError as e:
        return f"Binance no contesta ahora mismo: {telegram.escape(str(e))}"

    filas, sueltas = spread.calcular(coin_ids, de_coingecko, de_binance)
    if not filas:
        return "No he podido comparar ninguna. " + "; ".join(
            f"{c}: {spread.por_que_no(c)}" for c in sueltas
        )
    texto = alerts.con_fuente(spread.texto(filas, sueltas, config.vs_currency))
    # Con lo que escribiste y no con los ids, que «avalanche-2» ocupa mucho.
    orden = f"/spread {argumento}".strip()
    if len(orden.encode()) > botones.MAX_DATOS:
        return texto
    return comandos.ConBotones(texto, botones.actualizar(orden))


def _miedo(config: Config, argumento: str = "") -> Respuesta:
    if periodo.es_tramo(argumento.strip()):
        return _miedo_tramo(config, argumento.strip())
    try:
        pedido = aviso_miedo.interpretar(argumento)
    except aviso_miedo.AvisoMiedoError as e:
        return telegram.escape(str(e))
    if pedido is False:
        if database.aviso_miedo(config.database_path) is None:
            return "No tenías puesto el aviso del miedo y codicia."
        database.guardar_aviso_miedo(config.database_path, None)
        return "Hecho, ya no te aviso del miedo y codicia."
    if pedido is not None:
        return _avisar_miedo(config, pedido)
    try:
        lista = miedo.pedir()
    except miedo.MiedoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    texto = alerts.formatear_miedo(lista)
    if not lista:
        return texto
    return comandos.ConBotones(
        texto, [[("📈 90 días", "/miedo 90d"), *botones.actualizar("/miedo")[0]]]
    )


def _miedo_tramo(config: Config, texto: str) -> Respuesta:
    # Un número suelto aquí son días, que el índice no va por horas.
    texto = f"{texto}d" if texto.isdigit() else texto
    try:
        dias = round(periodo.leer(texto) / 24)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if dias < miedo.MINIMO:
        return f"El índice sale una vez al día: como poco, /miedo {miedo.MINIMO}d"
    try:
        t = miedo.tramo(miedo.historico(dias))
    except miedo.MiedoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if t is None:
        return alerts.formatear_miedo([])
    pie = alerts.formatear_miedo_tramo(t)
    try:
        png = grafica.dibujar_miedo(t, tinta=_tinta(config))
    except grafica.GraficaError as e:
        logger.error("No se pudo dibujar el miedo: %s", e)
        return pie
    return comandos.Foto(png, pie, pie)


def _avisar_miedo(config: Config, e: aviso_miedo.Estado) -> str:
    try:
        lista = miedo.pedir()
    except miedo.MiedoError:
        # Se pone igual: el aviso lo mirará en el siguiente ciclo.
        lista = []
    hoy = lista[0] if lista else None
    if hoy is not None:
        # Si ya está en una zona, no aviso de ella hasta que salga y vuelva.
        e = aviso_miedo.Estado(e.abajo, e.arriba, aviso_miedo.zona(hoy.valor, e))
    database.guardar_aviso_miedo(config.database_path, e)
    return alerts.formatear_miedo_puesto(e, hoy)


def _mercado(config: Config) -> str | comandos.ConBotones:
    try:
        datos = coingecko.mercado_global(config.vs_currency)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    texto = alerts.formatear_mercado(datos, config.vs_currency)
    if datos.total is None and datos.bitcoin is None:
        return texto
    return comandos.ConBotones(alerts.con_fuente(texto), botones.actualizar("/mercado"))


def _dominancia(config: Config, argumento: str = "") -> Respuesta:
    if periodo.es_tramo(argumento.strip()):
        return _dominancia_tramo(config, argumento.strip())
    try:
        pedido = aviso_dominancia.interpretar(argumento)
    except aviso_dominancia.AvisoDominanciaError as e:
        return telegram.escape(str(e))
    if pedido is False:
        if database.aviso_dominancia(config.database_path) is None:
            return "No tenías puesto el aviso de la dominancia."
        database.guardar_aviso_dominancia(config.database_path, None)
        return "Hecho, ya no te aviso de la dominancia."
    try:
        datos = coingecko.mercado_global(config.vs_currency)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    if datos.bitcoin is None:
        return "CoinGecko no ha dicho qué parte es de bitcoin. Prueba en un rato."

    ahora = datetime.now(timezone.utc)
    if pedido is not None:
        try:
            aviso = aviso_dominancia.poner(pedido, datos.bitcoin, ahora)
        except aviso_dominancia.AvisoDominanciaError as e:
            return telegram.escape(str(e))
        database.guardar_aviso_dominancia(config.database_path, aviso)
        _guardar_foto(config, datos, ahora)
        return alerts.formatear_dominancia_puesta(aviso, datos.bitcoin)
    fotos = database.get_dominancia(_del_mercado(config), dominancia.HORAS)
    resultado = dominancia.calcular(datos, fotos, ahora)
    # Ya que se ha consultado, que sirva de foto de hoy si no la había.
    _guardar_foto(config, datos, ahora)
    return alerts.con_fuente(alerts.formatear_dominancia(resultado))


def _dominancia_tramo(config: Config, texto: str) -> Respuesta:
    # Como en /miedo: hay una foto al día, así que un número suelto son días.
    texto = f"{texto}d" if texto.isdigit() else texto
    try:
        horas = periodo.leer(texto)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if horas < dominancia.MINIMO * 24:
        return f"Guardo una foto al día: como poco, /dominancia {dominancia.MINIMO}d"
    # Sin consultas: solo las fotos guardadas, como la tarjeta del panel.
    fotos = database.get_dominancia(_del_mercado(config), horas + 12)
    t = dominancia.tramo(fotos)
    if t is None:
        return (
            f"Aún tengo {len(fotos)} de {dominancia.MINIMO} fotos para la gráfica. "
            "Guardo una al día mientras está en marcha con --loop"
        )
    pie = alerts.formatear_dominancia_tramo(t)
    try:
        png = grafica.dibujar_dominancia(t, tinta=_tinta(config))
    except grafica.GraficaError as e:
        logger.error("No se pudo dibujar la dominancia: %s", e)
        return pie
    return comandos.Foto(png, pie, pie)


def foto_dominancia(config: Config) -> None:
    """Una vez al día apunta qué parte del mercado es bitcoin. Gasta una consulta."""
    ahora = datetime.now(timezone.utc)
    try:
        if not dominancia.toca_guardar(
            database.ultima_dominancia(config.database_path), ahora
        ):
            return
        datos = coingecko.mercado_global(config.vs_currency)
    except (database.DatabaseError, coingecko.CoinGeckoError) as e:
        # Si falla, lo intenta el siguiente ciclo: no es un aviso, no corre prisa.
        logger.warning("No se pudo apuntar la dominancia: %s", e)
        return
    if datos.bitcoin is not None:
        _guardar_foto(config, datos, ahora)


def _del_mercado(config: Config) -> str:
    """Es del mercado, igual para todos: lo de un invitado va en tu archivo."""
    return config.archivo_dueño or config.database_path


def _guardar_foto(config: Config, datos: Mercado, ahora: datetime) -> None:
    try:
        ultima = database.ultima_dominancia(_del_mercado(config))
        if dominancia.toca_guardar(ultima, ahora):
            database.guardar_dominancia(
                _del_mercado(config),
                dominancia.Foto(ahora, datos.bitcoin, datos.ethereum, datos.estables),
            )
    except database.DatabaseError as e:
        logger.warning("No se pudo apuntar la dominancia: %s", e)


def _redondo(config: Config, argumento: str) -> str:
    coin_ids = simbolos.varias(argumento)
    if not argumento:
        vigiladas = _con_cambios(config).watchlist
        coin_ids = [w.coin_id for w in vigiladas][: simbolos.MAX_VARIAS]
    if not coin_ids:
        return "¿De cuál? Por ejemplo: /redondo bitcoin o /redondo btc eth"
    if len(coin_ids) > simbolos.MAX_VARIAS:
        return f"Como mucho {simbolos.MAX_VARIAS} a la vez."

    redondos = []
    for c in coin_ids:
        precio = database.get_last_price(config.database_path, c)
        if precio:
            redondos.append((c, redondo.calcular(precio)))
    if not redondos:
        nombres = ", ".join(f"<b>{telegram.escape(c)}</b>" for c in coin_ids)
        return (
            f"No tengo precios guardados de {nombres}. Solo sé de las que "
            "vigilo: míralas con /vigilar"
        )
    return alerts.formatear_redondo(redondos, config.vs_currency)


def _dia(config: Config, argumento: str) -> str:
    try:
        coin_id, fecha = dia.interpretar(argumento, date.today())
    except dia.DiaError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {dia.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, dia.HORAS, config.vs_currency
    )
    resultado = dia.calcular(serie, fecha)
    if resultado is not None:
        return alerts.formatear_dia(coin_id, resultado, config.vs_currency)

    nombre = telegram.escape(coin_id)
    try:
        bajados = coingecko.historico(
            coin_id, dia.dias_a_pedir(fecha, date.today()), config.vs_currency
        )
    except coingecko.CoinGeckoError as e:
        # Más de un año atrás, el plan gratis dice que no.
        logger.info("Sin el %s de %s en CoinGecko: %s", fecha, coin_id, e)
        bajados = []
    resultado = dia.de_coingecko(bajados, fecha)
    if resultado is not None:
        return alerts.formatear_dia(coin_id, resultado, config.vs_currency)

    otro = dia.cercano(serie, fecha)
    if otro is None and (date.today() - fecha).days > dia.UN_AÑO:
        return (
            f"No tengo precios de <b>{nombre}</b> del {fecha:%d/%m/%Y}, y CoinGecko "
            "gratis solo da el último año."
        )
    if otro is None:
        return (
            f"No tengo precios guardados de <b>{nombre}</b>. Solo sé de las que "
            "vigilo: míralas con /vigilar"
        )
    return (
        f"No tengo precios de <b>{nombre}</b> del {fecha:%d/%m/%Y}. El día más "
        f"cercano que tengo es el {otro:%d/%m/%Y}: /dia {nombre} {otro:%d/%m/%Y}"
    )


def _hoy(config: Config, argumento: str) -> str | comandos.ConBotones:
    coin_ids = simbolos.varias(argumento)
    if not argumento:
        coin_ids = [w.coin_id for w in _con_cambios(config).watchlist]
    if not coin_ids:
        return "¿De cuáles? Por ejemplo: /hoy o /hoy btc eth"
    if len(coin_ids) > simbolos.MAX_VARIAS:
        return f"Como mucho {simbolos.MAX_VARIAS} a la vez."

    ahora = datetime.now(timezone.utc)
    desde = hoy.medianoche(ahora)
    # Una hora antes de las 00:00, para tener el último precio de ayer.
    horas_atras = (ahora - desde).total_seconds() / 3600 + 1
    lineas = []
    ultimo = None
    for c in coin_ids:
        serie = database.get_serie(
            config.database_path, c, horas_atras, config.vs_currency
        )
        lineas.append((c, hoy.calcular(serie, desde)))
        if serie and (ultimo is None or serie[-1][0] > ultimo):
            ultimo = serie[-1][0]

    if all(h is None for _, h in lineas):
        return (
            "No tengo precios guardados de hoy. Solo sé de las que vigilo, y "
            "mientras estoy encendido: míralas con /vigilar"
        )
    texto = alerts.formatear_hoy(lineas, config.vs_currency, ultimo)
    comando = f"/hoy {argumento}".strip()
    # Con muchas criptos escritas no cabe en el botón: va sin él.
    if len(comando.encode()) > botones.MAX_DATOS:
        return texto
    return comandos.ConBotones(texto, botones.actualizar(comando))


def _convertir(config: Config, argumento: str) -> str:
    try:
        conversion = convertir.interpretar(argumento, config.vs_currency)
    except convertir.ConvertirError as e:
        return telegram.escape(str(e))

    coin_id = conversion.coin_id
    # Las dos en la misma consulta, que gasta lo mismo que una.
    pedidas = [coin_id, conversion.hacia] if conversion.hacia else [coin_id]
    try:
        precios = coingecko.get_prices(pedidas, config.vs_currency)
    except coingecko.CoinGeckoError as e:
        return f"No he podido mirar el precio ahora mismo: {telegram.escape(str(e))}"
    for pedida in pedidas:
        if not precios.get(pedida):
            return (
                f"No encuentro <b>{telegram.escape(pedida)}</b> en CoinGecko. "
                f"Prueba con /buscar {telegram.escape(pedida)}"
            )

    precio = precios[coin_id]
    if conversion.hacia:
        precio_hacia = precios[conversion.hacia]
        return alerts.con_fuente(
            alerts.formatear_cambio(
                conversion.cantidad,
                coin_id,
                conversion.entre(precio, precio_hacia),
                conversion.hacia,
                (precio, precio_hacia),
                config.vs_currency,
                conversion.sats,
                conversion.hacia_sats,
            )
        )

    resultado = conversion.resultado(precio)
    dinero, cripto = (
        (conversion.cantidad, resultado)
        if conversion.desde_dinero
        else (resultado, conversion.cantidad)
    )
    return alerts.con_fuente(
        alerts.formatear_conversion(
            dinero,
            cripto,
            coin_id,
            precio,
            conversion.desde_dinero,
            config.vs_currency,
            conversion.sats,
            _variacion(config, coin_id, precio),
        )
    )
