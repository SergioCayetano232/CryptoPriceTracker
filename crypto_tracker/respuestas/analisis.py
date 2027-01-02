"""Lo que se mira en el histórico de una cripto: RSI, medias, rachas, soportes..."""

import logging
from datetime import date, datetime, timedelta, timezone

from ..avisos import (
    alerts,
    aviso_patron,
    aviso_racha,
    aviso_semaforo,
    aviso_supertrend,
    puntuales,
    ruido,
    voto,
)
from ..indicadores import (
    acelerador,
    acumulacion,
    adx,
    ahr999,
    alligator,
    alma,
    arcoiris,
    aroon,
    asimetria,
    atr,
    awesome,
    backtest,
    beta,
    bollinger,
    bop,
    caida,
    caidas,
    calendario,
    cci,
    chaikin,
    chande,
    chandelier,
    ciclo,
    cme,
    cog,
    comparar,
    connors,
    coppock,
    correlacion,
    cuando,
    demarker,
    despues,
    diames,
    diasemana,
    disparidad,
    divergencia,
    donchian,
    dpo,
    dvol,
    elder,
    encima,
    eom,
    estacional,
    estocastico,
    fibonacci,
    finde,
    fisher,
    fractales,
    frama,
    fuerza,
    funding,
    guppy,
    hashribbons,
    horas,
    hull,
    hurst,
    ichimoku,
    ift,
    impulso,
    kama,
    kdj,
    keltner,
    klinger,
    kst,
    laguerre,
    lateral,
    macd,
    masa,
    maxpain,
    mayer,
    mcginley,
    media,
    mejor,
    mejoresdias,
    mfi,
    miedo,
    mvrv,
    normal,
    nvi,
    obv,
    paciencia,
    patron,
    pfe,
    pgo,
    picycle,
    pivotes,
    pmo,
    ppo,
    probabilidad,
    pvo,
    pvt,
    qqe,
    qstick,
    quieta,
    racha,
    rango,
    ratio,
    ravi,
    regresion,
    rmi,
    roc,
    rsi,
    rvi,
    rwi,
    sar,
    semaforo,
    smi,
    sobres,
    soporte,
    stc,
    stochrsi,
    sube,
    suelo,
    supertrend,
    t3,
    td,
    tema,
    trix,
    tsi,
    ulcer,
    ultimate,
    velas,
    verdes,
    vhf,
    vidya,
    volatilidad,
    vortex,
    vwap,
    vwma,
    wavetrend,
    williams,
    zigzag,
    zlema,
    zonas,
)
from ..informes import grafica, mes
from ..inversion import (
    alfa,
    calmar,
    cartera,
    dca,
    futuro,
    hubiera,
    omega,
    record,
    sharpe,
)
from ..nucleo import botones, comandos, database, periodo, simbolos, telegram
from ..nucleo.config import Config
from .base import (
    SIN_CARTERA,
    _con_cambios,
    _luces_cerradas,
    _supertrend_cerrado,
    _tinta,
    _valor_guardado,
)
from .revisiones import _calma_de

logger = logging.getLogger("crypto_tracker")


def _rango(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = rango.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {rango.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    # Sale de lo guardado, asi que no gasta consultas.
    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = rango.calcular(serie)
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> "
            f"({periodo.nombre(horas)}). Solo sé de las que vigilo: míralas "
            "con /vigilar"
        )

    primero = serie[0][0]
    falta = periodo.falta_principio(primero, datetime.now(timezone.utc), horas)
    return alerts.formatear_rango(
        coin_id, resultado, horas, config.vs_currency, primero if falta else None
    )


def _soporte(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = soporte.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {soporte.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = soporte.calcular(serie)
    if resultado is None:
        return (
            f"Necesito al menos 5 días guardados de <b>{telegram.escape(coin_id)}</b> "
            f"({periodo.nombre(horas)}). Con /rellenar {telegram.escape(coin_id)} "
            "bajo los que faltan"
        )
    return alerts.formatear_soporte(coin_id, resultado, horas, config.vs_currency)


def _backtest(config: Config, argumento: str) -> str:
    try:
        coin_id, porcentaje, horas = backtest.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {backtest.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = backtest.calcular(serie, porcentaje)
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> "
            f"({periodo.nombre(horas)}). Solo sé de las que vigilo: míralas "
            "con /vigilar"
        )

    primero = serie[0][0]
    falta = periodo.falta_principio(primero, datetime.now(timezone.utc), horas)
    return alerts.formatear_backtest(
        coin_id, resultado, horas, config.vs_currency, primero if falta else None
    )


def _caidas(config: Config, argumento: str) -> str:
    try:
        coin_id, minimo, horas = caidas.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    config = _con_cambios(config)
    if not coin_id:
        if not config.watchlist:
            return f"¿De cuál? Por ejemplo: {caidas.EJEMPLO}"
        coin_id = config.watchlist[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    horas = horas or record.horas(config.history_days)
    if coin_id == puntuales.CARTERA:
        if not config.cartera:
            return SIN_CARTERA
        posiciones = list(config.cartera)
        filas = database.get_series(
            ruta, [p.coin_id for p in posiciones], horas, moneda
        )
        serie = cartera.serie_valor(posiciones, filas)
        faltan = "de todo lo que tienes. Con /rellenar los bajo"
    else:
        serie = database.get_serie(ruta, coin_id, horas, moneda)
        nombre = telegram.escape(coin_id)
        faltan = f"de <b>{nombre}</b>. Con /rellenar {nombre} los bajo"
    resultado = caidas.calcular(volatilidad.por_dias(serie), minimo)
    if resultado is None:
        return f"No tengo ni dos días de precios {faltan}"
    return alerts.formatear_caidas(coin_id, resultado)


def _caida(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = caida.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {caida.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    if coin_id == puntuales.CARTERA:
        config = _con_cambios(config)
        if not config.cartera:
            return SIN_CARTERA
        posiciones = list(config.cartera)
        filas = database.get_series(
            config.database_path,
            [p.coin_id for p in posiciones],
            horas,
            config.vs_currency,
        )
        serie = cartera.serie_valor(posiciones, filas)
    else:
        serie = database.get_serie(
            config.database_path, coin_id, horas, config.vs_currency
        )
    resultado = caida.calcular(serie)
    if resultado is None and coin_id == puntuales.CARTERA:
        return (
            f"Aún no tengo dos precios guardados de tu cartera "
            f"({periodo.nombre(horas)}). Vuelve a preguntar en un rato."
        )
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> "
            f"({periodo.nombre(horas)}). Solo sé de las que vigilo: míralas "
            "con /vigilar"
        )

    primero = serie[0][0]
    falta = periodo.falta_principio(primero, datetime.now(timezone.utc), horas)
    return alerts.formatear_caida(
        coin_id, resultado, horas, config.vs_currency, primero if falta else None
    )


def _ulcer(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = ulcer.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {ulcer.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    if coin_id == puntuales.CARTERA:
        config = _con_cambios(config)
        if not config.cartera:
            return SIN_CARTERA
        posiciones = list(config.cartera)
        filas = database.get_series(
            config.database_path,
            [p.coin_id for p in posiciones],
            horas,
            config.vs_currency,
        )
        serie = cartera.serie_valor(posiciones, filas)
        quien = "tu cartera"
    else:
        serie = database.get_serie(
            config.database_path, coin_id, horas, config.vs_currency
        )
        quien = f"<b>{telegram.escape(coin_id)}</b>"
    resultado = ulcer.calcular(ulcer.cierres(serie))
    if resultado is None:
        return (
            f"Necesito {ulcer.MINIMO} días con precios de {quien} y no los tengo. "
            "Con /rellenar bajo los que faltan"
        )
    return alerts.formatear_ulcer(coin_id, resultado, horas)


def _sube(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = sube.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {sube.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = sube.calcular(serie)
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> "
            f"({periodo.nombre(horas)}). Solo sé de las que vigilo: míralas "
            "con /vigilar"
        )

    primero = serie[0][0]
    falta = periodo.falta_principio(primero, datetime.now(timezone.utc), horas)
    return alerts.formatear_sube(
        coin_id, resultado, horas, config.vs_currency, primero if falta else None
    )


def _verdes(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = verdes.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {verdes.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = verdes.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> de dos "
            f"días seguidos ({periodo.nombre(horas)}). Solo sé de las que vigilo: "
            "míralas con /vigilar"
        )

    falta = periodo.falta_principio(serie[0][0], datetime.now(timezone.utc), horas)
    return alerts.formatear_verdes(coin_id, resultado, horas, falta)


def _extremo(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = mejor.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {mejor.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    dias = volatilidad.por_dias(serie)
    resultado = mejor.calcular(dias)
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> de dos "
            f"días seguidos ({periodo.nombre(horas)}). Solo sé de las que vigilo: "
            "míralas con /vigilar"
        )

    falta = periodo.falta_principio(serie[0][0], datetime.now(timezone.utc), horas)
    return alerts.formatear_extremo(
        coin_id, resultado, horas, config.vs_currency, dias[0][0] if falta else None
    )


def _mejoresdias(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = mejoresdias.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {mejoresdias.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    dias = volatilidad.por_dias(serie)
    resultado = mejoresdias.calcular(dias)
    if resultado is None:
        return (
            f"Necesito al menos {mejoresdias.MINIMO} días de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Si la vigilas, con "
            f"/rellenar {telegram.escape(coin_id)} los bajo"
        )

    falta = periodo.falta_principio(serie[0][0], datetime.now(timezone.utc), horas)
    return alerts.formatear_mejores_dias(
        coin_id, resultado, horas, config.vs_currency, dias[0][0] if falta else None
    )


def _despues(config: Config, argumento: str) -> str:
    try:
        coin_id, cambio, horas = despues.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {despues.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path,
        coin_id,
        horas or record.horas(config.history_days),
        config.vs_currency,
    )
    # El de hoy aún puede darse la vuelta.
    hoy = datetime.now().astimezone().date()
    dias = [(dia, p) for dia, p in volatilidad.por_dias(serie) if dia < hoy]
    if len(dias) < 2:
        return (
            f"No tengo días guardados de <b>{telegram.escape(coin_id)}</b> para "
            f"mirarlo. Con /rellenar {telegram.escape(coin_id)} los bajo"
        )
    resultado = despues.calcular(dias, cambio)
    if resultado is None:
        return alerts.formatear_sin_despues(coin_id, cambio, dias[0][0])
    return alerts.formatear_despues(coin_id, resultado)


def _diasemana(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = diasemana.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {diasemana.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = diasemana.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> de dos "
            f"días seguidos ({periodo.nombre(horas)}). Solo sé de las que vigilo: "
            "míralas con /vigilar"
        )

    falta = periodo.falta_principio(serie[0][0], datetime.now(timezone.utc), horas)
    return alerts.formatear_diasemana(coin_id, resultado, horas, falta)


def _finde(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = finde.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {finde.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    # Hoy está a medias, y si es domingo, el finde también.
    hoy = datetime.now().astimezone().date()
    resultado = finde.calcular(
        [(dia, p) for dia, p in volatilidad.por_dias(serie) if dia < hoy]
    )
    if resultado is None:
        return (
            f"Necesito {finde.MINIMO} fines de semana enteros de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo "
            f"({periodo.nombre(horas)}). Con /rellenar {telegram.escape(coin_id)} "
            "bajo los que faltan"
        )
    return alerts.formatear_finde(coin_id, resultado)


def _diames(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = diames.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {diames.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = diames.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"No tengo un mes seguido de precios de <b>{telegram.escape(coin_id)}</b> "
            f"({periodo.nombre(horas)}). Con /rellenar {telegram.escape(coin_id)} "
            "bajo los que faltan"
        )

    falta = periodo.falta_principio(serie[0][0], datetime.now(timezone.utc), horas)
    return alerts.formatear_diames(coin_id, resultado, falta)


def _horas(config: Config, argumento: str) -> str:
    try:
        coin_id, tramo = horas.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {horas.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, tramo, config.vs_currency)
    resultado = horas.calcular(serie)
    if resultado is None:
        return (
            f"No tengo ningún día entero de precios de <b>{telegram.escape(coin_id)}"
            f"</b> ({periodo.nombre(tramo)}). Solo sé de las que vigilo y mientras "
            "estoy encendido: míralas con /vigilar"
        )
    return alerts.formatear_horas(coin_id, resultado, tramo)


def _media(config: Config, argumento: str) -> str:
    try:
        coin_id, ventanas = media.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {media.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    # El "ahora" es el último guardado, asi no gasta consultas.
    serie = database.get_serie(
        config.database_path, coin_id, max(ventanas) * 24, config.vs_currency
    )
    dias = volatilidad.por_dias(serie)
    if not dias:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b>. "
            "Solo sé de las que vigilo: míralas con /vigilar"
        )
    medias = {v: media.calcular(dias, v) for v in ventanas}
    return alerts.formatear_media(coin_id, dias[-1][1], medias, config.vs_currency)


def _racha_avisa(config: Config, argumento: str) -> str:
    try:
        coin_id, dias = aviso_racha.interpretar(argumento)
    except aviso_racha.AvisoRachaError as e:
        return telegram.escape(str(e))
    lista = database.avisos_racha(config.database_path)
    if coin_id is None:
        return alerts.formatear_avisos_racha(lista)
    nombre = f"<b>{telegram.escape(coin_id)}</b>"
    if dias is None:
        if not any(a.coin_id == coin_id for a in lista):
            return f"No tenías ningún aviso de racha de {nombre}."
        database.guardar_avisos_racha(
            config.database_path, aviso_racha.sin(lista, coin_id)
        )
        return f"Hecho, ya no te aviso de las rachas de {nombre}."
    # Sin precios guardados nunca contaría ningún día: mejor decirlo ya.
    if database.get_last_price(config.database_path, coin_id) is None:
        return (
            f"No tengo precios guardados de {nombre}, así que no podría contar sus "
            "días. Solo sé de las que vigilo o tienes: ponla con /vigilar"
        )
    lista = aviso_racha.poner(lista, coin_id, dias)
    database.guardar_avisos_racha(config.database_path, lista)
    return alerts.formatear_racha_puesta(lista[-1])


def _racha(config: Config, argumento: str) -> str:
    if aviso_racha.es_aviso(argumento):
        return _racha_avisa(config, argumento)
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /racha bitcoin"
    if argumento.lower() == puntuales.CARTERA:
        return _racha_cartera(config)
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /racha bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, racha.HORAS, config.vs_currency
    )
    dias = volatilidad.por_dias(serie)
    resultado = racha.calcular(dias)
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> de dos "
            "días seguidos que hayan cambiado. Solo sé de las que vigilo: míralas "
            "con /vigilar"
        )
    record = racha.mas_larga(dias, resultado.sube)
    return alerts.formatear_racha(
        coin_id, resultado, config.vs_currency, record, dias[0][0]
    )


def _racha_cartera(config: Config) -> str:
    posiciones = list(_con_cambios(config).cartera)
    if not posiciones:
        return SIN_CARTERA
    filas = database.get_series(
        config.database_path,
        [p.coin_id for p in posiciones],
        racha.HORAS,
        config.vs_currency,
    )
    dias = volatilidad.por_dias(cartera.serie_valor(posiciones, filas))
    resultado = racha.calcular(dias)
    if resultado is None:
        return (
            "No tengo precios guardados de tu cartera de dos días seguidos que "
            "hayan cambiado. Vuelve mañana."
        )
    record = racha.mas_larga(dias, resultado.sube)
    return alerts.formatear_racha(
        puntuales.CARTERA, resultado, config.vs_currency, record, dias[0][0]
    )


def _rsi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /rsi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /rsi bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, rsi.HORAS, config.vs_currency
    )
    resultado = rsi.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {rsi.PERIODO + 1} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Solo sé de las que "
            "vigilo, y desde que las vigilo: míralas con /vigilar"
        )
    return alerts.formatear_rsi(coin_id, resultado, config.vs_currency)


def _divergencia(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /divergencia bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /divergencia bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, rsi.HORAS, config.vs_currency
    )
    resultado = divergencia.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {divergencia.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Si la vigilas, con "
            f"/rellenar {telegram.escape(coin_id)} 90d los bajo"
        )
    return alerts.formatear_divergencia(coin_id, resultado, config.vs_currency)


def _patron_avisa(config: Config, argumento: str) -> str:
    try:
        coin_id, poner = aviso_patron.interpretar(argumento)
    except aviso_patron.AvisoPatronError as e:
        return telegram.escape(str(e))
    miradas = database.avisos_patron(config.database_path)
    if coin_id is None:
        return alerts.formatear_avisos_patron(list(miradas))
    nombre = f"<b>{telegram.escape(coin_id)}</b>"
    if not poner:
        if coin_id not in miradas:
            return f"No tenías puesto el aviso de patrones de {nombre}."
        del miradas[coin_id]
        database.guardar_avisos_patron(config.database_path, miradas)
        return f"Hecho, ya no te aviso de los patrones de {nombre}."
    if database.get_last_price(config.database_path, coin_id) is None:
        return (
            f"No tengo precios guardados de {nombre}. Solo sé de las que vigilo: "
            "ponla con /vigilar"
        )
    # La de ayer ya la ves con /patron: empiezo por la de hoy, cuando cierre.
    miradas[coin_id] = datetime.now().astimezone().date()
    database.guardar_avisos_patron(config.database_path, miradas)
    return alerts.formatear_patron_puesto(coin_id)


def _patron(config: Config, argumento: str) -> str | comandos.ConBotones:
    if aviso_patron.es_aviso(argumento):
        return _patron_avisa(config, argumento)
    try:
        coin_id, cada = patron.interpretar(argumento)
    except patron.PatronError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {patron.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, patron.horas(cada), config.vs_currency
    )
    resultado = patron.calcular(
        velas.agrupar(serie, cada), cada, datetime.now(timezone.utc)
    )
    if resultado is None:
        return (
            f"Necesito {patron.TENDENCIA + 2} velas seguidas de "
            f"<b>{telegram.escape(coin_id)}</b> y no las tengo. Solo sé de las que "
            "vigilo, y desde que las vigilo: míralas con /vigilar"
        )
    texto = alerts.formatear_patrones(coin_id, resultado, cada)
    # El tramo que sale en /historico con velas de ese tamaño.
    tramo = "30d" if cada == 24 else "7d"
    boton = ("🕯️ Ver las velas", f"/historico {coin_id} {tramo} velas")
    if len(boton[1].encode()) > botones.MAX_DATOS:
        return texto
    return comandos.ConBotones(texto, [[boton]])


def _semaforo_avisa(config: Config, argumento: str) -> str:
    try:
        coin_id, poner = aviso_semaforo.interpretar(argumento)
    except aviso_semaforo.AvisoSemaforoError as e:
        return telegram.escape(str(e))
    lista = database.avisos_semaforo(config.database_path)
    if coin_id is None:
        return alerts.formatear_semaforos_puestos(lista)
    nombre = f"<b>{telegram.escape(coin_id)}</b>"
    if not poner:
        if not any(a.coin_id == coin_id for a in lista):
            return f"No tenías puesto el aviso del semáforo de {nombre}."
        database.guardar_avisos_semaforo(
            config.database_path, aviso_semaforo.sin(lista, coin_id)
        )
        return f"Hecho, ya no te aviso del semáforo de {nombre}."
    if database.get_last_price(config.database_path, coin_id) is None:
        return (
            f"No tengo precios guardados de {nombre}. Solo sé de las que vigilo: "
            "ponla con /vigilar"
        )
    nuevo = aviso_semaforo.AvisoSemaforo(coin_id)
    try:
        indices = miedo.pedir()
    except miedo.MiedoError as e:
        logger.warning("El aviso del semaforo se pone sin saber la luz: %s", e)
        indices = []
    # Sin el miedo no me fío de la luz: la apunta el ciclo en cuanto lo tenga.
    if indices:
        sale = _luces_cerradas(config, [coin_id], indices[0]).get(coin_id)
        if sale is None:
            return (
                f"Me faltan días de {nombre} para el semáforo. "
                f"Con /rellenar {telegram.escape(coin_id)} bajo los que faltan"
            )
        hoy = datetime.now().astimezone().date()
        nuevo = aviso_semaforo.AvisoSemaforo(coin_id, sale.luz, hoy)
    database.guardar_avisos_semaforo(
        config.database_path, aviso_semaforo.poner(lista, nuevo)
    )
    return alerts.formatear_semaforo_puesto(nuevo)


def _semaforo(config: Config, argumento: str) -> str:
    if aviso_semaforo.es_aviso(argumento):
        return _semaforo_avisa(config, argumento)
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /semaforo bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /semaforo bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, rsi.HORAS, config.vs_currency
    )
    dias = volatilidad.por_dias(serie)
    if not dias:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b>. "
            "Solo sé de las que vigilo: míralas con /vigilar"
        )

    votos, faltan = [], []
    # Cada uno pide sus días; el que no llega se queda sin votar.
    de_precios = (
        ("el RSI", rsi.calcular(dias), semaforo.de_rsi),
        ("el MACD", macd.calcular(dias), semaforo.de_macd),
        ("las bandas", bollinger.calcular(dias), semaforo.de_bandas),
    )
    for nombre, resultado, votar in de_precios:
        if resultado is None:
            faltan.append(nombre)
        else:
            votos.append(votar(resultado))

    medias = {v: media.calcular(dias, v) for v in media.VENTANAS}
    voto = semaforo.de_medias(dias[-1][1], medias)
    if voto is None:
        faltan.append("las medias")
    else:
        votos.append(voto)

    # Sin días suficientes no merece la pena salir a internet a por lo demás.
    if not votos:
        return (
            f"Me faltan días de <b>{telegram.escape(coin_id)}</b> para el semáforo. "
            f"Con /rellenar {telegram.escape(coin_id)} bajo los que faltan"
        )

    try:
        indices = miedo.pedir()
    except miedo.MiedoError as e:
        logger.warning("El semaforo va sin el miedo: %s", e)
        indices = []
    if indices:
        votos.append(semaforo.de_miedo(indices[0]))
    else:
        faltan.append("el miedo")

    par = funding.par(coin_id, argumento)
    try:
        apuestas = funding.leer(par, *funding.pedir(par))
    except funding.FundingError as e:
        # Lo normal: que no tenga futuros en Binance.
        logger.info("El semaforo va sin el funding de %s: %s", par, e)
        apuestas = None
    if apuestas is None:
        faltan.append("el funding")
    else:
        votos.append(semaforo.de_funding(apuestas))

    luz = semaforo.luz(votos)
    if luz is None:
        return (
            f"Me faltan días de <b>{telegram.escape(coin_id)}</b> para el semáforo. "
            f"Con /rellenar {telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_semaforo(coin_id, votos, luz, faltan)


def _sharpe(config: Config, argumento: str) -> str:
    try:
        dias = sharpe.interpretar(argumento)
    except sharpe.SharpeError as e:
        return telegram.escape(str(e))
    posiciones = list(_con_cambios(config).cartera)
    if not posiciones:
        return SIN_CARTERA

    horas = (dias + 1) * 24
    coin_ids = [p.coin_id for p in posiciones]
    filas = database.get_series(
        config.database_path, coin_ids, horas, config.vs_currency
    )
    serie = cartera.serie_valor(posiciones, filas)
    resultado = sharpe.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {sharpe.MIN_CAMBIOS + 1} días seguidos con el precio de todo "
            "lo que tienes, y que se haya movido algo. Con /rellenar bajo los que "
            "faltan"
        )

    # Si solo tienes bitcoin, compararte con él no dice nada.
    btc = None
    if coin_ids != ["bitcoin"]:
        btc = sharpe.calcular(
            volatilidad.por_dias(
                database.get_serie(
                    config.database_path, "bitcoin", horas, config.vs_currency
                )
            )
        )
    return alerts.formatear_sharpe(resultado, btc, dias)


def _omega(config: Config, argumento: str) -> str:
    try:
        dias = omega.interpretar(argumento)
    except sharpe.SharpeError as e:
        return telegram.escape(str(e))
    posiciones = list(_con_cambios(config).cartera)
    if not posiciones:
        return SIN_CARTERA

    horas = (dias + 1) * 24
    coin_ids = [p.coin_id for p in posiciones]
    filas = database.get_series(
        config.database_path, coin_ids, horas, config.vs_currency
    )
    suyos = volatilidad.por_dias(cartera.serie_valor(posiciones, filas))
    # El tramo empieza a media tarde y pilla un trozo de un día de más.
    suyos = suyos[-(dias + 1) :]
    resultado = omega.calcular(suyos)
    if resultado is None:
        return (
            f"Necesito {omega.MIN_CAMBIOS + 1} días seguidos con el precio de todo lo "
            "que tienes, y que haya bajado alguno. Con /rellenar bajo los que faltan"
        )

    btc = None
    if coin_ids != ["bitcoin"]:
        # Los mismos días, como en /calmar.
        cuales = {dia for dia, _ in suyos}
        serie = database.get_serie(
            config.database_path, "bitcoin", horas, config.vs_currency
        )
        btc = omega.calcular(
            [(dia, p) for dia, p in volatilidad.por_dias(serie) if dia in cuales]
        )
    return alerts.formatear_omega(resultado, btc, config.vs_currency)


def _alfa(config: Config, argumento: str) -> str:
    try:
        dias = alfa.interpretar(argumento)
    except sharpe.SharpeError as e:
        return telegram.escape(str(e))
    posiciones = list(_con_cambios(config).cartera)
    if not posiciones:
        return SIN_CARTERA
    coin_ids = [p.coin_id for p in posiciones]
    if coin_ids == ["bitcoin"]:
        return (
            "Solo tienes bitcoin, así que haces lo mismo que él: tu alfa es cero. "
            "Sale en cuanto tengas otra"
        )

    filas = database.get_series(
        config.database_path, coin_ids, dias * 24, config.vs_currency
    )
    serie = database.get_serie(
        config.database_path, "bitcoin", dias * 24, config.vs_currency
    )
    resultado = alfa.calcular(
        volatilidad.por_dias(cartera.serie_valor(posiciones, filas)),
        volatilidad.por_dias(serie),
    )
    if resultado is None:
        return (
            f"Necesito {alfa.MIN_DIAS} días con el precio de bitcoin y de todo lo que "
            "tienes, y que se hayan movido. Con /rellenar bajo los que faltan"
        )
    return alerts.formatear_alfa(resultado)


def _calmar(config: Config, argumento: str) -> str:
    try:
        dias = calmar.interpretar(argumento)
    except sharpe.SharpeError as e:
        return telegram.escape(str(e))
    posiciones = list(_con_cambios(config).cartera)
    if not posiciones:
        return SIN_CARTERA

    horas = dias * 24
    coin_ids = [p.coin_id for p in posiciones]
    filas = database.get_series(
        config.database_path, coin_ids, horas, config.vs_currency
    )
    suyos = volatilidad.por_dias(cartera.serie_valor(posiciones, filas))
    resultado = calmar.calcular(suyos)
    if resultado is None:
        return (
            f"Necesito {calmar.MIN_DIAS} días con el precio de todo lo que tienes, y "
            "que haya caído alguna vez. Con /rellenar bajo los que faltan"
        )

    btc = None
    if coin_ids != ["bitcoin"]:
        # Los mismos días: si a la cartera le faltan, bitcoin no puede llevar más.
        cuales = {dia for dia, _ in suyos}
        serie = database.get_serie(
            config.database_path, "bitcoin", horas, config.vs_currency
        )
        btc = calmar.calcular(
            [(dia, p) for dia, p in volatilidad.por_dias(serie) if dia in cuales]
        )
    return alerts.formatear_calmar(resultado, btc)


def _futuro(config: Config, argumento: str) -> str:
    try:
        dias = futuro.interpretar(argumento)
    except futuro.FuturoError as e:
        return telegram.escape(str(e))
    valor = _valor_guardado(config)
    if isinstance(valor, str):
        return valor

    posiciones = list(_con_cambios(config).cartera)
    filas = database.get_series(
        config.database_path,
        [p.coin_id for p in posiciones],
        futuro.HORAS,
        config.vs_currency,
    )
    serie = cartera.serie_valor(posiciones, filas)
    resultado = futuro.calcular(valor, volatilidad.por_dias(serie), dias)
    if resultado is None:
        return (
            f"Necesito {futuro.MIN_CAMBIOS + 1} días seguidos con el precio de todo "
            "lo que tienes para saber cuánto se mueve tu cartera. Con /rellenar "
            "bajo los que faltan"
        )
    return alerts.formatear_futuro(resultado, config.vs_currency)


def _fibonacci(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = fibonacci.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {fibonacci.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = fibonacci.calcular(serie)
    if resultado is None:
        if len(serie) < 2:
            return (
                f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> "
                f"({periodo.nombre(horas)}). Con /rellenar {telegram.escape(coin_id)} "
                "bajo los que faltan"
            )
        return (
            f"<b>{telegram.escape(coin_id)}</b> apenas se ha movido "
            f"({periodo.nombre(horas)}): los niveles saldrían todos pegados"
        )

    primero = serie[0][0]
    falta = periodo.falta_principio(primero, datetime.now(timezone.utc), horas)
    return alerts.formatear_fibonacci(
        coin_id, resultado, horas, config.vs_currency, primero if falta else None
    )


def _macd(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /macd bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /macd bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, macd.HORAS, config.vs_currency
    )
    resultado = macd.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {macd.MINIMO + 1} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_macd(coin_id, resultado, config.vs_currency)


def _pivotes(config: Config, argumento: str) -> str:
    con_camarilla, argumento = pivotes.camarilla_pedida(argumento)
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /pivotes bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /pivotes bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, pivotes.HORAS, config.vs_currency
    )
    hoy = datetime.now().astimezone().date()
    falta = (
        f"No tengo los precios de ayer de <b>{telegram.escape(coin_id)}</b>. "
        f"Con /rellenar {telegram.escape(coin_id)} 3d los bajo"
    )
    if con_camarilla:
        c = (
            pivotes.camarilla(estocastico.velas(serie), serie[-1][1], hoy)
            if serie
            else None
        )
        if c is None:
            return falta
        return alerts.formatear_camarilla(coin_id, c, config.vs_currency)
    resultado = None
    if serie:
        resultado = pivotes.calcular(estocastico.velas(serie), serie[-1][1], hoy)
    if resultado is None:
        return falta
    return alerts.formatear_pivotes(coin_id, resultado, config.vs_currency)


def _adx(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /adx bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /adx bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, adx.HORAS, config.vs_currency
    )
    resultado = adx.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {adx.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_adx(coin_id, resultado)


def _faltan_dias_supertrend(coin_id: str) -> str:
    return (
        f"Necesito {supertrend.MINIMO} días seguidos de precios de "
        f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
        f"{telegram.escape(coin_id)} bajo los que faltan"
    )


def _supertrend_avisa(config: Config, argumento: str) -> str:
    try:
        coin_id, poner = aviso_supertrend.interpretar(argumento)
    except aviso_supertrend.AvisoSupertrendError as e:
        return telegram.escape(str(e))
    lista = database.avisos_supertrend(config.database_path)
    if coin_id is None:
        return alerts.formatear_supertrends_puestos(lista)
    nombre = f"<b>{telegram.escape(coin_id)}</b>"
    if not poner:
        if not any(a.coin_id == coin_id for a in lista):
            return f"No tenías puesto el aviso del Supertrend de {nombre}."
        database.guardar_avisos_supertrend(
            config.database_path, aviso_supertrend.sin(lista, coin_id)
        )
        return f"Hecho, ya no te aviso del Supertrend de {nombre}."
    if database.get_last_price(config.database_path, coin_id) is None:
        return (
            f"No tengo precios guardados de {nombre}. Solo sé de las que vigilo: "
            "ponla con /vigilar"
        )
    sale = _supertrend_cerrado(config, coin_id)
    if sale is None:
        return _faltan_dias_supertrend(coin_id)
    hoy = datetime.now().astimezone().date()
    nuevo = aviso_supertrend.AvisoSupertrend(coin_id, sale.sube, hoy)
    database.guardar_avisos_supertrend(
        config.database_path, aviso_supertrend.poner(lista, nuevo)
    )
    return alerts.formatear_supertrend_puesto(nuevo)


def _supertrend(config: Config, argumento: str) -> str:
    if aviso_supertrend.es_aviso(argumento):
        return _supertrend_avisa(config, argumento)
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /supertrend bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /supertrend bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, supertrend.HORAS, config.vs_currency
    )
    resultado = supertrend.calcular(estocastico.velas(serie))
    if resultado is None:
        return _faltan_dias_supertrend(coin_id)
    hoy = datetime.now().astimezone().date()
    return alerts.formatear_supertrend(coin_id, resultado, config.vs_currency, hoy)


def _vwap(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = vwap.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {vwap.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    serie = database.get_serie(ruta, coin_id, horas, moneda)
    dias = obv.dias(serie, database.get_volumenes(ruta, coin_id, horas, moneda))
    resultado = vwap.calcular(dias, serie[-1][1]) if serie else None
    if resultado is None:
        return (
            f"Necesito {vwap.MINIMO} días con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_vwap(coin_id, resultado, horas, moneda)


def _obv(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /obv bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /obv bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = obv.dias(
        database.get_serie(ruta, coin_id, obv.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, obv.HORAS, moneda),
    )
    resultado = obv.calcular(dias)
    if resultado is None:
        # /rellenar baja precios pero no volumen: solo queda esperar.
        return (
            f"Necesito {obv.DIAS + 1} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_obv(coin_id, resultado)


def _hurst(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /hurst bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /hurst bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, hurst.HORAS, config.vs_currency
    )
    resultado = hurst.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {hurst.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} 180d bajo los que faltan"
        )
    return alerts.formatear_hurst(coin_id, resultado)


def _donchian(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /donchian bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /donchian bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, donchian.HORAS, config.vs_currency
    )
    resultado = donchian.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {donchian.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_donchian(coin_id, resultado, config.vs_currency)


def _aroon(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /aroon bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /aroon bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, aroon.HORAS, config.vs_currency
    )
    resultado = aroon.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {aroon.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_aroon(coin_id, resultado, config.vs_currency)


def _ichimoku(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /ichimoku bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /ichimoku bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, ichimoku.HORAS, config.vs_currency
    )
    resultado = ichimoku.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {ichimoku.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} 90d bajo los que faltan"
        )
    return alerts.formatear_ichimoku(coin_id, resultado, config.vs_currency)


def _keltner(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /keltner bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /keltner bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, keltner.HORAS, config.vs_currency
    )
    resultado = keltner.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {keltner.MINIMO + 1} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_keltner(coin_id, resultado, config.vs_currency)


def _sar(config: Config, argumento: str) -> str | comandos.ConBotones:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /sar bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /sar bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, sar.HORAS, config.vs_currency
    )
    resultado = sar.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {sar.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    # Redondeado, como en /atr: un aviso a 58.123,4567 no lo pone nadie.
    return comandos.ConBotones(
        alerts.formatear_sar(coin_id, resultado, config.vs_currency),
        botones.para_atr(coin_id, [float(f"{resultado.sar:.4g}")], config.vs_currency),
    )


def _williams(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /williams bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /williams bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, williams.HORAS, config.vs_currency
    )
    resultado = williams.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {williams.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_williams(coin_id, resultado, config.vs_currency)


def _mfi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /mfi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /mfi bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = mfi.dias(
        database.get_serie(ruta, coin_id, mfi.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, mfi.HORAS, moneda),
    )
    resultado = mfi.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {mfi.MINIMO} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_mfi(coin_id, resultado)


def _roc(config: Config, argumento: str) -> str:
    try:
        coin_id, dias = roc.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {roc.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, roc.horas(dias), config.vs_currency
    )
    resultado = roc.calcular(estocastico.velas(serie), dias)
    if resultado is None:
        return (
            f"Necesito {2 * dias + 1} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_roc(coin_id, resultado)


def _vortex(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /vortex bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /vortex bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, vortex.HORAS, config.vs_currency
    )
    resultado = vortex.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {vortex.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b>, con varios cada día para saber "
            "lo más alto y lo más bajo, y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} 30d bajo uno por hora"
        )
    return alerts.formatear_vortex(coin_id, resultado)


def _acumulacion(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /acumulacion bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /acumulacion bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = mfi.dias(
        database.get_serie(ruta, coin_id, acumulacion.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, acumulacion.HORAS, moneda),
    )
    resultado = acumulacion.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {acumulacion.DIAS + 1} días seguidos con volumen y varios "
            f"precios cada día de <b>{telegram.escape(coin_id)}</b>, y no los tengo. "
            "El volumen lo guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_acumulacion(coin_id, resultado)


def _chaikin(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /chaikin bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /chaikin bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = mfi.dias(
        database.get_serie(ruta, coin_id, chaikin.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, chaikin.HORAS, moneda),
    )
    resultado = chaikin.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {chaikin.MINIMO} días seguidos con volumen y varios precios "
            f"cada día de <b>{telegram.escape(coin_id)}</b>, y no los tengo. El "
            "volumen lo guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_chaikin(coin_id, resultado)


def _lateral(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /lateral bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /lateral bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, lateral.HORAS, config.vs_currency
    )
    resultado = lateral.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {lateral.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b>, con varios cada día para saber "
            "lo más alto y lo más bajo, y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} 30d bajo uno por hora"
        )
    return alerts.formatear_lateral(coin_id, resultado)


def _elder(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /elder bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /elder bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, elder.HORAS, config.vs_currency
    )
    resultado = elder.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {elder.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b>, con varios cada día para saber "
            "lo más alto y lo más bajo, y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} 30d bajo uno por hora"
        )
    return alerts.formatear_elder(coin_id, resultado)


def _trix(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /trix bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /trix bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, trix.HORAS, config.vs_currency
    )
    resultado = trix.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {trix.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_trix(coin_id, resultado)


def _tsi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /tsi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /tsi bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, tsi.HORAS, config.vs_currency
    )
    resultado = tsi.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {tsi.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_tsi(coin_id, resultado)


def _ppo(config: Config, argumento: str) -> str:
    if argumento:
        ids = list(dict.fromkeys(simbolos.a_id(a) for a in argumento.split()))
    else:
        ids = [w.coin_id for w in _con_cambios(config).watchlist]
        if not ids:
            return "¿De cuál? Por ejemplo: /ppo bitcoin"
    ids = ids[: ppo.TOPE]

    lista, faltan = [], []
    for coin_id in ids:
        serie = database.get_serie(
            config.database_path, coin_id, ppo.HORAS, config.vs_currency
        )
        resultado = ppo.calcular(volatilidad.por_dias(serie))
        if resultado is None:
            faltan.append(coin_id)
        else:
            lista.append((coin_id, resultado))
    if not lista:
        cual = telegram.escape(ids[0])
        return (
            f"Necesito {ppo.MINIMO} días seguidos de precios de <b>{cual}</b> y no "
            f"los tengo. Con /rellenar {cual} bajo los que faltan"
        )
    if len(ids) == 1:
        return alerts.formatear_ppo(*lista[0])
    return alerts.formatear_ppos(ppo.ordenar(lista), faltan)


def _awesome(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /awesome bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /awesome bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, awesome.HORAS, config.vs_currency
    )
    resultado = awesome.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {awesome.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_awesome(coin_id, resultado, config.vs_currency)


def _regresion(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = regresion.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {regresion.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = regresion.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {regresion.MINIMO} días con precio de "
            f"<b>{telegram.escape(coin_id)}</b> en los {periodo.nombre(horas)} y no "
            f"los tengo. Con /rellenar {telegram.escape(coin_id)} bajo los que faltan"
        )
    falta = periodo.falta_principio(serie[0][0], datetime.now(timezone.utc), horas)
    return alerts.formatear_regresion(
        coin_id, resultado, horas, config.vs_currency, falta
    )


def _zigzag(config: Config, argumento: str) -> str | comandos.Foto:
    try:
        coin_id, horas, umbral = zigzag.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {zigzag.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = zigzag.calcular(volatilidad.por_dias(serie), umbral)
    nombre = telegram.escape(coin_id)
    if resultado is None:
        if len(volatilidad.por_dias(serie)) >= zigzag.MINIMO:
            cuanto = f"{umbral:g}".replace(".", ",")
            return (
                f"<b>{nombre}</b> no se ha dado la vuelta más de un {cuanto} % en "
                f"los {periodo.nombre(horas)}. Prueba con menos: /zigzag {nombre} 2%"
            )
        return (
            f"Necesito {zigzag.MINIMO} días con precio de <b>{nombre}</b> en los "
            f"{periodo.nombre(horas)} y no los tengo. Con /rellenar {nombre} bajo "
            "los que faltan"
        )
    falta = periodo.falta_principio(serie[0][0], datetime.now(timezone.utc), horas)
    texto = alerts.formatear_zigzag(
        coin_id, resultado, horas, config.vs_currency, falta
    )
    try:
        png = grafica.dibujar_zigzag(coin_id, resultado, horas, tinta=_tinta(config))
    except grafica.GraficaError as e:
        logger.error("No se pudo dibujar el zigzag: %s", e)
        return texto
    return comandos.Foto(png, texto, texto)


def _dpo(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /dpo bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /dpo bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, dpo.HORAS, config.vs_currency
    )
    resultado = dpo.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {dpo.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_dpo(coin_id, resultado)


def _stochrsi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /stochrsi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /stochrsi bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, stochrsi.HORAS, config.vs_currency
    )
    resultado = stochrsi.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {stochrsi.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_stochrsi(coin_id, resultado)


def _kama(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /kama bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /kama bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, kama.HORAS, config.vs_currency
    )
    resultado = kama.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {kama.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_kama(coin_id, resultado, config.vs_currency)


def _coppock(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /coppock bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /coppock bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, coppock.HORAS, config.vs_currency
    )
    resultado = coppock.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {coppock.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_coppock(coin_id, resultado)


def _fisher(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /fisher bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /fisher bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, fisher.HORAS, config.vs_currency
    )
    resultado = fisher.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {fisher.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_fisher(coin_id, resultado)


def _klinger(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /klinger bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /klinger bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = mfi.dias(
        database.get_serie(ruta, coin_id, klinger.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, klinger.HORAS, moneda),
    )
    resultado = klinger.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {klinger.MINIMO} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b>, y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_klinger(coin_id, resultado)


def _mcginley(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /mcginley bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /mcginley bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, mcginley.HORAS, config.vs_currency
    )
    resultado = mcginley.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {mcginley.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_mcginley(coin_id, resultado, config.vs_currency)


def _qstick(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /qstick bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /qstick bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, qstick.HORAS, config.vs_currency
    )
    resultado = qstick.calcular(velas.agrupar(serie, 24))
    if resultado is None:
        return (
            f"Necesito {qstick.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_qstick(coin_id, resultado)


def _stc(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /stc bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /stc bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, stc.HORAS, config.vs_currency
    )
    resultado = stc.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {stc.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_stc(coin_id, resultado)


def _pvt(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /pvt bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /pvt bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = obv.dias(
        database.get_serie(ruta, coin_id, pvt.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, pvt.HORAS, moneda),
    )
    resultado = pvt.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {pvt.DIAS + 1} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_pvt(coin_id, resultado)


def _eom(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /eom bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /eom bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = mfi.dias(
        database.get_serie(ruta, coin_id, eom.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, eom.HORAS, moneda),
    )
    resultado = eom.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {eom.MINIMO} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b>, y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_eom(coin_id, resultado)


def _rvi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /rvi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /rvi bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, rvi.HORAS, config.vs_currency
    )
    resultado = rvi.calcular(velas.agrupar(serie, 24))
    if resultado is None:
        return (
            f"Necesito {rvi.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b>, con varios cada día, y no los tengo"
        )
    return alerts.formatear_rvi(coin_id, resultado)


def _tema(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /tema bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /tema bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, tema.HORAS, config.vs_currency
    )
    resultado = tema.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {tema.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_tema(coin_id, resultado, config.vs_currency)


def _impulso(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /impulso bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /impulso bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, impulso.HORAS, config.vs_currency
    )
    resultado = impulso.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {impulso.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_impulso(coin_id, resultado)


def _chandelier(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /chandelier bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /chandelier bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, chandelier.HORAS, config.vs_currency
    )
    resultado = chandelier.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {chandelier.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_chandelier(coin_id, resultado, config.vs_currency)


def _alligator(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /alligator bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /alligator bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, alligator.HORAS, config.vs_currency
    )
    resultado = alligator.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {alligator.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_alligator(coin_id, resultado, config.vs_currency)


def _connors(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /connors bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /connors bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, connors.HORAS, config.vs_currency
    )
    resultado = connors.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {connors.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_connors(coin_id, resultado)


def _fractales(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /fractales bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /fractales bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, fractales.HORAS, config.vs_currency
    )
    resultado = fractales.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {fractales.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_fractales(coin_id, resultado, config.vs_currency)


def _pmo(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /pmo bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /pmo bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, pmo.HORAS, config.vs_currency
    )
    resultado = pmo.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {pmo.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_pmo(coin_id, resultado)


def _nvi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /nvi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /nvi bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = obv.dias(
        database.get_serie(ruta, coin_id, nvi.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, nvi.HORAS, moneda),
    )
    resultado = nvi.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {nvi.DIAS + 1} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_nvi(coin_id, resultado)


def _laguerre(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /laguerre bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /laguerre bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, laguerre.HORAS, config.vs_currency
    )
    resultado = laguerre.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {laguerre.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_laguerre(coin_id, resultado)


def _zlema(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /zlema bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /zlema bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, zlema.HORAS, config.vs_currency
    )
    resultado = zlema.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {zlema.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_zlema(coin_id, resultado, config.vs_currency)


def _guppy(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /guppy bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /guppy bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, guppy.HORAS, config.vs_currency
    )
    resultado = guppy.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {guppy.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_guppy(coin_id, resultado, config.vs_currency)


def _acelerador(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /acelerador bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /acelerador bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, acelerador.HORAS, config.vs_currency
    )
    resultado = acelerador.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {acelerador.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_acelerador(coin_id, resultado, config.vs_currency)


def _bop(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /bop bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /bop bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, bop.HORAS, config.vs_currency
    )
    resultado = bop.calcular(velas.agrupar(serie, 24))
    if resultado is None:
        return (
            f"Necesito {bop.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b>, y de varios a lo largo de cada día, "
            f"y no los tengo. Con /rellenar {telegram.escape(coin_id)} bajo los que "
            "faltan"
        )
    return alerts.formatear_bop(coin_id, resultado)


def _vidya(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /vidya bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /vidya bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, vidya.HORAS, config.vs_currency
    )
    resultado = vidya.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {vidya.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_vidya(coin_id, resultado, config.vs_currency)


def _t3(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /t3 bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /t3 bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, t3.HORAS, config.vs_currency
    )
    resultado = t3.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {t3.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_t3(coin_id, resultado, config.vs_currency)


def _rwi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /rwi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /rwi bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, rwi.HORAS, config.vs_currency
    )
    resultado = rwi.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {rwi.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_rwi(coin_id, resultado)


def _sobres(config: Config, argumento: str) -> str:
    try:
        coin_id, pct = sobres.interpretar(argumento)
    except sobres.SobresError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {sobres.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, sobres.HORAS, config.vs_currency
    )
    resultado = sobres.calcular(volatilidad.por_dias(serie), pct)
    if resultado is None:
        return (
            f"Necesito {sobres.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_sobres(coin_id, resultado, config.vs_currency)


def _vhf(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /vhf bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /vhf bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, vhf.HORAS, config.vs_currency
    )
    resultado = vhf.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {vhf.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_vhf(coin_id, resultado)


def _cog(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /cog bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /cog bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, cog.HORAS, config.vs_currency
    )
    resultado = cog.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {cog.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_cog(coin_id, resultado)


def _td(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /td bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /td bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, td.HORAS, config.vs_currency
    )
    resultado = td.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {td.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_td(coin_id, resultado, config.vs_currency)


def _smi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /blau bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /blau bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, smi.HORAS, config.vs_currency
    )
    resultado = smi.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {smi.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_smi(coin_id, resultado, config.vs_currency)


def _alma(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /alma bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /alma bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, alma.HORAS, config.vs_currency
    )
    resultado = alma.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {alma.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_alma(coin_id, resultado, config.vs_currency)


def _frama(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /frama bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /frama bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, frama.HORAS, config.vs_currency
    )
    resultado = frama.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {frama.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_frama(coin_id, resultado, config.vs_currency)


def _pgo(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /pgo bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /pgo bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, pgo.HORAS, config.vs_currency
    )
    resultado = pgo.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {pgo.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_pgo(coin_id, resultado, config.vs_currency)


def _vwma(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /vwma bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /vwma bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    serie = database.get_serie(ruta, coin_id, vwma.HORAS, moneda)
    volumenes = database.get_volumenes(ruta, coin_id, vwma.HORAS, moneda)
    resultado = vwma.calcular(obv.dias(serie, volumenes))
    if resultado is None:
        return (
            f"Necesito {vwma.MINIMO} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_vwma(coin_id, resultado, moneda)


def _ift(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /ift bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /ift bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, ift.HORAS, config.vs_currency
    )
    resultado = ift.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {ift.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_ift(coin_id, resultado)


def _ravi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /ravi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /ravi bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, ravi.HORAS, config.vs_currency
    )
    resultado = ravi.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {ravi.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_ravi(coin_id, resultado, config.vs_currency)


def _disparidad(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /disparidad bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /disparidad bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, disparidad.HORAS, config.vs_currency
    )
    resultado = disparidad.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {disparidad.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_disparidad(coin_id, resultado, config.vs_currency)


def _wavetrend(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /wavetrend bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /wavetrend bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, wavetrend.HORAS, config.vs_currency
    )
    resultado = wavetrend.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {wavetrend.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_wavetrend(coin_id, resultado)


def _qqe(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /qqe bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /qqe bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, qqe.HORAS, config.vs_currency
    )
    resultado = qqe.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {qqe.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_qqe(coin_id, resultado)


def _demarker(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /demarker bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /demarker bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, demarker.HORAS, config.vs_currency
    )
    resultado = demarker.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {demarker.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_demarker(coin_id, resultado)


def _kdj(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /kdj bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /kdj bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, kdj.HORAS, config.vs_currency
    )
    resultado = kdj.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {kdj.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_kdj(coin_id, resultado, config.vs_currency)


def _pfe(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /pfe bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /pfe bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, pfe.HORAS, config.vs_currency
    )
    resultado = pfe.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {pfe.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_pfe(coin_id, resultado)


def _pvo(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /pvo bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /pvo bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    serie = database.get_serie(ruta, coin_id, pvo.HORAS, moneda)
    volumenes = database.get_volumenes(ruta, coin_id, pvo.HORAS, moneda)
    resultado = pvo.calcular(obv.dias(serie, volumenes))
    if resultado is None:
        return (
            f"Necesito {pvo.MINIMO} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_pvo(coin_id, resultado)


def _rmi(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /rmi bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /rmi bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, rmi.HORAS, config.vs_currency
    )
    resultado = rmi.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {rmi.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_rmi(coin_id, resultado)


def _ultimate(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /ultimate bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /ultimate bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, ultimate.HORAS, config.vs_currency
    )
    resultado = ultimate.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {ultimate.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b>, con varios cada día para saber "
            "lo más alto y lo más bajo, y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} 30d bajo uno por hora"
        )
    return alerts.formatear_ultimate(coin_id, resultado)


def _fuerza(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /fuerza bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /fuerza bitcoin"
        coin_id = vigiladas[0].coin_id

    ruta, moneda = config.database_path, config.vs_currency
    dias = mfi.dias(
        database.get_serie(ruta, coin_id, fuerza.HORAS, moneda),
        database.get_volumenes(ruta, coin_id, fuerza.HORAS, moneda),
    )
    resultado = fuerza.calcular(dias)
    if resultado is None:
        return (
            f"Necesito {fuerza.MINIMO} días seguidos con precio y volumen de "
            f"<b>{telegram.escape(coin_id)}</b>, y no los tengo. El volumen lo "
            "guardo al consultar los precios, así que se va llenando solo"
        )
    return alerts.formatear_fuerza(coin_id, resultado)


def _masa(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /masa bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /masa bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, masa.HORAS, config.vs_currency
    )
    resultado = masa.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {masa.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b>, con varios cada día para saber "
            "lo más alto y lo más bajo, y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} 60d bajo uno por hora"
        )
    return alerts.formatear_masa(coin_id, resultado)


def _hull(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /hull bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /hull bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, hull.HORAS, config.vs_currency
    )
    resultado = hull.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {hull.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_hull(coin_id, resultado, config.vs_currency)


def _kst(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /kst bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /kst bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, kst.HORAS, config.vs_currency
    )
    resultado = kst.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {kst.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_kst(coin_id, resultado)


def _chande(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /chande bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /chande bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, chande.HORAS, config.vs_currency
    )
    resultado = chande.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {chande.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_chande(coin_id, resultado)


def _cci(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /cci bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /cci bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, cci.HORAS, config.vs_currency
    )
    resultado = cci.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {cci.MINIMO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_cci(coin_id, resultado, config.vs_currency)


def _atr(config: Config, argumento: str) -> str | comandos.ConBotones:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /atr bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /atr bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, atr.HORAS, config.vs_currency
    )
    resultado = atr.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {atr.PERIODO + 1} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    # Redondeado: un stop a 58.123,4567 no lo pone nadie.
    stops = [
        float(f"{resultado.stop(v):.4g}")
        for v in atr.VECES[:2]
        if resultado.stop(v) > 0
    ]
    return comandos.ConBotones(
        alerts.formatear_atr(coin_id, resultado, config.vs_currency),
        botones.para_atr(coin_id, stops, config.vs_currency),
    )


def _estocastico(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /estocastico bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /estocastico bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, estocastico.HORAS, config.vs_currency
    )
    resultado = estocastico.calcular(estocastico.velas(serie))
    if resultado is None:
        return (
            f"Necesito {estocastico.MINIMO + 1} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_estocastico(coin_id, resultado, config.vs_currency)


def _bollinger(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /bollinger bitcoin"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /bollinger bitcoin"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(
        config.database_path, coin_id, bollinger.HORAS, config.vs_currency
    )
    resultado = bollinger.calcular(volatilidad.por_dias(serie))
    if resultado is None:
        return (
            f"Necesito {bollinger.PERIODO} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> y no los tengo. Con /rellenar "
            f"{telegram.escape(coin_id)} bajo los que faltan"
        )
    return alerts.formatear_bollinger(coin_id, resultado, config.vs_currency)


def _probabilidad(config: Config, argumento: str) -> str:
    try:
        coin_id, objetivo, plazo = probabilidad.interpretar(argumento)
    except probabilidad.ProbabilidadError as e:
        return telegram.escape(str(e))
    serie = database.get_serie(
        config.database_path, coin_id, probabilidad.HORAS, config.vs_currency
    )
    if serie and serie[-1][1] == objetivo:
        return f"<b>{telegram.escape(coin_id)}</b> ya está justo a ese precio"
    resultado = serie and probabilidad.calcular(
        serie[-1][1], volatilidad.por_dias(serie), objetivo, plazo
    )
    if not resultado:
        return (
            f"Necesito {probabilidad.MIN_CAMBIOS + 1} días seguidos de precios de "
            f"<b>{telegram.escape(coin_id)}</b> para saber cuánto se mueve, y no los "
            f"tengo. Con /rellenar {telegram.escape(coin_id)} los bajo"
        )
    return alerts.formatear_probabilidad(coin_id, resultado, config.vs_currency)


def _encima(config: Config, argumento: str) -> str:
    try:
        coin_id, objetivo, horas = encima.interpretar(argumento)
    except (encima.EncimaError, periodo.PeriodoError) as e:
        return telegram.escape(str(e))

    cierres = database.cierres_diarios(
        config.database_path, [coin_id], round(horas / 24), config.vs_currency
    )
    # El día de hoy aún no ha cerrado.
    hoy = date.today()
    resultado = encima.calcular([(d, p) for d, _, p in cierres if d < hoy], objetivo)
    if resultado is None:
        nombre = telegram.escape(coin_id)
        return (
            f"No tengo días guardados de <b>{nombre}</b>. Con /rellenar {nombre} "
            "los bajo"
        )
    return alerts.formatear_encima(coin_id, resultado, config.vs_currency)


def _zonas(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = zonas.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {zonas.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    cierres = database.cierres_diarios(
        config.database_path, [coin_id], round(horas / 24), config.vs_currency
    )
    # El de hoy no es un cierre, pero dice por dónde va ahora.
    hoy = date.today()
    dias = [(d, p) for d, _, p in cierres if d < hoy]
    resultado = zonas.calcular(dias, cierres[-1][2]) if cierres else None
    if resultado is None:
        nombre = telegram.escape(coin_id)
        return (
            f"Me faltan días guardados de <b>{nombre}</b>: hacen falta al menos "
            f"{zonas.MINIMO}. Con /rellenar {nombre} los bajo"
        )
    return alerts.formatear_zonas(coin_id, resultado, config.vs_currency)


def _cuando(config: Config, argumento: str) -> str:
    try:
        coin_id, objetivo = cuando.interpretar(argumento)
    except cuando.CuandoError as e:
        return telegram.escape(str(e))

    serie = database.get_serie(
        config.database_path, coin_id, cuando.HORAS, config.vs_currency
    )
    resultado = cuando.calcular(serie, objetivo)
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b>. "
            "Solo sé de las que vigilo: míralas con /vigilar"
        )
    return alerts.formatear_cuando(coin_id, resultado, config.vs_currency)


def _correlacion(config: Config, argumento: str) -> str | comandos.Foto:
    try:
        ids, horas = correlacion.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if ids == [correlacion.TODAS]:
        return _correlaciones(_con_cambios(config), horas)
    if not ids:
        ids = [w.coin_id for w in _con_cambios(config).watchlist[:2]]
        if len(ids) < 2:
            return f"¿Cuáles? Por ejemplo: {correlacion.EJEMPLO}"

    una, otra = (
        volatilidad.por_dias(
            database.get_serie(config.database_path, c, horas, config.vs_currency)
        )
        for c in ids
    )
    resultado = correlacion.calcular(una, otra)
    if resultado is None:
        nombres = " y ".join(f"<b>{telegram.escape(c)}</b>" for c in ids)
        return (
            f"Necesito al menos {correlacion.MINIMO} días seguidos con precios de "
            f"{nombres} ({periodo.nombre(horas)}) y no los tengo. Solo sé de las "
            "que vigilo: míralas con /vigilar"
        )
    return alerts.formatear_correlacion(*ids, resultado, horas)


def _beta(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = beta.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if coin_id:
        ids = [coin_id]
    else:
        cambios = _con_cambios(config)
        ids = correlacion.juntar(
            [w.coin_id for w in cambios.watchlist], [p.coin_id for p in cambios.cartera]
        )
        ids = [c for c in ids if c != beta.BITCOIN]
        if not ids:
            return (
                f"No tienes ni vigilas ninguna aparte de bitcoin. Así: {beta.EJEMPLO}"
            )

    def dias(c: str) -> list:
        serie = database.get_serie(config.database_path, c, horas, config.vs_currency)
        return volatilidad.por_dias(serie)

    btc = dias(beta.BITCOIN)
    medidas = {c: beta.calcular(c, dias(c), btc) for c in ids}
    lista = [b for b in medidas.values() if b]
    if not lista:
        cuales = f"<b>{telegram.escape(coin_id)}</b>" if coin_id else "las tuyas"
        return (
            f"Necesito al menos {beta.MINIMO} días con precios de {cuales} y de "
            f"bitcoin ({periodo.nombre(horas)}) y no los tengo. Solo sé de las que "
            "vigilo: míralas con /vigilar, y con /rellenar bajo los que faltan"
        )
    if coin_id:
        return alerts.formatear_beta(lista[0], horas)
    faltan = [c for c, b in medidas.items() if b is None]
    return alerts.formatear_betas(lista, faltan, horas)


def _correlaciones(config: Config, horas: float) -> str | comandos.Foto:
    ids = correlacion.juntar(
        [w.coin_id for w in config.watchlist], [p.coin_id for p in config.cartera]
    )
    if len(ids) < 2:
        return (
            "Solo vigilas una cripto y no hay con qué compararla. Añade otra: /vigilar"
        )
    series = {
        c: volatilidad.por_dias(
            database.get_serie(config.database_path, c, horas, config.vs_currency)
        )
        for c in ids
    }
    m = correlacion.matriz(series)
    if not m.con_valor:
        return (
            f"Necesito al menos {correlacion.MINIMO} días seguidos con precios "
            f"({periodo.nombre(horas)}) de dos de ellas, y no los tengo todavía."
        )
    texto = alerts.formatear_correlaciones(m, horas)
    try:
        png = grafica.dibujar_correlaciones(
            m, periodo.nombre(horas), tinta=_tinta(config)
        )
    except Exception as e:
        logger.warning("Mando /correlacion todas sin imagen: %s", e)
        return texto
    return comandos.Foto(png, texto, texto)


def _ratio(config: Config, argumento: str) -> str | comandos.Foto:
    try:
        ids, horas = ratio.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not ids:
        ids = [w.coin_id for w in _con_cambios(config).watchlist[:2]]
        if len(ids) < 2:
            return f"¿Cuáles? Por ejemplo: {ratio.EJEMPLO}"

    una, otra = (
        volatilidad.por_dias(
            database.get_serie(config.database_path, c, horas, config.vs_currency)
        )
        for c in ids
    )
    resultado = ratio.calcular(una, otra)
    if resultado is None:
        nombres = " y ".join(f"<b>{telegram.escape(c)}</b>" for c in ids)
        return (
            f"Necesito precios de {nombres} de al menos dos días "
            f"({periodo.nombre(horas)}) y no los tengo. Solo sé de las que vigilo: "
            "míralas con /vigilar"
        )
    texto = alerts.formatear_ratio(*ids, resultado, horas)
    try:
        png = grafica.dibujar_ratio(*ids, resultado, horas, tinta=_tinta(config))
    except grafica.GraficaError as e:
        logger.error("No se pudo dibujar el ratio: %s", e)
        return texto
    pie = alerts.formatear_ratio(*ids, resultado, horas, barritas=False)
    return comandos.Foto(png, pie, texto)


def _calma(config: Config, argumento: str) -> str:
    if argumento:
        ids = [simbolos.a_id(p) for p in argumento.split()]
    else:
        ids = [w.coin_id for w in _con_cambios(config).watchlist]
    if not ids:
        return "¿De cuál? Por ejemplo: /tormenta bitcoin"
    return alerts.formatear_calma([(c, _calma_de(config, c)) for c in ids])


def _calendario(config: Config, argumento: str) -> str | comandos.Foto:
    hoy = date.today()
    try:
        coin_id, año, numero = calendario.interpretar(argumento, hoy)
    except calendario.CalendarioError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {calendario.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    # Desde el día antes del 1, que hace falta para saber cómo fue el 1.
    desde = datetime(año, numero or 1, 1).astimezone() - timedelta(days=1)
    horas = (datetime.now(timezone.utc) - desde).total_seconds() / 3600
    if coin_id == puntuales.CARTERA:
        posiciones = list(_con_cambios(config).cartera)
        if not posiciones:
            return SIN_CARTERA
        filas = database.get_series(
            config.database_path,
            [p.coin_id for p in posiciones],
            horas,
            config.vs_currency,
        )
        serie = cartera.serie_valor(posiciones, filas)
    else:
        serie = database.get_serie(
            config.database_path, coin_id, horas, config.vs_currency
        )
    dias = volatilidad.por_dias(serie)
    if numero is None:
        resultado = calendario.calcular_año(dias, año, hoy)
        # De otros años ya no hay nada que tocar: lo borrado, borrado está.
        pista = mes.pista(config.history_days, horas) if año == hoy.year else None
        texto = alerts.formatear_calendario_año(coin_id, resultado, pista)
        dibujar = grafica.dibujar_calendario_año
    else:
        resultado = calendario.calcular(dias, año, numero, hoy)
        texto = alerts.formatear_calendario(coin_id, resultado)
        dibujar = grafica.dibujar_calendario
    if not resultado.con_dato:
        return texto
    try:
        png = dibujar(coin_id, resultado, tinta=_tinta(config))
    except Exception as e:
        logger.warning("Mando /calendario sin imagen: %s", e)
        return texto
    suyas = (
        [p.coin_id for p in posiciones] if coin_id == puntuales.CARTERA else [coin_id]
    )
    primero = database.primer_dia(config.database_path, suyas, config.vs_currency)
    lados = calendario.vecinos(año, numero, primero or hoy, hoy)
    teclado = botones.para_calendario(coin_id, año, numero, *lados)
    return comandos.Foto(png, texto, texto, teclado or None)


def _estacional(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /estacional btc"
    if argumento:
        coin_id = simbolos.a_id(argumento)
    else:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /estacional btc"
        coin_id = vigiladas[0].coin_id

    try:
        velas = estacional.pedir(funding.par(coin_id, argumento))
    except estacional.EstacionalError as e:
        if str(e) == "sin datos":
            return (
                f"Binance no tiene <b>{telegram.escape(coin_id)}</b> contra el dólar. "
                "Prueba con su símbolo, como /estacional btc"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    resultado = estacional.calcular(estacional.leer(velas, datetime.now(timezone.utc)))
    if resultado is None:
        return (
            f"<b>{telegram.escape(coin_id)}</b> lleva muy poco en Binance: aún no "
            "tiene ningún mes entero"
        )
    return alerts.formatear_estacional(coin_id, resultado)


def _mayer(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return f"De una en una. Por ejemplo: {mayer.EJEMPLO}"
    # Se pensó para bitcoin, así que a secas va con él y no con la primera tuya.
    coin_id = simbolos.a_id(argumento) if argumento else "bitcoin"
    try:
        velas = mayer.pedir(funding.par(coin_id, argumento))
    except mayer.MayerError as e:
        if str(e) == "sin datos":
            return (
                f"Binance no tiene <b>{telegram.escape(coin_id)}</b> contra el dólar. "
                f"Prueba con su símbolo, como {mayer.EJEMPLO}"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"

    resultado = mayer.calcular(funding.par(coin_id, argumento), velas)
    if resultado is None:
        return (
            f"<b>{telegram.escape(coin_id)}</b> lleva menos de 200 días en Binance: "
            "aún no tiene media con la que comparar"
        )
    return alerts.formatear_mayer(resultado, coin_id)


def _arcoiris(config: Config, argumento: str) -> str | comandos.Foto:
    if argumento and simbolos.a_id(argumento) != "bitcoin":
        return "El arcoíris solo tiene sentido con bitcoin: /arcoiris"
    try:
        velas = mayer.pedir("BTCUSDT")
    except mayer.MayerError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = arcoiris.calcular(velas)
    if resultado is None:
        return "Binance no me ha dado bastantes días para la curva. Prueba en un rato."
    texto = alerts.formatear_arcoiris(resultado)
    try:
        png = grafica.dibujar_arcoiris(resultado)
    except Exception as e:
        logger.warning("Mando /arcoiris sin imagen: %s", e)
        return texto
    return comandos.Foto(png, texto, texto)


def _maxpain(config: Config, argumento: str) -> str | comandos.ConBotones:
    coin_id = simbolos.a_id(argumento) if argumento else "bitcoin"
    moneda = maxpain.MONEDAS.get(coin_id)
    if moneda is None:
        return "Deribit solo tiene opciones de bitcoin y de ethereum: /maxpain eth"
    try:
        datos = maxpain.pedir(moneda)
    except maxpain.MaxPainError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = maxpain.leer(moneda, datos, datetime.now(timezone.utc))
    if resultado is None:
        return "Deribit no me ha dado opciones del viernes. Prueba en un rato."
    return comandos.ConBotones(
        alerts.formatear_maxpain(resultado, coin_id),
        botones.actualizar(f"/maxpain {argumento}".strip()),
    )


def _dvol(config: Config, argumento: str) -> str | comandos.ConBotones:
    coin_id = simbolos.a_id(argumento) if argumento else "bitcoin"
    moneda = dvol.MONEDAS.get(coin_id)
    if moneda is None:
        return "Deribit solo tiene índice de bitcoin y de ethereum: /dvol o /dvol eth"
    try:
        datos = dvol.pedir(moneda)
    except dvol.DvolError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = dvol.leer(moneda, datos)
    if resultado is None:
        return "Deribit no me ha dado el índice. Prueba en un rato."
    return comandos.ConBotones(
        alerts.formatear_dvol(resultado, coin_id),
        botones.actualizar(f"/dvol {argumento}".strip()),
    )


def _cme(config: Config, argumento: str) -> str | comandos.ConBotones:
    if argumento and simbolos.a_id(argumento) != "bitcoin":
        return "El CME solo tiene futuros de bitcoin que se miren tanto: /cme"
    try:
        datos = cme.pedir()
    except cme.CmeError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = cme.leer(datos, datetime.now(timezone.utc))
    if resultado is None or not (resultado.huecos or resultado.parado):
        return "Binance no me ha dado bastantes horas de bitcoin. Prueba en un rato."
    return comandos.ConBotones(
        alerts.formatear_cme(resultado), botones.actualizar("/cme")
    )


def _picycle(config: Config, argumento: str) -> str:
    if argumento and simbolos.a_id(argumento) != "bitcoin":
        return "El Pi Cycle se pensó para los techos de bitcoin: /picycle"
    try:
        velas = mayer.pedir("BTCUSDT")
    except mayer.MayerError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = picycle.calcular(velas)
    if resultado is None:
        return "Binance no me ha dado 350 días de bitcoin. Prueba en un rato."
    return alerts.formatear_picycle(resultado)


def _ciclo(config: Config, argumento: str) -> str | comandos.ConBotones:
    if argumento and simbolos.a_id(argumento) != "bitcoin":
        return "Los indicadores de ciclo son de bitcoin: /ciclo"
    votos = []
    faltan = []

    # Con una sola descarga de Binance salen cinco.
    de_binance = [
        ("Mayer", lambda v: mayer.calcular("BTCUSDT", v), ciclo.de_mayer),
        ("arcoíris", arcoiris.calcular, ciclo.de_arcoiris),
        ("200 semanas", suelo.calcular, ciclo.de_suelo),
        ("Pi Cycle", picycle.calcular, ciclo.de_picycle),
        ("ahr999", ahr999.calcular, ciclo.de_ahr999),
    ]
    try:
        velas = mayer.pedir("BTCUSDT")
    except mayer.MayerError as e:
        logger.warning("/ciclo sin las velas de Binance: %s", e)
        velas = None
    for nombre, calcular, votar in de_binance:
        resultado = calcular(velas) if velas is not None else None
        if resultado is None:
            faltan.append(nombre)
        else:
            votos.append(votar(resultado))

    try:
        resultado = mvrv.leer(mvrv.pedir())
    except mvrv.MvrvError as e:
        logger.warning("/ciclo sin el MVRV: %s", e)
        resultado = None
    if resultado is None:
        faltan.append("MVRV")
    else:
        votos.append(ciclo.de_mvrv(resultado))

    try:
        resultado = hashribbons.leer(hashribbons.pedir())
    except hashribbons.HashRibbonsError as e:
        logger.warning("/ciclo sin las hash ribbons: %s", e)
        resultado = None
    if resultado is None:
        faltan.append("hash ribbons")
    else:
        votos.append(ciclo.de_hashribbons(resultado))

    if not votos:
        return "No he podido mirar ninguno ahora mismo. Prueba en un rato."
    return comandos.ConBotones(
        alerts.formatear_ciclo(votos, ciclo.veredicto(votos), faltan),
        botones.actualizar("/ciclo"),
    )


def _ahr999(config: Config, argumento: str) -> str:
    if argumento and simbolos.a_id(argumento) != "bitcoin":
        return "El ahr999 se pensó solo para bitcoin: /ahr999"
    try:
        velas = mayer.pedir("BTCUSDT")
    except mayer.MayerError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = ahr999.calcular(velas)
    if resultado is None:
        return "Binance no me ha dado 200 días de bitcoin. Prueba en un rato."
    return alerts.formatear_ahr999(resultado)


def _paciencia(config: Config, argumento: str) -> str:
    if len(argumento.split()) > 1:
        return f"De una en una. Por ejemplo: {paciencia.EJEMPLO}"
    coin_id = simbolos.a_id(argumento) if argumento else "bitcoin"
    par = funding.par(coin_id, argumento)
    try:
        velas = mayer.pedir(par)
    except mayer.MayerError as e:
        if str(e) == "sin datos":
            return (
                f"Binance no tiene <b>{telegram.escape(coin_id)}</b> contra el dólar. "
                f"Prueba con su símbolo, como {paciencia.EJEMPLO}"
            )
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = paciencia.calcular(velas)
    if resultado is None:
        return (
            f"<b>{telegram.escape(coin_id)}</b> lleva muy poco en Binance: ni dos meses"
        )
    return alerts.formatear_paciencia(resultado, coin_id)


def _suelo(config: Config, argumento: str) -> str:
    if argumento and simbolos.a_id(argumento) != "bitcoin":
        return "La media de 200 semanas va con los ciclos de bitcoin: /suelo"
    try:
        velas = mayer.pedir("BTCUSDT")
    except mayer.MayerError as e:
        return f"No he podido mirarlo ahora mismo: {telegram.escape(str(e))}"
    resultado = suelo.calcular(velas)
    if resultado is None:
        return "Binance no me ha dado 200 semanas de bitcoin. Prueba en un rato."
    return alerts.formatear_suelo(resultado)


def _comparar(config: Config, argumento: str) -> str | comandos.Foto:
    try:
        coin_ids, horas = comparar.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_ids:
        vigiladas = _con_cambios(config).watchlist
        coin_ids = [w.coin_id for w in vigiladas][: simbolos.MAX_VARIAS]
    elif coin_ids == [puntuales.CARTERA]:
        # Ella sola no se compara con nada: las que vigilas, sin pasar de la gráfica.
        vigiladas = _con_cambios(config).watchlist
        coin_ids += [w.coin_id for w in vigiladas][: comparar.MAX_GRAFICA - 1]
    if not coin_ids:
        return "¿Cuáles? Por ejemplo: /comparar btc eth sol 7d"

    posiciones = []
    if puntuales.CARTERA in coin_ids:
        posiciones = list(_con_cambios(config).cartera)
        if not posiciones:
            return SIN_CARTERA
    series = {
        c: cartera.serie_valor(
            posiciones,
            database.get_series(
                config.database_path,
                [p.coin_id for p in posiciones],
                horas,
                config.vs_currency,
            ),
        )
        if c == puntuales.CARTERA
        else database.get_serie(config.database_path, c, horas, config.vs_currency)
        for c in coin_ids
    }
    resultados, sin_datos = comparar.comparar(series, horas, datetime.now(timezone.utc))
    if not resultados:
        return (
            f"No tengo precios guardados de ninguna ({periodo.nombre(horas)}). "
            "Solo sé de las que vigilo: míralas con /vigilar"
        )
    texto = alerts.con_fuente(alerts.formatear_comparar(resultados, sin_datos, horas))
    if len(resultados) > comparar.MAX_GRAFICA:
        return texto
    try:
        png = grafica.dibujar_comparar(
            comparar.en_base_100(series, resultados), horas, tinta=_tinta(config)
        )
    except Exception as e:
        logger.warning("Mando /comparar sin imagen: %s", e)
        return texto
    return comandos.Foto(png, texto, texto)


def _quieta(config: Config) -> str | comandos.ConBotones:
    coin_ids = [w.coin_id for w in _con_cambios(config).watchlist]
    if not coin_ids:
        return "No vigilo ninguna. Añade alguna con /vigilar solana %5"

    series = {
        c: database.get_serie(config.database_path, c, quieta.HORAS, config.vs_currency)
        for c in coin_ids
    }
    quietas = quieta.calcular(series)
    if not quietas:
        return (
            "No tengo precios guardados de las últimas 24 h. Solo los guardo "
            "mientras estoy encendido."
        )
    texto = alerts.formatear_quieta(quietas, config.vs_currency)
    return comandos.ConBotones(texto, botones.actualizar("/quieta"))


def _normal(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = normal.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {normal.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    hoy = datetime.now().astimezone().date()
    resultado = normal.calcular(
        normal.en_24h(serie),
        [(dia, p) for dia, p in volatilidad.por_dias(serie) if dia < hoy],
    )
    if resultado is None:
        nombre = telegram.escape(coin_id)
        return (
            f"Necesito el precio de <b>{nombre}</b> de ahora, el de hace 24 h y "
            f"{normal.MINIMO + 1} días seguidos, y no los tengo. Con /rellenar "
            f"{nombre} bajo los que faltan"
        )
    return alerts.formatear_normal(coin_id, resultado)


def _asimetria(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = asimetria.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return f"¿De cuál? Por ejemplo: {asimetria.EJEMPLO}"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    # Hoy está a medias: contaría como un día tranquilo.
    hoy = datetime.now().astimezone().date()
    resultado = asimetria.calcular(
        [(dia, p) for dia, p in volatilidad.por_dias(serie) if dia < hoy]
    )
    if resultado is None:
        nombre = telegram.escape(coin_id)
        return (
            f"Necesito {asimetria.MINIMO + 1} días seguidos de precios de "
            f"<b>{nombre}</b>, con subidas y bajadas, y no los tengo. Con /rellenar "
            f"{nombre} los bajo"
        )
    return alerts.formatear_asimetria(coin_id, resultado)


def _volatilidad(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = volatilidad.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))
    if not coin_id:
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /volatilidad bitcoin 30d"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = volatilidad.calcular(serie)
    if resultado is None:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> de al "
            f"menos dos días ({periodo.nombre(horas)}). Solo sé de las que vigilo: "
            "míralas con /vigilar"
        )

    primero = serie[0][0]
    falta = periodo.falta_principio(primero, datetime.now(timezone.utc), horas)
    veces = {p: volatilidad.avisos(serie, p) for p in volatilidad.PRUEBAS}
    return alerts.formatear_volatilidad(
        coin_id,
        horas,
        resultado.media,
        resultado.peor,
        resultado.peor_dia,
        resultado.dias,
        veces,
        primero if falta else None,
        volatilidad.recomendar(veces, resultado.dias),
    )


def _voto(config: Config, argumento: str) -> str:
    try:
        v = voto.interpretar(argumento)
    except voto.VotoError as e:
        return telegram.escape(str(e))
    database.guardar_voto(config.database_path, v)
    desde = datetime.now(timezone.utc) - timedelta(hours=ruido.POR_DEFECTO)
    suyos = voto.contar(database.get_votos(config.database_path), v.coin_id, desde)
    return alerts.formatear_voto(v.coin_id, v.util, suyos)


def _ruido(config: Config, argumento: str) -> str:
    try:
        coin_id, horas = ruido.interpretar(argumento)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))

    vigiladas = _con_cambios(config).watchlist
    if coin_id:
        vigiladas = [w for w in vigiladas if w.coin_id == coin_id]
        if not vigiladas:
            return (
                f"No vigilo <b>{telegram.escape(coin_id)}</b>, así que no te ha "
                "avisado nunca. Lo que vigilo: /vigilar"
            )
    if not vigiladas:
        return "No vigilo ninguna. Empieza con /vigilar bitcoin %5"

    lista, primero = [], None
    votos = database.get_votos(config.database_path)
    desde = datetime.now(timezone.utc) - timedelta(hours=horas)
    for w in vigiladas:
        serie = database.get_serie(
            config.database_path, w.coin_id, horas, config.vs_currency
        )
        lista.append(ruido.analizar(serie, w, voto.contar(votos, w.coin_id, desde)))
        if serie and (primero is None or serie[0][0] > primero):
            primero = serie[0][0]

    if primero is None:
        return "Aún no tengo precios guardados. Vuelve en un rato o usa /rellenar"
    falta = periodo.falta_principio(primero, datetime.now(timezone.utc), horas)
    return alerts.formatear_ruido(
        lista, horas, config.vs_currency, primero if falta else None
    )


def _si(config: Config, argumento: str) -> str:
    try:
        pregunta = hubiera.interpretar(argumento, config.vs_currency)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))

    coin_id, horas = pregunta.coin_id, pregunta.horas
    # Con lo guardado y no con el precio de CoinGecko: asi no gasta consultas.
    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    if len(serie) < 2:
        nombre = telegram.escape(coin_id)
        return (
            f"No tengo precios guardados de <b>{nombre}</b> ({periodo.nombre(horas)}). "
            f"Solo sé de las que vigilo: míralas con /vigilar"
        )

    primero, ultimo = serie[0][0], serie[-1][0]
    ahora = datetime.now(timezone.utc)
    falta = periodo.falta_principio(primero, ahora, horas)
    # Con el bot parado unos dias, el "ahora" seria un precio viejo.
    viejo = ahora - ultimo > timedelta(hours=1)
    return alerts.con_fuente(
        alerts.formatear_hubiera(
            pregunta.cantidad,
            coin_id,
            serie[0][1],
            serie[-1][1],
            horas,
            primero if falta else None,
            config.vs_currency,
            ultimo if viejo else None,
        )
    )


def _dca(config: Config, argumento: str) -> str:
    try:
        plan = dca.interpretar(argumento, config.vs_currency)
    except periodo.PeriodoError as e:
        return telegram.escape(str(e))

    coin_id, horas = plan.coin_id, plan.horas
    serie = database.get_serie(config.database_path, coin_id, horas, config.vs_currency)
    resultado = dca.calcular(serie, plan.cantidad, plan.cada) if serie else None
    if len(serie) < 2 or not resultado.compras:
        nombre = telegram.escape(coin_id)
        return (
            f"No tengo precios guardados de <b>{nombre}</b> ({periodo.nombre(horas)}). "
            f"Solo sé de las que vigilo: míralas con /vigilar"
        )

    primero, ultimo = serie[0][0], serie[-1][0]
    ahora = datetime.now(timezone.utc)
    falta = periodo.falta_principio(primero, ahora, horas)
    viejo = ahora - ultimo > timedelta(hours=1)
    return alerts.con_fuente(
        alerts.formatear_dca(
            plan.cantidad,
            coin_id,
            dca.TEXTO[plan.frecuencia],
            resultado.compras,
            resultado.cripto,
            resultado.valor,
            horas,
            primero if falta else None,
            config.vs_currency,
            ultimo if viejo else None,
            resultado.de_golpe,
        )
    )
