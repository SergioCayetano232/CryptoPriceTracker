"""Punto de entrada: consulta precios, los guarda, compara y avisa.

Uso:
    python main.py                    una consulta y sale
    python main.py --loop             vigila en bucle
    python main.py --test             manda un mensaje de prueba a Telegram
    python main.py --status           manda un resumen de como van los precios
    python main.py --mute 2h          calla los avisos durante dos horas
    python main.py --unmute           vuelve a avisar
    python main.py --history bitcoin  muestra el historico guardado
    python main.py --panel            abre el panel web en el navegador
    python main.py --panel --red      lo abre a tu red de casa, con PANEL_CLAVE
"""

import argparse
import json
import logging
import math
import secrets
import socket
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from datetime import time as dtime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from crypto_tracker import version
from crypto_tracker.avisos import (
    alertaratio,
    alerts,
    brusco,
    buzon,
    cada,
    callar,
    calma,
    condicion,
    contexto,
    diario,
    escalera,
    extremos,
    interruptores,
    perdido,
    puntuales,
    salvo,
    stop,
)
from crypto_tracker.curiosidades import (
    adios,
    caraocruz,
    chiste,
    consejo,
    cumple,
    dado,
    dato,
    ethereum,
    excusa,
    frase,
    galleta,
    merge,
    prediccion,
    refran,
    tarot,
    whitepaper,
)
from crypto_tracker.hacienda import modelo721
from crypto_tracker.indicadores import (
    atr,
    comparar,
    correlacion,
    diasemana,
    halving,
    maximo,
    media,
    mejoresdias,
    miedo,
    rsi,
    soporte,
    supertrend,
    velas,
    volatilidad,
)
from crypto_tracker.indicadores import dia as dia_
from crypto_tracker.indicadores import horas as horas_
from crypto_tracker.informes import (
    anual,
    exportar,
    grafica,
    icono_app,
    panel,
    panel_html,
    tarjeta,
    tarjeta_anual,
)
from crypto_tracker.inversion import (
    cartera,
    emocion,
    fantasma,
    herencia,
    ideal,
    importar,
    inflacion,
    kelly,
    limite,
    meta,
    movimientos,
    pelotazo,
    record,
    rentabilidad,
    riesgo,
    sesgo,
    sharpe,
    tesis,
    timing,
    vsbtc,
)
from crypto_tracker.nucleo import (
    ajustes,
    atajos,
    backup,
    binance,
    botones,
    coingecko,
    comandos,
    copia,
    cuota,
    database,
    inline,
    latido,
    lenguaje,
    periodo,
    salud,
    simbolos,
    telegram,
    usuarios,
)
from crypto_tracker.nucleo.config import (
    Config,
    ConfigError,
    Posicion,
    load_config,
    minutos_mute,
)
from crypto_tracker.respuestas import comparaciones
from crypto_tracker.respuestas.alertas import (
    _alargar,
    _alertas,
    _comando_quitar,
    _comando_vigilar,
    _crear_alerta,
    _dejar,
    _escalera,
    _escalera_compra,
    _juntas,
    _mover,
    _nota,
    _pausar,
    _rezagada,
    _stop,
)
from crypto_tracker.respuestas.analisis import (
    _acelerador,
    _acumulacion,
    _adx,
    _ahr999,
    _alfa,
    _alligator,
    _alma,
    _arcoiris,
    _aroon,
    _asimetria,
    _atr,
    _awesome,
    _backtest,
    _beta,
    _bollinger,
    _bop,
    _caida,
    _caidas,
    _calendario,
    _calma,
    _calmar,
    _cci,
    _chaikin,
    _chande,
    _chandelier,
    _ciclo,
    _cme,
    _cog,
    _comparar,
    _connors,
    _coppock,
    _correlacion,
    _cuando,
    _dca,
    _demarker,
    _despues,
    _diames,
    _diasemana,
    _disparidad,
    _divergencia,
    _donchian,
    _dpo,
    _dvol,
    _elder,
    _encima,
    _eom,
    _estacional,
    _estocastico,
    _extremo,
    _fibonacci,
    _finde,
    _fisher,
    _fractales,
    _frama,
    _fuerza,
    _futuro,
    _guppy,
    _horas,
    _hull,
    _hurst,
    _ichimoku,
    _ift,
    _impulso,
    _kama,
    _kdj,
    _keltner,
    _klinger,
    _kst,
    _laguerre,
    _lateral,
    _macd,
    _masa,
    _maxpain,
    _mayer,
    _mcginley,
    _media,
    _mejoresdias,
    _mfi,
    _normal,
    _nvi,
    _obv,
    _omega,
    _paciencia,
    _patron,
    _pfe,
    _pgo,
    _picycle,
    _pivotes,
    _pmo,
    _ppo,
    _probabilidad,
    _pvo,
    _pvt,
    _qqe,
    _qstick,
    _quieta,
    _racha,
    _rango,
    _ratio,
    _ravi,
    _regresion,
    _rmi,
    _roc,
    _rsi,
    _ruido,
    _rvi,
    _rwi,
    _sar,
    _semaforo,
    _sharpe,
    _si,
    _smi,
    _sobres,
    _soporte,
    _stc,
    _stochrsi,
    _sube,
    _suelo,
    _supertrend,
    _t3,
    _td,
    _tema,
    _trix,
    _tsi,
    _ulcer,
    _ultimate,
    _verdes,
    _vhf,
    _vidya,
    _volatilidad,
    _vortex,
    _voto,
    _vwap,
    _vwma,
    _wavetrend,
    _williams,
    _zigzag,
    _zlema,
    _zonas,
)
from crypto_tracker.respuestas.base import (
    SIN_CARTERA,
    Respuesta,
    _alertas_ratio,
    _con_cambios,
    _indicador,
    _puntuales,
    _silenciado,
    _sin_sonido,
    _tinta,
    _variacion,
)
from crypto_tracker.respuestas.cartera import (
    _apodo,
    _aportar,
    _apy,
    _arrepentido,
    _binance,
    _borrar,
    _cartera,
    _comisiones,
    _compensar,
    _comprar,
    _compras,
    _constancia,
    _contribucion,
    _corregir,
    _deposito,
    _deshacer,
    _doble,
    _emocion,
    _emociones,
    _equilibrio,
    _escenario,
    _fantasma,
    _ganancias,
    _gratis,
    _habito,
    _herencia,
    _historia,
    _hodl,
    _ideal,
    _impuestos,
    _inflacion,
    _informe,
    _kelly,
    _limite,
    _liquidacion,
    _lotes,
    _meta,
    _mitad,
    _modelo721,
    _movimientos,
    _municion,
    _neto,
    _objetivo,
    _pelotazo,
    _permuta,
    _plan,
    _poranos,
    _posicion,
    _primera,
    _promediar,
    _rebalanceo,
    _recompensa,
    _record,
    _rentabilidad,
    _reparto,
    _retirar,
    _revisar,
    _riesgo,
    _sesgo,
    _sin,
    _sivendo,
    _tarjeta,
    _timing,
    _traspaso,
    _vender,
    _ventas,
    _volver,
    _vsbolsa,
    _vsbtc,
    betas,
)
from crypto_tracker.respuestas.datos import (
    _backup,
    _exportar,
    _rellenar,
    _restaurar,
    preparar_copia,
)
from crypto_tracker.respuestas.mercado import (
    _aleatoria,
    _altseason,
    _ath,
    _comisionred,
    _convertir,
    _dia,
    _dificultad,
    _direccion,
    _dominancia,
    _funding,
    _gwei,
    _hashribbons,
    _hoy,
    _kimchi,
    _lightning,
    _longshort,
    _mapa,
    _mercado,
    _miedo,
    _mvrv,
    _oi,
    _precio,
    _premium,
    _profundidad,
    _puesto,
    _redondo,
    _sectores,
    _spread,
    _tendencias,
    _top,
    _ultimo,
    foto_dominancia,
)
from crypto_tracker.respuestas.ratos import (
    _adivina,
    _comando_bola,
    _comando_horoscopo,
    _comando_ppt,
    _comando_quiz,
)
from crypto_tracker.respuestas.recordatorios import (
    _encuesta,
    _liga,
    _luego,
    _pienso,
    _prediccion,
    _recordar,
    _tesis,
    cerrar_predicciones,
    encuesta_semanal,
    para_luego,
    pensados,
    recordatorios,
    tesis_vencidas,
    voto_encuesta,
)
from crypto_tracker.respuestas.resumenes import (
    _anual,
    _comando_resumen,
    _comando_status,
    _enlace,
    _envivo,
    _mes,
    _panel,
    _resumenia,
    _semana,
    aviso_compensar,
    aviso_de_la_renta,
    copia_semanal,
    en_vivo,
    enviar_resumen,
    resumen_anual,
    resumen_diario,
    resumen_mensual,
    resumen_semanal,
)
from crypto_tracker.respuestas.revisiones import (
    _mandar_sueltos,
    revisar_721,
    revisar_alertas_media,
    revisar_alertas_ratio,
    revisar_altseason,
    revisar_bajon,
    revisar_calma,
    revisar_comisionred,
    revisar_concentracion,
    revisar_cruces,
    revisar_direcciones,
    revisar_dominancia,
    revisar_equilibrio,
    revisar_estables,
    revisar_funding,
    revisar_gwei,
    revisar_hito,
    revisar_ideal,
    revisar_juntas,
    revisar_longshort,
    revisar_maximos,
    revisar_meta,
    revisar_metas_cripto,
    revisar_miedo,
    revisar_patrones,
    revisar_puestos,
    revisar_rachas,
    revisar_rezagadas,
    revisar_rsi,
    revisar_salvo,
    revisar_semaforos,
    revisar_supertrend,
    revisar_tendencias,
    revisar_volumen,
)

logger = logging.getLogger("crypto_tracker")

# Si el ciclo falla estas veces seguidas, algo va mal de verdad y paramos.
MAX_FALLOS = 10


# Segundos que Telegram aguanta la conexion abierta esperando un mensaje.
ESPERA_TELEGRAM = 30

# Lo que escribiste con el bot apagado no se contesta: un /mute de anoche
# no pinta nada esta mañana.
ANTIGUEDAD_MAXIMA = 10 * 60

# {(chat, mensaje): (lo que ponía, si guardó algo)} de los últimos, por si los editas.
_contestados: dict[tuple[str, int | None], tuple[str, bool]] = {}
MAX_CONTESTADOS = 100

# Lo que se puede escribir detrás de /imagenes, y si es en oscuro.
IMAGENES = {"oscuro": True, "oscuras": True, "noche": True, "claro": False}
IMAGENES |= {"claras": False, "no": False}

# El del bucle en marcha, para que /bot sepa como va. None fuera de --loop.
_pulso: salud.Pulso | None = None
# Lo leído del último CSV de cada chat, a la espera de que pulse Importar. Si se
# reinicia el bot se pierde, pero basta con volver a mandarlo.
_importaciones: dict[str, list[importar.Operacion]] = {}
# Un historial de años de Binance no llega ni a 1 MB.
MAX_CSV = 5 * 1024 * 1024


def configurar_logs(verbose: bool = False) -> None:
    """Deja los logs con hora y nivel, para saber que paso y cuando."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


@dataclass(frozen=True)
class Pedidos:
    """Los precios de un ciclo, pedidos una vez para ti y todos los invitados."""

    precios: dict[str, float]
    # Lo pedido, no lo que llegó: un id que CoinGecko no conoce no vuelve y, si
    # mirara lo que llegó, lo pediría otra vez aparte en cada ciclo.
    pedidas: frozenset[str] = frozenset()
    respaldo: bool = False  # True si son de Binance
    error: str | None = None  # si no hay ni de CoinGecko ni de Binance


def _todas(config: Config, pendientes: list[puntuales.Puntual]) -> list[str]:
    """Lo que pide el ciclo: lo vigilado primero y luego lo demás."""
    coin_ids = [w.coin_id for w in config.watchlist]
    # Las de /alerta y la cartera pueden ser de criptos que no vigilas. Van en
    # la misma consulta, y asi la cartera tiene historico para su grafica.
    extra = [p.coin_id for p in (*pendientes, *config.cartera)]
    extra += alertaratio.criptos(_alertas_ratio(config))
    extra = [c for c in extra if c not in coin_ids and c != puntuales.CARTERA]
    return coin_ids + list(dict.fromkeys(extra))


def a_pedir(config: Config) -> list[str]:
    """Las de _todas sin caducar nada, para juntar las de todos antes del ciclo."""
    config = _con_cambios(config)
    return _todas(config, _puntuales(config))


def pedir_precios(todas: list[str], vs_currency: str) -> Pedidos:
    pedidas = frozenset(todas)
    try:
        return Pedidos(coingecko.get_prices(todas, vs_currency), pedidas)
    except coingecko.CoinGeckoError as e:
        logger.error("No se pudieron consultar los precios: %s", e)
        precios = _precios_de_binance(todas, vs_currency)
        if not precios:
            return Pedidos({}, pedidas, error=str(e))
        return Pedidos(precios, pedidas, respaldo=True)


def ejecutar_ciclo(
    config: Config,
    estado: dict[str, str],
    sin_precio: set[str] | None = None,
    pedidos: Pedidos | None = None,
) -> tuple[dict[str, str], str | None]:
    """Un ciclo completo: consultar, guardar, comparar y avisar.

    Devuelve el estado actualizado y, si no hubo precios, el porque. Si algo
    falla, lo registra y devuelve el estado sin tocar para reintentar luego.
    sin_precio son los ids de los que ya se aviso que no existen. pedidos, los
    precios ya pedidos para todos; sin ellos, los pide él.
    """
    config = _con_cambios(config)
    coin_ids = [w.coin_id for w in config.watchlist]
    pendientes = _caducar(config, _puntuales(config))
    _por_caducar(config, pendientes)
    todas = _todas(config, pendientes)

    if pedidos is None:
        pedidos = pedir_precios(todas, config.vs_currency)
    elif not pedidos.error and (
        faltan := [c for c in todas if c not in pedidos.pedidas]
    ):
        # Lo que se ha añadido entre que se juntaron y ahora: lo pido aparte.
        extra = pedir_precios(faltan, config.vs_currency)
        pedidos = replace(pedidos, precios={**pedidos.precios, **extra.precios})
    if pedidos.error:
        return estado, pedidos.error
    precios = {c: pedidos.precios[c] for c in todas if c in pedidos.precios}
    respaldo = pedidos.respaldo

    # Con los de Binance faltarán las que no tiene, pero CoinGecko sí las conoce.
    if not respaldo:
        avisar_sin_precio(
            config, coin_ids, precios, set() if sin_precio is None else sin_precio
        )

    if not precios:
        logger.warning("La consulta no devolvio ningun precio")
        return estado, "La consulta no devolvio ningun precio"

    logger.info(
        "Precios: %s",
        ", ".join(f"{c}={p}" for c, p in sorted(precios.items())),
    )

    # Lo guardado antes de esto es el pasado contra el que se miran los maximos.
    antes_de_guardar = datetime.now(timezone.utc).replace(microsecond=0)

    # Guardar no es critico: si falla el disco, aun queremos avisar.
    try:
        database.save_prices(
            config.database_path,
            precios,
            config.vs_currency,
            coingecko.volumenes(list(precios)),
        )
    except database.DatabaseError as e:
        logger.error("No se pudo guardar en la base de datos: %s", e)

    # Si falla la purga da igual, seguimos avisando.
    if config.history_days > 0:
        try:
            database.purge_old_prices(config.database_path, config.history_days)
        except database.DatabaseError as e:
            logger.error("No se pudo purgar el historico: %s", e)

    estado = _olvidar_cambiadas(config, estado)
    avisos, estado_nuevo = alerts.revisar(precios, config.watchlist, estado)
    vigiladas = {c: p for c, p in precios.items() if c in coin_ids}
    avisos += revisar_bruscos(config, vigiladas)
    avisos += revisar_extremos(config, vigiladas, antes_de_guardar)

    # Para las de /alerta cartera, lo que vale todo junto cuenta como un precio mas.
    con_cartera = dict(precios)
    valor = cartera.valor_total(list(config.cartera), precios)
    if valor is not None:
        con_cartera[puntuales.CARTERA] = valor

    pendientes = subir_moviles(config, pendientes, con_cartera)
    pendientes = seguir_stops(config, pendientes)
    pendientes = _despertar(config, pendientes, con_cartera)
    hechas = puntuales.cumplidas(pendientes, con_cartera)
    hechas, lecturas = _con_condicion(config, hechas)
    avisos += [
        alerts.Alert(
            p.coin_id,
            con_cartera[p.coin_id],
            p.objetivo,
            alerts.ALTO if p.sube else alerts.BAJO,
            puntual=True,
            repite=p.repite,
            nota=p.nota,
            condicion=lecturas.get(p.id),
        )
        for p in hechas
    ]

    if not respaldo and avisos:
        raras = _sospechosas(
            config,
            {a.coin_id: precios.get(a.coin_id) for a in avisos},
            antes_de_guardar,
        )
        if raras:
            avisos = [a for a in avisos if a.coin_id not in raras]
            hechas = [p for p in hechas if p.coin_id not in raras]
            # Como si no hubiera pasado: el siguiente ciclo lo vuelve a mirar.
            estado_nuevo = dict(estado_nuevo)
            for c in raras:
                if c in estado:
                    estado_nuevo[c] = estado[c]
                else:
                    estado_nuevo.pop(c, None)

    # Guardamos la zona de cada cripto para no repetir el aviso al reiniciar.
    try:
        database.save_state(config.database_path, estado_nuevo)
    except database.DatabaseError as e:
        logger.error("No se pudo guardar el estado de las alertas: %s", e)

    # Como con el /mute de todas: las de /alerta no se borran y saltan al volver.
    calladas = _calladas(config)
    # Si saltan cinco a la vez, mejor un mensaje que cinco notificaciones.
    sueltos = buzon.Buzon()
    revisar_bajon(config, valor, calladas, sueltos)
    revisar_hito(config, valor, calladas, sueltos)
    revisar_meta(config, valor, calladas, sueltos)
    revisar_metas_cripto(config, calladas, sueltos)
    revisar_concentracion(config, precios, calladas, sueltos)
    revisar_ideal(config, precios, calladas, sueltos)
    revisar_equilibrio(config, precios, calladas, sueltos)
    revisar_rezagadas(config, precios, sueltos)
    revisar_juntas(config, sueltos)
    revisar_funding(config, calladas, sueltos)
    revisar_longshort(config, calladas, sueltos)
    revisar_alertas_ratio(config, precios, calladas, sueltos)
    revisar_alertas_media(config, precios, calladas, sueltos)
    revisar_maximos(config, precios, calladas, sueltos)
    revisar_rachas(config, calladas, sueltos)
    revisar_semaforos(config, calladas, sueltos)
    revisar_supertrend(config, calladas, sueltos)
    revisar_patrones(config, calladas, sueltos)
    revisar_rsi(config, vigiladas, calladas, sueltos)
    revisar_cruces(config, vigiladas, calladas, sueltos)
    revisar_estables(config, list(precios), calladas, sueltos)
    revisar_volumen(config, vigiladas, calladas, sueltos)
    revisar_calma(config, vigiladas, calladas, sueltos)
    revisar_salvo(config, vigiladas, calladas, sueltos)
    revisar_721(config, valor, calladas, sueltos)
    revisar_direcciones(config, precios, sueltos)
    revisar_comisionred(config, sueltos)
    revisar_gwei(config, sueltos)
    revisar_miedo(config, sueltos)
    revisar_altseason(config, sueltos)
    revisar_puestos(config, calladas, sueltos)
    revisar_dominancia(config, sueltos)
    revisar_tendencias(config, calladas, sueltos)
    if calladas:
        avisos = [a for a in avisos if a.coin_id not in calladas]
        hechas = [p for p in hechas if p.coin_id not in calladas]

    if not avisos:
        logger.info("Ningun umbral cruzado")
        _mandar_sueltos(config, sueltos)
        return estado_nuevo, None

    # Silenciado: el estado ya se guardo, asi que al volver no llega de golpe
    # todo lo que paso mientras, solo lo que este cruzado en ese momento.
    # Las de /alerta no se borran, saltan al volver si siguen cumplidas.
    callado = _silenciado(config)
    if callado:
        logger.info(
            "Silenciado hasta las %s, no aviso de: %s",
            callado.astimezone().strftime("%H:%M"),
            ", ".join(a.coin_id for a in avisos),
        )
        _mandar_sueltos(config, sueltos)
        return estado_nuevo, None

    maximos = _maximos_avisos(config, avisos)
    avisos = [
        replace(
            a,
            variacion_24h=_variacion(config, a.coin_id, a.price),
            falta_maximo=maximo.falta_a(maximos, a.coin_id, a.price),
        )
        for a in avisos
    ]
    avisos = [replace(a, contexto=_contexto(config, a)) for a in avisos]

    # Todo en un mensaje: si cruzan tres a la vez, tres notificaciones
    # seguidas molestan y encima Telegram empieza a cortar el ritmo.
    texto = alerts.formatear_varios(avisos, config.vs_currency)
    quitadas = _de_pareja(config, pendientes, hechas)
    if quitadas:
        texto += "\n\n" + alerts.formatear_pareja_quitada(quitadas, config.vs_currency)
    if not sueltos.vacio():
        texto += "\n\n" + "\n\n".join(sueltos.textos)
    if respaldo:
        texto = f"{texto}\n\n{binance.FUENTE}"
    else:
        texto = alerts.con_fuente(texto)
    cruzadas = ", ".join(f"{a.coin_id} {a.estado}" for a in avisos)

    if telegram.send_message(
        config.telegram_token,
        config.telegram_chat_id,
        texto,
        sin_sonido=_sin_sonido(config),
        botones=botones.para_avisos(
            avisos, config.vs_currency, datetime.now(timezone.utc)
        ),
    ):
        logger.info("Aviso enviado (%d): %s", len(avisos), cruzadas)
        # Las de "siempre" no se van: se duermen hasta que el precio se aleje.
        _borrar_puntuales(config, [h for h in hechas if not h.repite] + quitadas)
        _dormir_alertas(config, [h for h in hechas if h.repite], True)
        _apuntar_avisos(config, avisos)
        _apuntar_saltadas(config, hechas, con_cartera)
        sueltos.llegaron()
    else:
        # Ni con los reintentos ha salido y el estado ya cambio. El siguiente
        # cruce volvera a avisar; las de /alerta siguen ahi.
        logger.error("No se pudo avisar de: %s", cruzadas)

    return estado_nuevo, None


def _con_condicion(
    config: Config, hechas: list[puntuales.Puntual]
) -> tuple[list[puntuales.Puntual], dict[int, tuple[condicion.Condicion, float]]]:
    """De las que han llegado al precio, las que además cumplen lo del miedo o RSI.

    Las otras se quedan esperando: si luego cambia el miedo, saltan entonces.
    """
    valores: dict[tuple[str, str], float | None] = {}
    listas, lecturas = [], {}
    for p in hechas:
        c = p.condicion
        if c is None:
            listas.append(p)
            continue
        # El miedo es el mismo para todas; una sola consulta por ciclo.
        clave = (c.indicador, "" if c.indicador == "miedo" else p.coin_id)
        if clave not in valores:
            valores[clave] = _indicador(config, c.indicador, p.coin_id)
        actual = valores[clave]
        if actual is not None and c.cumple(actual):
            listas.append(p)
            lecturas[p.id] = (c, actual)
    return listas, lecturas


def _contexto(config: Config, aviso: alerts.Alert) -> contexto.Contexto | None:
    if aviso.coin_id == puntuales.CARTERA or aviso.variacion_24h is None:
        return None
    try:
        serie = database.get_serie(
            config.database_path, aviso.coin_id, contexto.HORAS, config.vs_currency
        )
    except database.DatabaseError as e:
        # Es un extra; el aviso sale igual sin esa línea.
        logger.warning("Aviso sin contexto de %s: %s", aviso.coin_id, e)
        return None
    return contexto.buscar(serie, aviso.variacion_24h)


def _apuntar_avisos(config: Config, avisos: list[alerts.Alert]) -> None:
    """Para /ultimo. Solo los que han llegado, los del silencio no cuentan."""
    lista = [
        (a.coin_id, a.price, a.estado == alerts.ALTO)
        for a in avisos
        if a.coin_id != puntuales.CARTERA
    ]
    try:
        database.guardar_avisos(config.database_path, lista, datetime.now(timezone.utc))
    except database.DatabaseError as e:
        logger.error("No se pudo apuntar el aviso para /ultimo: %s", e)


def _apuntar_saltadas(
    config: Config, hechas: list[puntuales.Puntual], precios: dict[str, float]
) -> None:
    ahora = datetime.now(timezone.utc)
    lista = [
        puntuales.Saltada(
            p.coin_id, p.objetivo, p.sube, precios[p.coin_id], ahora, p.creada, p.nota
        )
        for p in hechas
    ]
    if not lista:
        return
    try:
        database.guardar_saltadas(config.database_path, lista, config.vs_currency)
    except database.DatabaseError as e:
        logger.error("No se pudo apuntar la alerta para /alertas saltadas: %s", e)


def _maximos_avisos(
    config: Config, avisos: list[alerts.Alert]
) -> dict[str, maximo.Maximo]:
    """Una consulta para todos, y solo cuando hay aviso: casi ningún ciclo la gasta."""
    ids = [a.coin_id for a in avisos if a.coin_id != puntuales.CARTERA]
    if not ids:
        return {}
    try:
        return coingecko.maximos(list(dict.fromkeys(ids)), config.vs_currency)
    except coingecko.CoinGeckoError as e:
        # Es un extra; el aviso sale igual sin esa línea.
        logger.warning("Aviso sin el máximo histórico: %s", e)
        return {}


def _calladas(config: Config) -> set[str]:
    try:
        return set(database.criptos_calladas(config.database_path))
    except database.DatabaseError as e:
        # Mejor algun aviso de mas que quedarse sin ninguno.
        logger.error("No se pudo leer que criptos estan calladas: %s", e)
        return set()


def _olvidar_cambiadas(config: Config, estado: dict[str, str]) -> dict[str, str]:
    """Si cambiaste la regla, el nivel guardado con la vieja daria avisos falsos."""
    try:
        cambiadas = database.tomar_de_cero(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudo mirar que criptos han cambiado: %s", e)
        return estado

    if cambiadas:
        logger.info("Empiezan de cero: %s", ", ".join(sorted(cambiadas)))
    return {c: v for c, v in estado.items() if c not in cambiadas}


def _caducar(
    config: Config, pendientes: list[puntuales.Puntual]
) -> list[puntuales.Puntual]:
    """Quita las de /alerta que han caducado sin saltar, y te lo dice."""
    # Callado no: como las que saltan, que esperen a que vuelvas.
    if _silenciado(config):
        return pendientes
    viejas = puntuales.caducadas(pendientes, datetime.now(timezone.utc))
    calladas = _calladas(config)
    viejas = [p for p in viejas if p.coin_id not in calladas]
    if not viejas:
        return pendientes

    if telegram.send_message(
        config.telegram_token,
        config.telegram_chat_id,
        alerts.formatear_caducadas(viejas, config.vs_currency),
        sin_sonido=True,
    ):
        logger.info("Caducadas: %s", ", ".join(str(p.id) for p in viejas))
        _borrar_puntuales(config, viejas)
    # Si no ha llegado el mensaje, el siguiente ciclo lo vuelve a intentar.
    return [p for p in pendientes if p not in viejas]


def _por_caducar(config: Config, pendientes: list[puntuales.Puntual]) -> None:
    """Un día antes de que caduque una /alerta, por si la quieres alargar."""
    if _silenciado(config):
        return
    try:
        avisadas = database.avisadas_por_caducar(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudo mirar qué alertas van a caducar: %s", e)
        return
    calladas = _calladas(config)
    proximas = [
        p
        for p in puntuales.por_caducar(pendientes, datetime.now(timezone.utc), avisadas)
        if p.coin_id not in calladas
    ]
    if not proximas or not telegram.send_message(
        config.telegram_token,
        config.telegram_chat_id,
        alerts.formatear_por_caducar(proximas, config.vs_currency),
        sin_sonido=True,
        botones=botones.para_caducar(proximas),
    ):
        return
    logger.info("A punto de caducar: %s", ", ".join(str(p.id) for p in proximas))
    try:
        database.guardar_por_caducar(config.database_path, proximas)
    except database.DatabaseError as e:
        logger.error("No se pudo apuntar el aviso de caducidad: %s", e)


def _de_pareja(
    config: Config,
    pendientes: list[puntuales.Puntual],
    hechas: list[puntuales.Puntual],
) -> list[puntuales.Puntual]:
    """Las que sobran porque ha saltado su pareja."""
    if not hechas:
        return []
    try:
        parejas = database.parejas(config.database_path)
    except database.DatabaseError as e:
        # Se queda la otra puesta; te llegaría luego, pero no se pierde nada.
        logger.error("No se pudieron leer las parejas de /alerta: %s", e)
        return []
    otras = puntuales.otras_de_pareja([h.id for h in hechas], parejas)
    return [p for p in pendientes if p.id in otras]


def _despertar(
    config: Config, pendientes: list[puntuales.Puntual], precios: dict[str, float]
) -> list[puntuales.Puntual]:
    """Las de "siempre" que ya se han alejado vuelven a vigilar."""
    despiertas = puntuales.despiertan(pendientes, precios)
    if not despiertas:
        return pendientes
    _dormir_alertas(config, despiertas, False)
    ids = {a.id for a in despiertas}
    return [replace(a, dormida=False) if a.id in ids else a for a in pendientes]


def _dormir_alertas(
    config: Config, alertas: list[puntuales.Puntual], dormida: bool
) -> None:
    for a in alertas:
        try:
            database.dormir_puntual(config.database_path, a.id, dormida)
        except database.DatabaseError as e:
            # Si no se duerme, avisa otra vez el siguiente ciclo. Mejor que perderla.
            logger.error("No se pudo cambiar la alerta %d: %s", a.id, e)


def _borrar_puntuales(config: Config, hechas: list[puntuales.Puntual]) -> None:
    for p in hechas:
        try:
            database.borrar_puntual(config.database_path, p.id)
        except database.DatabaseError as e:
            # Volvera a avisar el siguiente ciclo. Mejor repetido que perdido.
            logger.error("No se pudo borrar la alerta %d: %s", p.id, e)


def _precios_de_binance(coin_ids: list[str], vs_currency: str) -> dict[str, float]:
    """El plan B cuando CoinGecko no contesta, para no quedarse sin avisos."""
    try:
        precios = binance.precios(coin_ids, vs_currency)
    except binance.BinanceError as e:
        logger.error("%s", e)
        return {}
    if precios:
        # Lo de la última consulta buena ya es viejo; sin él se mira el histórico.
        coingecko.olvidar_24h()
        logger.warning("Tiro de los precios de Binance para: %s", ", ".join(precios))
    return precios


def _sospechosas(
    config: Config, precios: dict[str, float | None], guardado: datetime
) -> set[str]:
    """Las que van a avisar con un precio que Binance no ve ni de cerca."""
    # La cartera no está en Binance, y sin precio no hay nada que comparar.
    precios = {c: p for c, p in precios.items() if p and c != puntuales.CARTERA}
    try:
        otros = binance.precios(list(precios), config.vs_currency)
        antes = {
            c: database.precio_antes(config.database_path, c, guardado) for c in otros
        }
    except (binance.BinanceError, database.DatabaseError) as e:
        # Sin con qué comparar, avisamos igual: mejor eso que callar uno bueno.
        logger.warning("No he podido comparar con Binance: %s", e)
        return set()
    raras = binance.sospechosas(precios, antes, otros)
    for c in raras:
        logger.warning(
            "No aviso de %s: CoinGecko dice %s y Binance %s", c, precios[c], otros[c]
        )
    return set(raras)


def avisar_sin_precio(
    config: Config, coin_ids: list[str], precios: dict[str, float], avisadas: set[str]
) -> None:
    """Avisa una vez de los ids que CoinGecko no conoce. Si no, nunca te enteras."""
    nuevas = salud.sin_precio(coin_ids, precios, avisadas)
    if not nuevas:
        return

    texto = salud.mensaje_sin_precio(nuevas, todas=not precios)
    # Si no llega, no se apuntan: se reintenta en el siguiente ciclo.
    if _avisar_salud(config, texto):
        avisadas.update(nuevas)


def revisar_bruscos(config: Config, precios: dict[str, float]) -> list[alerts.Alert]:
    """Busca subidas o caidas fuertes dentro de la ventana de MOVIMIENTO_BRUSCO."""
    if config.brusco_porcentaje is None:
        return []

    ahora = datetime.now(timezone.utc)
    avisos = []

    for coin_id, precio in precios.items():
        desde = ahora - timedelta(minutes=config.brusco_minutos)
        try:
            # Tras un aviso solo cuenta lo que pase despues. Si no, una caida
            # del 8% avisaria en cada ciclo durante toda la hora siguiente.
            ultimo = database.ultimo_brusco(config.database_path, coin_id)
            if ultimo and ultimo > desde:
                desde = ultimo
            ventana = database.get_prices_desde(
                config.database_path, coin_id, desde, config.vs_currency
            )
        except database.DatabaseError as e:
            logger.error("No se pudo mirar el movimiento de %s: %s", coin_id, e)
            continue

        # El de ahora va aparte por si no se pudo guardar.
        aviso = brusco.revisar(
            coin_id,
            ventana + [precio],
            config.brusco_porcentaje,
            config.brusco_minutos,
        )
        if aviso is None:
            continue

        avisos.append(aviso)
        try:
            database.guardar_brusco(config.database_path, coin_id, ahora)
        except database.DatabaseError as e:
            logger.error("No se pudo apuntar el aviso brusco de %s: %s", coin_id, e)

    return avisos


def revisar_extremos(
    config: Config, precios: dict[str, float], hasta: datetime
) -> list[alerts.Alert]:
    """Busca maximos o minimos de los ultimos MAXIMOS_MINIMOS dias."""
    if config.extremos_dias is None:
        return []

    desde = hasta - timedelta(days=config.extremos_dias)
    avisos = []
    for coin_id, precio in precios.items():
        try:
            rango = database.get_rango(
                config.database_path, coin_id, desde, hasta, config.vs_currency
            )
            aviso = extremos.revisar(
                coin_id, precio, rango, hasta, config.extremos_dias
            )
            if aviso is None:
                continue
            ultimo = database.ultimo_extremo(
                config.database_path, coin_id, aviso.estado
            )
            if not extremos.toca(ultimo, hasta):
                continue
            database.guardar_extremo(config.database_path, coin_id, aviso.estado, hasta)
        except database.DatabaseError as e:
            # Sin poder apuntarlo avisaria en cada ciclo; mejor callar este.
            logger.error("No se pudo mirar el maximo o minimo de %s: %s", coin_id, e)
            continue
        avisos.append(aviso)

    return avisos


def subir_moviles(
    config: Config, pendientes: list[puntuales.Puntual], precios: dict[str, float]
) -> list[puntuales.Puntual]:
    """Los /stop movil suben con el precio. Bajando se quedan donde estaban."""
    try:
        moviles = database.moviles(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer los stops móviles: %s", e)
        return pendientes

    salen = []
    for a in pendientes:
        precio = precios.get(a.coin_id)
        nuevo = None
        if a.id in moviles and precio is not None:
            nuevo = stop.subir(a.objetivo, moviles[a.id], precio)
        if nuevo is None:
            salen.append(a)
            continue
        try:
            database.subir_puntual(config.database_path, a.id, nuevo)
        except database.DatabaseError as e:
            logger.error("No se pudo subir el stop móvil %d: %s", a.id, e)
            salen.append(a)
            continue
        logger.info("Stop móvil %d sube a %s", a.id, nuevo)
        salen.append(replace(a, objetivo=nuevo))
    return salen


def seguir_stops(
    config: Config, pendientes: list[puntuales.Puntual]
) -> list[puntuales.Puntual]:
    """Los /stop van sobre tu precio medio: si compras o vendes, se mueven con él."""
    try:
        porcentajes = database.stops(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer los stops: %s", e)
        return pendientes

    salen = []
    for a in pendientes:
        nuevo = None
        # Los puestos antes de guardar el % lo llevan en la nota.
        porcentaje = porcentajes.get(a.id, stop.porcentaje_de_nota(a.nota))
        if porcentaje is not None:
            nuevo = stop.seguir(a.objetivo, porcentaje, a.coin_id, list(config.cartera))
        if nuevo is None:
            salen.append(a)
            continue
        try:
            database.subir_puntual(config.database_path, a.id, nuevo)
        except database.DatabaseError as e:
            logger.error("No se pudo mover el stop %d: %s", a.id, e)
            salen.append(a)
            continue
        logger.info("Stop %d se mueve a %s con el precio medio", a.id, nuevo)
        salen.append(replace(a, objetivo=nuevo))
    return salen


def ejecutar_bucle(config: Config, estado: dict[str, str]) -> int:
    """Repite el ciclo cada CHECK_INTERVAL segundos hasta que se corte.

    Aguanta los fallos sueltos: si algo revienta de forma inesperada lo
    registra y sigue. Solo se rinde si falla muchas veces seguidas.
    """
    logger.info(
        "Modo bucle cada %ds. Ctrl+C para parar.",
        config.check_interval,
    )

    global _pulso
    fallos = 0
    pulso = _pulso = salud.Pulso()
    sin_precio: set[str] = set()
    offset = None

    if not telegram.set_commands(config.telegram_token, comandos.MENU):
        logger.warning("No se pudo poner el menu de comandos en Telegram")
    avisar_encendido(config)

    estados: dict[str, dict[str, str]] = {}
    sin_precios: dict[str, set[str]] = {}

    while True:
        try:
            invitados = _invitados(config)
            suyas = {c.telegram_chat_id: a_pedir(c) for c in invitados}
            # Una sola consulta con las de todos: cada invitado no gasta otra.
            todas = [*a_pedir(config), *(c for lista in suyas.values() for c in lista)]
            pedidos = pedir_precios(list(dict.fromkeys(todas)), config.vs_currency)

            estado, problema = ejecutar_ciclo(config, estado, sin_precio, pedidos)
            fallos = 0
            for tarea in tareas():
                tarea(config)
            # Es del mercado, no de nadie: con la tuya basta.
            foto_dominancia(config)
            ciclo_invitados(invitados, suyas, pedidos, estados, sin_precios)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            # Red a la que caen los errores que no previmos. Sin esto, un
            # fallo raro a las 3 de la mañana mata el vigilante entero.
            fallos += 1
            problema = f"{type(e).__name__}: {e}"
            logger.exception("Error inesperado en el ciclo (%d seguidos)", fallos)

            if fallos >= MAX_FALLOS:
                logger.error("Demasiados fallos seguidos, paro.")
                _avisar_salud(config, salud.mensaje_parado(fallos, problema))
                return 1

        texto = pulso.fallo(problema) if problema else pulso.exito()
        if texto:
            _avisar_salud(config, texto)
        # Solo con el ciclo bueno: que falte es justo lo que avisa el de fuera.
        if config.latido_url and not problema:
            latido.mandar(config.latido_url)

        # Aqui entran tambien las de los comandos de la espera anterior.
        apuntar_consultas(config)
        offset = esperar_escuchando(config, config.check_interval, offset)


def tareas() -> tuple[Callable[[Config], None], ...]:
    """Lo que se mira cada ciclo después de los avisos, igual para todos."""
    # En una función: varias se definen más abajo en este archivo.
    return (
        fin_del_silencio,
        resumen_diario,
        resumen_semanal,
        resumen_mensual,
        resumen_anual,
        aviso_compensar,
        aviso_de_la_renta,
        recordatorios,
        programados,
        para_luego,
        pensados,
        tesis_vencidas,
        cerrar_predicciones,
        encuesta_semanal,
        copia_semanal,
        en_vivo,
    )


def _invitados(config: Config) -> list[Config]:
    """La config de cada invitado, con su archivo listo."""
    try:
        lista = database.get_invitados(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer los invitados: %s", e)
        return []
    configs = []
    for invitado in lista:
        suya = usuarios.config_de(config, invitado.chat_id)
        try:
            database.init_db(suya.database_path)
        except database.DatabaseError as e:
            logger.error("No se pudo abrir lo de %s: %s", invitado.chat_id, e)
            continue
        configs.append(suya)
    return configs


def ciclo_invitados(
    invitados: list[Config],
    suyas: dict[str, list[str]],
    pedidos: "Pedidos",
    estados: dict[str, dict[str, str]],
    sin_precios: dict[str, set[str]],
) -> None:
    """El ciclo y las tareas de cada invitado, con los precios ya pedidos."""
    for suya in invitados:
        chat = suya.telegram_chat_id
        # Sin nada que vigilar no hay avisos ni resúmenes que mandar.
        if not suyas.get(chat):
            continue
        try:
            if chat not in estados:
                estados[chat] = database.load_state(suya.database_path)
            estados[chat], _ = ejecutar_ciclo(
                suya, estados[chat], sin_precios.setdefault(chat, set()), pedidos
            )
            for tarea in tareas():
                tarea(suya)
        except Exception:
            # Que lo de uno no te deje sin avisos a ti ni a los demás.
            logger.exception("Error en el ciclo del invitado %s", chat)


def avisar_encendido(config: Config) -> None:
    """Asi, si el servidor se reinicia o el vigia lo levanta, te enteras."""
    try:
        ultimo = database.ultimo_guardado(config.database_path)
    except database.DatabaseError as e:
        # Sin esto el aviso vale igual, solo sin decir cuanto estuvo apagado.
        logger.warning("No se pudo mirar el ultimo precio guardado: %s", e)
        ultimo = None

    _avisar_salud(
        config,
        salud.mensaje_encendido(
            len(_con_cambios(config).watchlist),
            config.check_interval,
            ultimo,
            datetime.now(timezone.utc),
            len(_puntuales(config)),
        ),
    )


def apuntar_consultas(config: Config, ahora: datetime | None = None) -> None:
    """Guarda las consultas hechas a CoinGecko y avisa si se acaba la cuota."""
    hechas = coingecko.tomar_consultas()
    if not hechas:
        return

    ahora = ahora or datetime.now(timezone.utc)
    try:
        total = database.sumar_consultas(config.database_path, cuota.mes(ahora), hechas)
    except database.DatabaseError as e:
        # Se pierden estas pocas; es un contador, no la contabilidad.
        logger.warning("No se pudieron apuntar las consultas: %s", e)
        return

    umbral = cuota.umbral_cruzado(total - hechas, total)
    if umbral:
        logger.warning("Llevamos %d consultas a CoinGecko este mes", total)
        _avisar_salud(config, cuota.mensaje_aviso(total, umbral, ahora))


def esperar_escuchando(config: Config, segundos: int, offset: int | None) -> int | None:
    """Espera al siguiente ciclo contestando lo que llegue por Telegram."""
    fin = time.monotonic() + segundos

    while (queda := fin - time.monotonic()) > 0:
        espera = max(1, int(min(queda, ESPERA_TELEGRAM)))
        try:
            mensajes = telegram.get_updates(config.telegram_token, offset, espera)
        except telegram.TelegramError as e:
            logger.warning("%s", e)
            # Sin esto, sin red se pondria a preguntar sin parar.
            time.sleep(min(queda, ESPERA_TELEGRAM))
            continue

        for update in mensajes:
            # Se mueve antes de contestar: si un mensaje revienta, no queremos
            # que vuelva a llegar una y otra vez.
            offset = update["update_id"] + 1
            try:
                if "callback_query" in update:
                    atender_boton(config, update["callback_query"])
                elif "inline_query" in update:
                    atender_inline(config, update["inline_query"])
                elif "poll_answer" in update:
                    atender_voto(config, update["poll_answer"])
                elif "edited_message" in update:
                    atender_editado(config, update["edited_message"])
                else:
                    atender(config, update.get("message") or {})
            except Exception:
                logger.exception("Error contestando un comando")

    return offset


def atender(config: Config, mensaje: dict) -> None:
    """Contesta un mensaje de Telegram, si viene de ti o de alguien invitado."""
    chat = str(mensaje.get("chat", {}).get("id", ""))
    texto = mensaje.get("text") or ""
    if time.time() - mensaje.get("date", 0) > ANTIGUEDAD_MAXIMA:
        logger.info("Comando antiguo, no lo contesto: %s", texto)
        return

    quien = _quien(config, chat)
    if quien is None:
        entrar(config, mensaje)
        return
    config = quien

    if mensaje.get("document"):
        with telegram.escribiendo(config.telegram_token, config.telegram_chat_id):
            recibir_archivo(config, mensaje["document"])
        return

    # Quien ya está dentro y abre un enlace de /invitar, tú el primero al probarlo.
    if usuarios.codigo_de_start(texto):
        telegram.send_message(
            config.telegram_token,
            config.telegram_chat_id,
            "Tú ya estás dentro. Las invitaciones son para otra persona.",
        )
        return

    logger.info("Comando recibido: %s", texto)
    citado = mensaje.get("reply_to_message") or {}
    if (citado.get("from") or {}).get("is_bot"):
        ids = lenguaje.criptos_del_aviso(citado)
        ordenes = lenguaje.respuesta_a(texto, ids)
        if len(ordenes) > 1:
            preguntar_cual(config, ordenes)
            return
        if ordenes:
            texto = ordenes[0][1]
    antes = database.huella(config.database_path)
    with telegram.escribiendo(config.telegram_token, config.telegram_chat_id):
        contestar(config, texto)
    _apuntar_contestado(mensaje, database.huella(config.database_path) != antes)


def _apuntar_contestado(mensaje: dict, guardo: bool) -> None:
    clave = (str(mensaje["chat"]["id"]), mensaje.get("message_id"))
    _contestados.pop(clave, None)
    _contestados[clave] = (mensaje.get("text") or "", guardo)
    while len(_contestados) > MAX_CONTESTADOS:
        _contestados.pop(next(iter(_contestados)))


def atender_editado(config: Config, mensaje: dict) -> None:
    """Has corregido un mensaje: contesto al nuevo, si el de antes no hizo nada."""
    chat = str(mensaje.get("chat", {}).get("id", ""))
    antes = _contestados.get((chat, mensaje.get("message_id")))
    # Sin saber qué hice con el de antes, mejor quieto: podría ser una /compra.
    if antes is None or antes[0] == mensaje.get("text"):
        logger.info("Mensaje editado que no contesto")
        return
    quien = _quien(config, chat)
    if quien is None:
        return
    if antes[1]:
        telegram.send_message(
            quien.telegram_token,
            quien.telegram_chat_id,
            "✋ Lo que ponía antes ya está hecho, así que no hago lo nuevo para no "
            "liarla. Mándamelo en otro mensaje. Una compra se quita con /deshacer y "
            "una alerta, con /quitar.",
        )
        return
    # La fecha del mensaje sigue siendo la de cuando lo escribiste.
    atender(config, {**mensaje, "date": mensaje.get("edit_date", 0)})


def preguntar_cual(config: Config, ordenes: list[tuple[str, str]]) -> None:
    """Has contestado a un mensaje donde salen varias."""
    telegram.send_message(
        config.telegram_token,
        config.telegram_chat_id,
        "Ahí salen varias. ¿De cuál?",
        botones=botones.elegir(ordenes),
    )


def recibir_archivo(config: Config, documento: dict) -> None:
    """Un archivo en el chat: el CSV de un exchange o el zip de una copia mía."""
    nombre = documento.get("file_name") or ""
    logger.info("Archivo recibido: %s", nombre)
    contenido = None
    es_zip = nombre.lower().endswith(".zip")
    if not es_zip and not nombre.lower().endswith(".csv"):
        respuesta = (
            "Solo sé leer el CSV de Binance, Kraken o Coinbase (mira /importar) y "
            "el zip de /backup."
        )
    elif es_zip and (documento.get("file_size") or 0) > backup.MAX_BAJAR:
        respuesta = backup.PESA
    elif not es_zip and (documento.get("file_size") or 0) > MAX_CSV:
        respuesta = "Ese CSV es demasiado grande. Mira /importar"
    else:
        contenido = telegram.descargar(config.telegram_token, documento["file_id"])
        respuesta = "No he podido bajar el archivo. Prueba otra vez."

    if contenido is not None:
        try:
            if es_zip:
                respuesta = preparar_copia(config, contenido)
            else:
                respuesta = _preparar_importacion(
                    config, contenido.decode("utf-8-sig", errors="replace")
                )
        except database.DatabaseError as e:
            logger.error("Error de la base de datos leyendo el archivo: %s", e)
            respuesta = "⚠️ Algo ha fallado con la base de datos. Mira el log."

    teclado = None
    if isinstance(respuesta, comandos.ConBotones):
        respuesta, teclado = respuesta.texto, respuesta.botones
    telegram.send_message(
        config.telegram_token, config.telegram_chat_id, respuesta, botones=teclado
    )


def _preparar_importacion(config: Config, texto: str) -> str | comandos.ConBotones:
    try:
        lectura = importar.leer(texto, config.vs_currency)
    except importar.ImportarError as e:
        return telegram.escape(str(e))

    ultimo = database.ultimo_movimiento(config.database_path)
    nuevas, repetidas, viejas = [], 0, 0
    for op in lectura.operaciones:
        if database.ya_apuntado(
            config.database_path, op.coin_id, op.tipo, op.cantidad, op.cuando
        ):
            repetidas += 1
        elif ultimo is not None and op.cuando < ultimo:
            viejas += 1
        else:
            nuevas.append(op)

    _importaciones[config.telegram_chat_id] = nuevas
    texto = alerts.formatear_importacion(
        nuevas,
        lectura.saltadas,
        lectura.sin_comision,
        repetidas,
        viejas,
        ultimo,
        config.vs_currency,
        lectura.origen,
    )
    if not nuevas:
        return texto
    return comandos.ConBotones(
        texto, [[("📥 Importar", "/importar si"), ("✖️ Cancelar", "/importar no")]]
    )


def _comando_importar(config: Config, argumento: str) -> str:
    orden = argumento.strip().lower()
    if orden == "no":
        _importaciones.pop(config.telegram_chat_id, None)
        return "Vale, no apunto nada."
    if orden != "si":
        return IMPORTAR_AYUDA
    pendientes = _importaciones.pop(config.telegram_chat_id, None)
    if not pendientes:
        return (
            "No tengo nada pendiente. Mándame primero el CSV de Binance, Kraken "
            "o Coinbase."
        )

    apuntadas = fallidas = 0
    for op in pendientes:
        antes = movimientos.buscar(_con_cambios(config).cartera, op.coin_id)
        try:
            if op.tipo == "compra":
                ahora = movimientos.comprar(antes, op.coin_id, op.cantidad, op.coste)
            else:
                ahora = movimientos.vender(antes, op.coin_id, op.cantidad)
        except movimientos.MovimientoError:
            fallidas += 1
            continue
        database.apuntar_movimiento(
            config.database_path,
            op.coin_id,
            op.tipo,
            op.cantidad,
            op.coste,
            antes,
            ahora,
            op.origen,
            op.comision,
            cuando=op.cuando,
        )
        apuntadas += 1
    origen = pendientes[0].origen
    logger.info("Importadas %d de %s, %d sin apuntar", apuntadas, origen, fallidas)
    return alerts.formatear_importada(apuntadas, fallidas, origen)


IMPORTAR_AYUDA = (
    "📥 <b>Importar de Binance, Kraken o Coinbase</b>\n"
    "1. En Binance: Órdenes → Historial de operaciones → Exportar. "
    "En Kraken: exporta las operaciones (Trades) en CSV; si llega en un .zip, "
    "el que vale es el trades.csv de dentro. En Coinbase: Perfil → Informes → "
    "Generar informe, el de transacciones en CSV\n"
    "2. Mándame aquí el CSV como archivo\n"
    "3. Te digo lo que he leído y, si te cuadra, pulsas Importar"
)


def _quien(config: Config, chat: str) -> Config | None:
    """Tu config si eres tú, la suya si es un invitado y None si no es nadie."""
    if chat == config.telegram_chat_id:
        return config
    if config.invitado or not usuarios.es_chat(chat):
        return None
    try:
        if not database.es_invitado(config.database_path, chat):
            return None
        suya = usuarios.config_de(config, chat)
        # Siempre: si una versión nueva añade columnas, también van a la suya.
        database.init_db(suya.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudo mirar si %s está invitado: %s", chat, e)
        return None
    return suya


def entrar(config: Config, mensaje: dict) -> None:
    """Alguien que no es nadie. Solo le hago caso si trae un código de /invitar."""
    chat = str(mensaje.get("chat", {}).get("id", ""))
    codigo = usuarios.codigo_de_start(mensaje.get("text") or "")
    # Cualquiera puede dar con el bot y escribirle; sin código, ni le contesto.
    if codigo is None or not usuarios.es_chat(chat):
        logger.warning("Mensaje de un chat que no es de nadie (%s), lo ignoro", chat)
        return

    def decir(texto: str) -> None:
        telegram.send_message(config.telegram_token, chat, texto)

    # En un grupo lo que vigilara uno le llegaría a todos los demás.
    if mensaje.get("chat", {}).get("type") != "private":
        decir("Para entrar, escríbeme por privado.")
        return

    ahora = datetime.now(timezone.utc)
    try:
        # Antes que el código: si no cabe, que no se le gaste.
        usuarios.comprobar_hueco(len(database.get_invitados(config.database_path)))
        if not database.canjear_invitacion(config.database_path, codigo, ahora):
            decir("Ese código no vale o ya ha caducado. Pide otro a quien te invitó.")
            return
        nombre = usuarios.nombre(mensaje.get("from") or {})
        database.guardar_invitado(
            config.database_path, usuarios.Invitado(chat, nombre, ahora)
        )
        database.init_db(usuarios.archivo(config, chat))
    except usuarios.UsuarioError as e:
        decir(telegram.escape(str(e)))
        return
    except database.DatabaseError as e:
        logger.error("No se pudo dar de alta a %s: %s", chat, e)
        decir("Algo ha fallado al apuntarte. Prueba en un rato.")
        return

    logger.info("Nuevo invitado: %s (%s)", chat, nombre)
    decir(
        "👋 <b>¡Dentro!</b> Lo que vigiles y tu cartera son solo tuyos: "
        "nadie más los ve.\n\n"
        "Para empezar, dime qué vigilar: /vigilar bitcoin %5\n"
        "Todo lo que sé hacer: /ayuda"
    )
    telegram.send_message(
        config.telegram_token,
        config.telegram_chat_id,
        f"👋 <b>{telegram.escape(nombre or chat)}</b> ha entrado con tu invitación. "
        "Lo ves en /usuarios",
    )


def atender_boton(config: Config, boton: dict) -> None:
    """Un boton de debajo de un aviso. Lleva dentro el comando que hace."""
    mensaje = boton.get("message") or {}
    texto = boton.get("data") or ""
    chat = str(mensaje.get("chat", {}).get("id", ""))
    quien = _quien(config, chat)
    if quien is not None and botones.cambia_el_mensaje(mensaje, texto):
        logger.info("Boton pulsado: %s", texto)
        _refrescar(quien, boton["id"], mensaje, texto)
        return

    # Hay que contestarlo aunque no sea tuyo, o se queda dando vueltas.
    telegram.answer_callback(config.telegram_token, boton.get("id", ""))
    if quien is None:
        logger.warning("Boton de un chat que no es de nadie (%s), lo ignoro", chat)
        return
    config = quien

    # Sin mirar la antigüedad: un aviso de ayer sigue teniendo sus botones.
    logger.info("Boton pulsado: %s", texto)
    with telegram.escribiendo(config.telegram_token, config.telegram_chat_id):
        contestar(config, texto)


def _refrescar(config: Config, boton_id: str, mensaje: dict, texto: str) -> None:
    """El botón se queda cargando hasta el final: así se ve que está en ello."""
    dicho = ""
    try:
        if contestar(config, texto, mensaje):
            # Si no se ha movido nada el mensaje queda igual, y parecería roto.
            dicho = f"Al día a las {datetime.now():%H:%M}"
    finally:
        telegram.answer_callback(config.telegram_token, boton_id, texto=dicho)


def atender_voto(config: Config, voto: dict) -> None:
    """Alguien ha votado en una encuesta de /encuesta."""
    # En un chat privado el chat es el usuario: el voto no trae otro.
    chat = str((voto.get("user") or {}).get("id", ""))
    quien = _quien(config, chat)
    if quien is None:
        logger.warning("Voto de alguien que no es de nadie (%s), lo ignoro", chat)
        return
    opciones = [o for o in voto.get("option_ids") or [] if isinstance(o, int)]
    voto_encuesta(quien, str(voto.get("poll_id", "")), opciones)


def atender_inline(config: Config, consulta: dict) -> None:
    """@tubot btc desde cualquier chat. Solo con lo guardado: Telegram pregunta
    con cada letra y eso, contra CoinGecko, se comería la cuota en un rato."""
    # En privado tu chat y tu usuario son el mismo número.
    de = str((consulta.get("from") or {}).get("id", ""))
    quien = _quien(config, de)
    if quien is None:
        # Sin contestar: a otro ni le sale nada ni le cuesta nada al bot.
        logger.warning("Consulta inline de alguien que no es de nadie (%s)", de)
        return

    config = _con_cambios(quien)
    texto = consulta.get("query") or ""
    cambio = inline.conversion(texto, config.vs_currency)
    # Con "50€ btc" lo de las criptos sueltas no pinta nada.
    ids = [] if cambio else inline.criptos(texto, [w.coin_id for w in config.watchlist])
    ahora = datetime.now(timezone.utc)
    tarjetas = []
    try:
        guardado = database.ultimo_guardado(config.database_path)
        if cambio:
            precios = {
                c: database.get_last_price(config.database_path, c)
                for c in (cambio.coin_id, cambio.hacia)
                if c
            }
            t = inline.tarjeta_conversion(
                cambio, precios, config.vs_currency, guardado, ahora
            )
            tarjetas = [t] if t else []
        for coin_id in ids:
            precio = database.get_last_price(config.database_path, coin_id)
            if not precio:
                continue
            antes = database.get_price_at(config.database_path, coin_id, 24)
            variacion = (precio - antes) / antes * 100 if antes else None
            tarjetas.append(
                inline.tarjeta(
                    coin_id, precio, variacion, config.vs_currency, guardado, ahora
                )
            )
    except database.DatabaseError as e:
        logger.error("Error de la base de datos en una consulta inline: %s", e)
        return

    telegram.answer_inline(
        config.telegram_token, consulta.get("id", ""), tarjetas, inline.CACHE
    )


def _cambiar(config: Config, mensaje: dict, respuesta: Respuesta) -> bool:
    """Pone la respuesta en un mensaje que ya está en el chat. False si no puede."""
    numero = mensaje.get("message_id")
    # Sin botones suele ser un fallo de CoinGecko: que no tape lo que había.
    if numero is None or not getattr(respuesta, "botones", None):
        return False
    token, chat = config.telegram_token, config.telegram_chat_id
    if isinstance(respuesta, comandos.Foto):
        # Telegram no deja convertir un mensaje de texto en una foto ni al revés.
        return bool(mensaje.get("photo")) and telegram.editar_foto(
            token, chat, numero, respuesta.png, respuesta.pie, respuesta.botones
        )
    if "text" not in mensaje or len(respuesta.texto) > telegram.MAX_LENGTH:
        return False
    error = telegram.editar_mensaje(
        token, chat, numero, respuesta.texto, respuesta.botones
    )
    return error is None


def contestar(config: Config, texto: str, mensaje: dict | None = None) -> bool:
    """Hace el comando y manda la respuesta, con imagen si la lleva.

    Con mensaje, la pone en ese en vez de mandar otro, y devuelve True si ha podido.
    """
    orden = comandos.interpretar(texto)

    try:
        suyo = None
        if orden and orden[0] not in COMANDOS:
            suyo = _atajo_de(config, orden[0])
        if suyo:
            for comando in suyo.comandos:
                contestar(config, comando)
            return False
        if orden and config.invitado and orden[0] in usuarios.SOLO_DUEÑO:
            respuesta = usuarios.SOLO_TUYO
        else:
            respuesta = responder(config, *orden) if orden else comandos.NO_ENTIENDO
    except database.DatabaseError as e:
        logger.error("Error de la base de datos contestando '%s': %s", texto, e)
        respuesta = "⚠️ Algo ha fallado con la base de datos. Mira el log."

    if mensaje and _cambiar(config, mensaje, respuesta):
        return True

    if isinstance(respuesta, comandos.Foto):
        if telegram.send_photo(
            config.telegram_token,
            config.telegram_chat_id,
            respuesta.png,
            respuesta.pie,
            botones=respuesta.botones,
        ):
            return False
        if respuesta.botones:
            respuesta = comandos.ConBotones(respuesta.texto, respuesta.botones)
        else:
            respuesta = respuesta.texto

    if isinstance(respuesta, comandos.Archivo):
        if telegram.send_document(
            config.telegram_token,
            config.telegram_chat_id,
            respuesta.contenido,
            respuesta.nombre,
            respuesta.pie,
        ):
            return False
        respuesta = respuesta.texto

    teclado = None
    if isinstance(respuesta, comandos.ConBotones):
        respuesta, teclado = respuesta.texto, respuesta.botones

    telegram.send_message(
        config.telegram_token, config.telegram_chat_id, respuesta, botones=teclado
    )
    return False


def responder(config: Config, nombre: str, argumento: str) -> Respuesta:
    """El texto con el que se contesta a cada comando."""
    hacer = COMANDOS.get(nombre)
    if hacer is None:
        return comandos.no_entiendo(nombre, argumento)
    return hacer(config, argumento)


def _con_cartera(hacer: Callable[[Config, str], Respuesta]):
    """Los que no tienen sentido sin cartera; mira antes si has cambiado algo."""

    def con_cartera(config: Config, argumento: str) -> Respuesta:
        config = _con_cambios(config)
        if not config.cartera:
            return SIN_CARTERA
        return hacer(config, argumento)

    return con_cartera


def _comando_escalera(config: Config, argumento: str) -> Respuesta:
    # La de compra no pide cartera: puede ser justo para empezar a tenerla.
    if escalera.es_compra(argumento):
        return _escalera_compra(_con_cambios(config), argumento)
    return _con_cartera(_escalera)(config, argumento)


def _comando_mute(config: Config, argumento: str) -> Respuesta:
    if not argumento:
        # A secas, si ya estaba callado, mejor decirlo que alargarlo sin querer.
        estaba = database.silenciado_hasta(config.database_path)
        calladas = database.criptos_calladas(config.database_path)
        umbral = database.silencio_salvo(config.database_path) if estaba else None
        return comandos.ConBotones(
            callar.a_secas(estaba, calladas, umbral),
            botones.para_mute(ya_callado=bool(estaba or calladas)),
        )
    try:
        argumento, umbral = salvo.interpretar(argumento)
        cripto, minutos = callar.interpretar(argumento, datetime.now().astimezone())
    except ConfigError as e:
        return str(e)
    if cripto and umbral is not None:
        # Con una sola callada no tiene sentido: si te importa lo gordo, no la calles.
        return "Lo de salvo va con el /mute de todas, como /mute 7d salvo 10%"
    hasta = datetime.now(timezone.utc) + timedelta(minutes=minutos)
    if cripto:
        database.callar_cripto(config.database_path, cripto, hasta)
        return (
            f"🔕 No te aviso de <b>{telegram.escape(cripto)}</b> hasta las "
            f"{hasta.astimezone():%H:%M del %d/%m} "
            f"({salud.cuanto(timedelta(minutes=minutos))}). "
            f"Las demás siguen avisando. Para deshacerlo, /unmute {cripto}"
        )
    database.silenciar_hasta(config.database_path, hasta, umbral)
    excepto = ""
    if umbral is not None:
        pct = f"{umbral:g}".replace(".", ",")
        excepto = (
            f" Solo te escribo si alguna de las que vigilo se mueve más de un "
            f"{pct}% en 24 h."
        )
    return comandos.ConBotones(
        f"🔕 Callado hasta las {hasta.astimezone():%H:%M del %d/%m} "
        f"({salud.cuanto(timedelta(minutes=minutos))}).{excepto}",
        botones.deshacer_mute(),
    )


def _comando_unmute(config: Config, argumento: str) -> Respuesta:
    if argumento:
        cripto = simbolos.a_id(argumento)
        if cripto not in database.criptos_calladas(config.database_path):
            return f"No tenía callada <b>{telegram.escape(cripto)}</b>."
        database.callar_cripto(config.database_path, cripto, None)
        return f"🔔 Vuelvo a avisar de <b>{telegram.escape(cripto)}</b>."

    estaba = database.silenciado_hasta(config.database_path)
    calladas = database.criptos_calladas(config.database_path)
    database.silenciar_hasta(config.database_path, None)
    database.descallar_todas(config.database_path)
    if not estaba and not calladas:
        return "No estaba callado."
    desde = database.acabar_silencio(config.database_path) if estaba else None
    if desde is None:
        return "🔔 Vuelvo a avisar."
    return "🔔 Vuelvo a avisar.\n\n" + _lo_perdido(config, desde)


def _comando_semana(config: Config, argumento: str) -> Respuesta:
    # De una sola es lo mismo que su histórico de 7 días: no lo duplico.
    if len(argumento.split()) > 1:
        return "De una en una. Por ejemplo: /semana bitcoin"
    if argumento:
        return _historico(config, f"{argumento} 7d")
    return _semana(config)


def _comando_consultas(config: Config, argumento: str) -> Respuesta:
    apuntar_consultas(config)
    ahora = datetime.now(timezone.utc)
    total = database.get_consultas(config.database_path, cuota.mes(ahora))
    return cuota.mensaje_estado(total, ahora)


def _comando_invitar(config: Config, argumento: str) -> Respuesta:
    try:
        usuarios.comprobar_hueco(len(database.get_invitados(config.database_path)))
    except usuarios.UsuarioError:
        return (
            f"Ya tienes {usuarios.MAX_INVITADOS} invitados, que es lo máximo. "
            "Quita a alguien con /usuarios"
        )
    codigo = usuarios.codigo()
    database.guardar_invitacion(
        config.database_path,
        codigo,
        usuarios.caducidad(datetime.now(timezone.utc)),
    )
    bot = telegram.nombre_bot(config.telegram_token)
    if bot:
        como = (
            "🎟 Pásale este enlace a quien quieras invitar. Al abrirlo, que le dé a "
            f"Iniciar:\n\n{usuarios.enlace(bot, codigo)}\n\n"
            "Si no le va, que me escriba esto por privado:\n"
        )
    else:
        como = (
            "🎟 Pásale esto a quien quieras invitar, que me lo escriba por privado:\n\n"
        )
    return (
        f"{como}<code>/start {codigo}</code>\n\n"
        "<i>Vale una vez y caduca en 24 h. Tendrá su propia cartera y sus avisos, "
        "y no verá nada tuyo.</i>"
    )


def _comando_usuarios(config: Config, argumento: str) -> Respuesta:
    invitados = database.get_invitados(config.database_path)
    if not invitados:
        return "No has invitado a nadie. Para hacerlo, /invitar"
    lineas = [f"👥 <b>Tus invitados</b> ({len(invitados)}/{usuarios.MAX_INVITADOS})"]
    for i in invitados:
        nombre = telegram.escape(i.nombre or i.chat_id)
        lineas.append(f"• {nombre} <i>desde el {i.alta.astimezone():%d/%m/%Y}</i>")
    teclado = [
        [(f"✖ {i.nombre or i.chat_id}", f"/expulsar {i.chat_id}")] for i in invitados
    ]
    return comandos.ConBotones("\n".join(lineas), teclado)


def _comando_expulsar(config: Config, argumento: str) -> Respuesta:
    chat = argumento.strip()
    if not usuarios.es_chat(chat):
        return "¿A quién? Pulsa su ✖ en /usuarios"
    if not database.quitar_invitado(config.database_path, chat):
        return "No tengo a nadie invitado con ese número."
    telegram.send_message(
        config.telegram_token, chat, "Ya no puedes usar este bot. ¡Gracias por pasarte!"
    )
    # No lo borro: si lo vuelves a invitar, recupera sus cosas.
    return (
        "Fuera. Ya no le contesto ni le aviso de nada. Sus datos siguen en "
        f"<code>{telegram.escape(usuarios.archivo(config, chat))}</code> por si "
        "vuelve; si no, bórralo."
    )


def _comando_bot(config: Config, argumento: str) -> Respuesta:
    if _pulso is None:
        return "Esto solo lo sé con el bot vigilando (--loop)."
    apuntar_consultas(config)
    ahora = datetime.now(timezone.utc)
    return salud.mensaje_bot(
        _pulso,
        ahora,
        len(_con_cambios(config).watchlist),
        len(database.get_puntuales(config.database_path, config.vs_currency)),
        _silenciado(config),
        database.get_consultas(config.database_path, cuota.mes(ahora)),
        database.guardados(config.database_path),
    )


def _comando_copia(config: Config, argumento: str) -> Respuesta:
    actual = _con_cambios(config)
    return alerts.formatear_copia(
        copia.lineas(actual.watchlist, actual.cartera, actual.resumen_diario)
    )


def _comando_buscar(config: Config, argumento: str) -> Respuesta:
    if not argumento:
        return "¿Qué busco? Por ejemplo: /buscar btc"
    try:
        resultados = coingecko.buscar(argumento)
    except coingecko.CoinGeckoError as e:
        return f"No he podido buscar ahora mismo: {telegram.escape(str(e))}"
    if not resultados:
        return alerts.formatear_busqueda(argumento, resultados)
    return alerts.con_fuente(alerts.formatear_busqueda(argumento, resultados))


# Cada comando de Telegram y lo que hace. Las lambdas buscan la función al
# llamarla, así los tests pueden cambiarlas con monkeypatch.
COMANDOS: dict[str, Callable[[Config, str], Respuesta]] = {
    "ayuda": lambda c, a: comandos.ayuda(
        a, usuarios.SOLO_DUEÑO if c.invitado else frozenset()
    ),
    "status": _comando_status,
    "resumen": _comando_resumen,
    "mute": _comando_mute,
    "unmute": _comando_unmute,
    "horario": lambda c, a: _horario(c, a),
    "dormir": lambda c, a: _dormir(c, a),
    "envivo": lambda c, a: _envivo(c, a),
    "semana": _comando_semana,
    "resumenia": lambda c, a: _resumenia(c),
    "panel": lambda c, a: _panel(c),
    "enlace": lambda c, a: _enlace(c),
    "cartera": _con_cartera(lambda c, a: _cartera(c, a)),
    "tarjeta": lambda c, a: _tarjeta(c, a),
    "reparto": _con_cartera(lambda c, a: _reparto(c)),
    "riesgo": _con_cartera(lambda c, a: _riesgo(c)),
    "escenario": _con_cartera(lambda c, a: _escenario(c, a)),
    "contribucion": _con_cartera(lambda c, a: _contribucion(c, a)),
    "sin": _con_cartera(lambda c, a: _sin(c, a)),
    "rebalanceo": _con_cartera(lambda c, a: _rebalanceo(c, a)),
    "ideal": _con_cartera(lambda c, a: _ideal(c, a)),
    "aportar": lambda c, a: _aportar(c, a),
    "compra": lambda c, a: _comprar(c, a),
    "importar": _comando_importar,
    "venta": lambda c, a: _vender(c, a),
    "recompensa": lambda c, a: _recompensa(c, a),
    "traspaso": lambda c, a: _traspaso(c, a),
    "corregir": lambda c, a: _corregir(c, a),
    "borrar": lambda c, a: _borrar(c, a),
    "movimientos": lambda c, a: _movimientos(c, a),
    "primera": lambda c, a: _primera(c, a),
    "historia": lambda c, a: _historia(c),
    "pelotazo": lambda c, a: _pelotazo(c),
    "apodo": lambda c, a: _apodo(c),
    "ganancias": lambda c, a: _ganancias(c),
    "ventas": lambda c, a: _ventas(c, a),
    "poranos": lambda c, a: _poranos(c),
    "kelly": lambda c, a: _kelly(c),
    "arrepentido": lambda c, a: _arrepentido(c),
    "impuestos": lambda c, a: _impuestos(c, a),
    "informe": lambda c, a: _informe(c, a),
    "binance": lambda c, a: _binance(c, a),
    "sivendo": lambda c, a: _sivendo(c, a),
    "neto": _con_cartera(lambda c, a: _neto(c, a)),
    "lotes": lambda c, a: _lotes(c, a),
    "permuta": lambda c, a: _permuta(c, a),
    "compensar": lambda c, a: _compensar(c),
    "modelo721": lambda c, a: _modelo721(c),
    "deshacer": lambda c, a: _deshacer(c, a),
    "historico": lambda c, a: _historico(c, a),
    "alerta": lambda c, a: _crear_alerta(c, a),
    "recordar": lambda c, a: _recordar(c, a),
    "cada": lambda c, a: _cada(c, a),
    "atajo": lambda c, a: _atajo(c, a),
    "imagenes": lambda c, a: _imagenes(c, a),
    "avisos": lambda c, a: _avisos(c, a),
    "rezagada": lambda c, a: _rezagada(c, a),
    "juntas": lambda c, a: _juntas(c, a),
    "luego": lambda c, a: _luego(c, a),
    "pienso": lambda c, a: _pienso(c, a),
    "tesis": lambda c, a: _tesis(c, a),
    "prediccion": lambda c, a: _prediccion(c, a),
    "liga": lambda c, a: _liga(c, a),
    "encuesta": lambda c, a: _encuesta(c, a),
    "fantasma": lambda c, a: _fantasma(c, a),
    "emocion": lambda c, a: _emocion(c, a),
    "emociones": lambda c, a: _emociones(c),
    "tormenta": lambda c, a: _calma(c, a),
    "herencia": lambda c, a: _herencia(c, a),
    "escalera": _comando_escalera,
    "stop": _con_cartera(lambda c, a: _stop(c, a)),
    "vigilar": _comando_vigilar,
    "dejar": lambda c, a: _dejar(c, simbolos.varias(a)),
    "alertas": lambda c, a: _alertas(c, a),
    "quitar": _comando_quitar,
    "mover": lambda c, a: _mover(c, a),
    "nota": lambda c, a: _nota(c, a),
    "alargar": lambda c, a: _alargar(c, a),
    "pausar": lambda c, a: _pausar(c, a, True),
    "reanudar": lambda c, a: _pausar(c, a, False),
    "consultas": _comando_consultas,
    "invitar": _comando_invitar,
    "usuarios": _comando_usuarios,
    "expulsar": _comando_expulsar,
    "bot": _comando_bot,
    "precio": lambda c, a: _precio(c, a),
    "convertir": lambda c, a: _convertir(c, a),
    "exportar": lambda c, a: _exportar(c, a),
    "si": lambda c, a: _si(c, a),
    "dca": lambda c, a: _dca(c, a),
    "objetivo": lambda c, a: _objetivo(c, a),
    "municion": _con_cartera(lambda c, a: _municion(c, a)),
    "volver": _con_cartera(lambda c, a: _volver(c, a)),
    "promediar": lambda c, a: _promediar(c, a),
    "posicion": lambda c, a: _posicion(c, a),
    "liquidacion": lambda c, a: _liquidacion(c, a),
    "plan": lambda c, a: _plan(c, a),
    "retirar": _con_cartera(lambda c, a: _retirar(c, a)),
    "apy": lambda c, a: _apy(c, a),
    "limite": lambda c, a: _limite(c, a),
    "meta": lambda c, a: _meta(c, a),
    "mes": lambda c, a: _mes(c),
    "anual": lambda c, a: _anual(c, a),
    "hodl": lambda c, a: _hodl(c),
    "record": lambda c, a: _record(c),
    "vsbtc": lambda c, a: _vsbtc(c),
    "vsbolsa": lambda c, a: _vsbolsa(c, a),
    "comisiones": lambda c, a: _comisiones(c, a),
    "deposito": lambda c, a: _deposito(c, a),
    "compras": lambda c, a: _compras(c, a),
    "revisar": lambda c, a: _revisar(c, a),
    "timing": lambda c, a: _timing(c, a),
    "habito": lambda c, a: _habito(c, a),
    "constancia": lambda c, a: _constancia(c, a),
    "calendario": lambda c, a: _calendario(c, a),
    "rentabilidad": lambda c, a: _rentabilidad(c),
    "ath": lambda c, a: _ath(c, a),
    "tendencias": lambda c, a: _tendencias(c, a),
    "dominancia": lambda c, a: _dominancia(c, a),
    "puesto": lambda c, a: _puesto(c, a),
    "mercado": lambda c, a: _mercado(c),
    "top": lambda c, a: _top(c, a),
    "altseason": lambda c, a: _altseason(c, a),
    "mapa": lambda c, a: _mapa(c),
    "sectores": lambda c, a: _sectores(c),
    "aleatoria": lambda c, a: _aleatoria(c),
    "glosario": lambda c, a: alerts.formatear_glosario(a),
    "frase": lambda c, a: alerts.formatear_frase(frase.elegir()),
    "consejo": lambda c, a: alerts.formatear_consejo(consejo.elegir()),
    "excusa": lambda c, a: alerts.formatear_excusa(excusa.elegir()),
    "refran": lambda c, a: alerts.formatear_refran(refran.elegir()),
    "horoscopo": _comando_horoscopo,
    "galleta": lambda c, a: alerts.formatear_galleta(galleta.abrir(date.today())),
    "tarot": lambda c, a: alerts.formatear_tarot(tarot.sacar()),
    "bola": _comando_bola,
    "version": lambda c, a: alerts.formatear_version(version.leer()),
    "chiste": lambda c, a: alerts.formatear_chiste(chiste.elegir()),
    "dato": lambda c, a: alerts.formatear_dato(dato.elegir()),
    # Lee la cripto igual que /caraocruz, así que uso su misma función.
    "dado": lambda c, a: alerts.formatear_dado(dado.tirar(), caraocruz.interpretar(a)),
    "caraocruz": lambda c, a: alerts.formatear_caraocruz(
        caraocruz.lanzar(), caraocruz.interpretar(a)
    ),
    "adivina": lambda c, a: _adivina(c, a),
    "quiz": _comando_quiz,
    "ppt": _comando_ppt,
    "ultimo": lambda c, a: _ultimo(c),
    "miedo": lambda c, a: _miedo(c, a),
    "sesgo": lambda c, a: _sesgo(c),
    "direccion": lambda c, a: _direccion(c, a),
    "estacional": lambda c, a: _estacional(c, a),
    "mayer": lambda c, a: _mayer(c, a),
    "arcoiris": lambda c, a: _arcoiris(c, a),
    "suelo": lambda c, a: _suelo(c, a),
    "picycle": lambda c, a: _picycle(c, a),
    "ahr999": lambda c, a: _ahr999(c, a),
    "ciclo": lambda c, a: _ciclo(c, a),
    "paciencia": lambda c, a: _paciencia(c, a),
    "cme": lambda c, a: _cme(c, a),
    "dvol": lambda c, a: _dvol(c, a),
    "maxpain": lambda c, a: _maxpain(c, a),
    "funding": lambda c, a: _funding(c, a),
    "oi": lambda c, a: _oi(c, a),
    "longshort": lambda c, a: _longshort(c, a),
    "profundidad": lambda c, a: _profundidad(c, a),
    "premium": lambda c, a: _premium(c, a),
    "kimchi": lambda c, a: _kimchi(c, a),
    "spread": lambda c, a: _spread(c, a),
    "comisionred": lambda c, a: _comisionred(c, a),
    "dificultad": lambda c, a: _dificultad(c),
    "hashribbons": lambda c, a: _hashribbons(c),
    "gwei": lambda c, a: _gwei(c, a),
    "mvrv": lambda c, a: _mvrv(c),
    "lightning": lambda c, a: _lightning(c),
    "comparar": lambda c, a: _comparar(c, a),
    "quieta": lambda c, a: _quieta(c),
    "volatilidad": lambda c, a: _volatilidad(c, a),
    "normal": lambda c, a: _normal(c, a),
    "asimetria": lambda c, a: _asimetria(c, a),
    "ruido": lambda c, a: _ruido(c, a),
    "voto": lambda c, a: _voto(c, a),
    "soporte": lambda c, a: _soporte(c, a),
    "pivotes": lambda c, a: _pivotes(c, a),
    "rango": lambda c, a: _rango(c, a),
    "racha": lambda c, a: _racha(c, a),
    "caida": lambda c, a: _caida(c, a),
    "caidas": lambda c, a: _caidas(c, a),
    "backtest": lambda c, a: _backtest(c, a),
    "sube": lambda c, a: _sube(c, a),
    "verdes": lambda c, a: _verdes(c, a),
    "extremo": lambda c, a: _extremo(c, a),
    "diames": lambda c, a: _diames(c, a),
    "diasemana": lambda c, a: _diasemana(c, a),
    "finde": lambda c, a: _finde(c, a),
    "horas": lambda c, a: _horas(c, a),
    "ratio": lambda c, a: _ratio(c, a),
    "hoy": lambda c, a: _hoy(c, a),
    "equilibrio": lambda c, a: _equilibrio(c),
    "doble": lambda c, a: _doble(c),
    "gratis": lambda c, a: _gratis(c, a),
    "mitad": lambda c, a: _mitad(c),
    "sharpe": lambda c, a: _sharpe(c, a),
    "calmar": lambda c, a: _calmar(c, a),
    "omega": lambda c, a: _omega(c, a),
    "alfa": lambda c, a: _alfa(c, a),
    "futuro": lambda c, a: _futuro(c, a),
    "inflacion": lambda c, a: _inflacion(c),
    "fibonacci": lambda c, a: _fibonacci(c, a),
    "macd": lambda c, a: _macd(c, a),
    "estocastico": lambda c, a: _estocastico(c, a),
    "atr": lambda c, a: _atr(c, a),
    "adx": lambda c, a: _adx(c, a),
    "supertrend": lambda c, a: _supertrend(c, a),
    "obv": lambda c, a: _obv(c, a),
    "mfi": lambda c, a: _mfi(c, a),
    "ulcer": lambda c, a: _ulcer(c, a),
    "roc": lambda c, a: _roc(c, a),
    "vortex": lambda c, a: _vortex(c, a),
    "chaikin": lambda c, a: _chaikin(c, a),
    "acumulacion": lambda c, a: _acumulacion(c, a),
    "lateral": lambda c, a: _lateral(c, a),
    "elder": lambda c, a: _elder(c, a),
    "trix": lambda c, a: _trix(c, a),
    "tsi": lambda c, a: _tsi(c, a),
    "ppo": lambda c, a: _ppo(c, a),
    "awesome": lambda c, a: _awesome(c, a),
    "regresion": lambda c, a: _regresion(c, a),
    "dpo": lambda c, a: _dpo(c, a),
    "stochrsi": lambda c, a: _stochrsi(c, a),
    "kama": lambda c, a: _kama(c, a),
    "zigzag": lambda c, a: _zigzag(c, a),
    "coppock": lambda c, a: _coppock(c, a),
    "fisher": lambda c, a: _fisher(c, a),
    "klinger": lambda c, a: _klinger(c, a),
    "mcginley": lambda c, a: _mcginley(c, a),
    "qstick": lambda c, a: _qstick(c, a),
    "stc": lambda c, a: _stc(c, a),
    "pvt": lambda c, a: _pvt(c, a),
    "eom": lambda c, a: _eom(c, a),
    "rvi": lambda c, a: _rvi(c, a),
    "tema": lambda c, a: _tema(c, a),
    "zlema": lambda c, a: _zlema(c, a),
    "guppy": lambda c, a: _guppy(c, a),
    "acelerador": lambda c, a: _acelerador(c, a),
    "bop": lambda c, a: _bop(c, a),
    "vidya": lambda c, a: _vidya(c, a),
    "t3": lambda c, a: _t3(c, a),
    "rwi": lambda c, a: _rwi(c, a),
    "sobres": lambda c, a: _sobres(c, a),
    "vhf": lambda c, a: _vhf(c, a),
    "cog": lambda c, a: _cog(c, a),
    "td": lambda c, a: _td(c, a),
    "blau": lambda c, a: _smi(c, a),
    "alma": lambda c, a: _alma(c, a),
    "frama": lambda c, a: _frama(c, a),
    "pgo": lambda c, a: _pgo(c, a),
    "vwma": lambda c, a: _vwma(c, a),
    "ift": lambda c, a: _ift(c, a),
    "ravi": lambda c, a: _ravi(c, a),
    "disparidad": lambda c, a: _disparidad(c, a),
    "wavetrend": lambda c, a: _wavetrend(c, a),
    "qqe": lambda c, a: _qqe(c, a),
    "demarker": lambda c, a: _demarker(c, a),
    "kdj": lambda c, a: _kdj(c, a),
    "pfe": lambda c, a: _pfe(c, a),
    "pvo": lambda c, a: _pvo(c, a),
    "rmi": lambda c, a: _rmi(c, a),
    "laguerre": lambda c, a: _laguerre(c, a),
    "nvi": lambda c, a: _nvi(c, a),
    "pmo": lambda c, a: _pmo(c, a),
    "fractales": lambda c, a: _fractales(c, a),
    "connors": lambda c, a: _connors(c, a),
    "alligator": lambda c, a: _alligator(c, a),
    "chandelier": lambda c, a: _chandelier(c, a),
    "impulso": lambda c, a: _impulso(c, a),
    "ultimate": lambda c, a: _ultimate(c, a),
    "fuerza": lambda c, a: _fuerza(c, a),
    "masa": lambda c, a: _masa(c, a),
    "hull": lambda c, a: _hull(c, a),
    "kst": lambda c, a: _kst(c, a),
    "chande": lambda c, a: _chande(c, a),
    "vwap": lambda c, a: _vwap(c, a),
    "hurst": lambda c, a: _hurst(c, a),
    "donchian": lambda c, a: _donchian(c, a),
    "aroon": lambda c, a: _aroon(c, a),
    "ichimoku": lambda c, a: _ichimoku(c, a),
    "cci": lambda c, a: _cci(c, a),
    "williams": lambda c, a: _williams(c, a),
    "sar": lambda c, a: _sar(c, a),
    "keltner": lambda c, a: _keltner(c, a),
    "bollinger": lambda c, a: _bollinger(c, a),
    "rsi": lambda c, a: _rsi(c, a),
    "divergencia": lambda c, a: _divergencia(c, a),
    "patron": lambda c, a: _patron(c, a),
    "semaforo": lambda c, a: _semaforo(c, a),
    "rellenar": lambda c, a: _rellenar(c, a),
    "backup": lambda c, a: _backup(c),
    "restaurar": lambda c, a: _restaurar(c, a),
    "cuando": lambda c, a: _cuando(c, a),
    "encima": lambda c, a: _encima(c, a),
    "zonas": lambda c, a: _zonas(c, a),
    "probabilidad": lambda c, a: _probabilidad(c, a),
    "redondo": lambda c, a: _redondo(c, a),
    "dia": lambda c, a: _dia(c, a),
    "correlacion": lambda c, a: _correlacion(c, a),
    "beta": lambda c, a: _beta(c, a),
    "halving": lambda c, a: alerts.formatear_halving(halving.calcular(date.today())),
    "cumple": lambda c, a: alerts.formatear_cumple(cumple.Cumple(date.today())),
    "whitepaper": lambda c, a: alerts.formatear_whitepaper(
        whitepaper.Whitepaper(date.today())
    ),
    "merge": lambda c, a: alerts.formatear_merge(merge.Merge(date.today())),
    "ethereum": lambda c, a: alerts.formatear_ethereum(ethereum.Ethereum(date.today())),
    "adios": lambda c, a: alerts.formatear_adios(adios.Adios(date.today())),
    "ajustes": lambda c, a: ajustes.mensaje(_con_cambios(c)),
    "copia": _comando_copia,
    "media": lambda c, a: _media(c, a),
    "mejoresdias": lambda c, a: _mejoresdias(c, a),
    "despues": lambda c, a: _despues(c, a),
    "buscar": _comando_buscar,
    **comparaciones.COMANDOS,
}


def _horario(config: Config, argumento: str) -> str:
    if not argumento:
        hora = _con_cambios(config).resumen_diario
        if hora is None:
            return "Ahora no te mando resumen. Para ponerlo: /horario 9:00"
        return (
            f"☀️ Te mando el resumen cada día a las <b>{hora:%H:%M}</b>.\n"
            "Para cambiarla: /horario 8:30. Para quitarlo: /horario no"
        )

    try:
        hora = diario.leer_hora(argumento)
    except ConfigError as e:
        return telegram.escape(str(e))
    database.guardar_hora_resumen(config.database_path, hora)
    if hora is None:
        return "🔕 Ya no te mando el resumen del día. Para volver: /horario 9:00"
    return f"☀️ Hecho, te mando el resumen cada día a las <b>{hora:%H:%M}</b>."


def _dormir(config: Config, argumento: str) -> str:
    es_finde, argumento = diario.separar_finde(argumento)
    if es_finde:
        return _dormir_finde(config, argumento)
    actual = _con_cambios(config)
    if not argumento:
        return "\n".join([_horas_de_dormir(actual), "", _horas_de_finde(actual)])

    try:
        tramo = diario.leer_dormir(argumento)
    except ConfigError as e:
        return telegram.escape(str(e))
    database.guardar_dormir(config.database_path, tramo)
    if tramo is None:
        texto = "🔔 Hecho, los avisos suenan siempre. Para volver: /dormir 23-8"
    else:
        texto = (
            f"🌙 Hecho: de {tramo[0]:%H:%M} a {tramo[1]:%H:%M} te llegan sin sonar. "
            "No te pierdes ninguno, solo no te despiertan."
        )
    # Si no, parecería que esto cambia también los sábados.
    if actual.finde_aparte:
        texto += "\n" + _horas_de_finde(actual)
    return texto


def _horas_de_dormir(config: Config) -> str:
    if config.horas_tranquilas is None:
        return "🔔 Ahora los avisos suenan siempre. Para que no: /dormir 23-8"
    inicio, fin = config.horas_tranquilas
    return (
        f"🌙 De {inicio:%H:%M} a {fin:%H:%M} los avisos llegan sin sonar.\n"
        "Para cambiarlo: /dormir 0-7. Para que suenen siempre: /dormir no"
    )


def _horas_de_finde(config: Config) -> str:
    if not config.finde_aparte:
        return "🛌 Los findes, igual. Para otro horario: /dormir findes 0-11"
    if config.horas_finde is None:
        return "🛌 Los findes suenan siempre. Para quitarlo: /dormir findes igual"
    inicio, fin = config.horas_finde
    return (
        f"🛌 Los findes, de {inicio:%H:%M} a {fin:%H:%M}. "
        "Para quitarlo: /dormir findes igual"
    )


def _dormir_finde(config: Config, argumento: str) -> str:
    if not argumento:
        return _horas_de_finde(_con_cambios(config))
    if argumento.lower() in diario.IGUAL:
        database.finde_igual(config.database_path)
        return "Hecho, los findes van como los demás días. Míralo en /dormir"
    try:
        tramo = diario.leer_dormir(argumento)
    except ConfigError as e:
        return telegram.escape(str(e))
    database.guardar_dormir(config.database_path, tramo, database.HORAS_FINDE)
    if tramo is None:
        return "🔔 Hecho, los findes suenan siempre. Los demás días no cambian."
    return (
        f"🛌 Hecho: los sábados y domingos, de {tramo[0]:%H:%M} a {tramo[1]:%H:%M} "
        "sin sonar. La noche del viernes ya cuenta como finde y la del domingo no."
    )


def _imagenes(config: Config, argumento: str) -> Respuesta:
    quiere = argumento.strip().lower()
    if not quiere:
        oscuras = database.imagenes_oscuras(config.database_path)
        como = "en oscuro" if oscuras else "en claro"
        return comandos.ConBotones(
            f"🖼️ Las gráficas te llegan <b>{como}</b>. ¿Cómo las quieres?",
            [[("☀️ En claro", "/imagenes claro"), ("🌙 En oscuro", "/imagenes oscuro")]],
        )
    if quiere not in IMAGENES:
        return "Dime cómo las quieres: /imagenes oscuro o /imagenes claro"
    oscuras = IMAGENES[quiere]
    database.guardar_imagenes_oscuras(config.database_path, oscuras)
    if oscuras:
        return "🌙 Hecho, las gráficas te llegan en oscuro. Pruébalo con /historico"
    return "☀️ Hecho, las gráficas te llegan en claro. Pruébalo con /historico"


def _avisos(config: Config, argumento: str) -> Respuesta:
    actual = _con_cambios(config)
    try:
        pedido = interruptores.interpretar(argumento)
        if pedido and pedido[1]:
            interruptores.comprobar(actual, pedido[0])
    except interruptores.AvisoError as e:
        return telegram.escape(str(e))
    if pedido:
        cambios = interruptores.de_texto(
            database.avisos_cambiados(config.database_path)
        )
        cambios[pedido[0]] = pedido[1]
        database.guardar_avisos_cambiados(
            config.database_path, interruptores.a_texto(cambios)
        )
        actual = _con_cambios(config)
    puestos = {
        clave: (a.nombre, interruptores.encendido(actual, clave))
        for clave, a in interruptores.AVISOS.items()
    }
    return comandos.ConBotones(
        ajustes.mensaje_avisos(actual), botones.para_interruptores(puestos)
    )


def _cada(config: Config, argumento: str) -> str:
    lista = database.get_programados(config.database_path)
    if not argumento:
        return alerts.formatear_programados(lista)
    try:
        numero = cada.para_quitar(argumento)
        if numero is None:
            dia, hora, comando = cada.interpretar(argumento)
    except cada.CadaError as e:
        return telegram.escape(str(e))

    if numero is not None:
        if database.quitar_programado(config.database_path, numero):
            return f"Hecho, quitado el {numero}."
        return "No tienes ninguno con ese número. Mira /cada"

    nombre, _ = comandos.interpretar(comando)
    if nombre not in COMANDOS and _atajo_de(config, nombre) is None:
        return f"No conozco {telegram.escape(comando.split()[0])}. Mira /ayuda"
    if len(lista) >= cada.MAXIMO:
        return f"Ya tienes {cada.MAXIMO}, quita alguno antes: /cada"

    numero = max((p.numero for p in lista), default=0) + 1
    p = cada.Programado(numero, dia, hora, comando)
    database.guardar_programado(config.database_path, p)
    logger.info("Programado %d: %s %s", numero, p.cuando, comando)
    return (
        f"⏰ Hecho: {p.cuando} te mando {telegram.escape(comando)}.\n"
        f"Para quitarlo: /cada quitar {numero}"
    )


def _atajo(config: Config, argumento: str) -> Respuesta:
    lista = atajos.de_texto(database.atajos(config.database_path))
    if not argumento:
        texto = alerts.formatear_atajos(lista)
        return (
            comandos.ConBotones(texto, botones.para_atajos(lista)) if lista else texto
        )

    quitar = atajos.para_quitar(argumento)
    if quitar is not None:
        quedan = [a for a in lista if a.nombre != quitar]
        if len(quedan) == len(lista):
            return f"No tienes ningún atajo /{telegram.escape(quitar)}. Mira /atajo"
        database.guardar_atajos(config.database_path, atajos.a_texto(quedan))
        return f"Hecho, quitado /{telegram.escape(quitar)}."

    try:
        nuevo = atajos.interpretar(argumento)
    except atajos.AtajoError as e:
        return telegram.escape(str(e))
    if nuevo.nombre in COMANDOS or nuevo.nombre in comandos.ALIAS:
        return f"/{nuevo.nombre} ya es un comando mío. Ponle otro nombre."
    for comando in nuevo.comandos:
        # Un atajo dentro de otro tampoco: podrían llamarse entre ellos sin parar.
        nombre, _ = comandos.interpretar(comando)
        if nombre not in COMANDOS:
            return f"No conozco {telegram.escape(comando.split()[0])}. Mira /ayuda"
    todos = atajos.con(lista, nuevo)
    if len(todos) > atajos.MAXIMO:
        return f"Ya tienes {atajos.MAXIMO}, quita alguno antes: /atajo"
    database.guardar_atajos(config.database_path, atajos.a_texto(todos))
    return (
        f"⚡ Hecho: con /{nuevo.nombre} te mando "
        f"{telegram.escape(' y '.join(nuevo.comandos))}.\n"
        f"Para quitarlo: /atajo quitar {nuevo.nombre}"
    )


def _atajo_de(config: Config, nombre: str) -> atajos.Atajo | None:
    lista = atajos.de_texto(database.atajos(config.database_path))
    return next((a for a in lista if a.nombre == nombre), None)


def programados(config: Config, ahora: datetime | None = None) -> None:
    """Los de /cada que tocan ahora, como si los hubieras escrito tú."""
    ahora = ahora or datetime.now().astimezone()
    if _silenciado(config):
        return
    try:
        tocan = [
            p
            for p in database.get_programados(config.database_path)
            if cada.toca(p, ahora)
        ]
    except database.DatabaseError as e:
        logger.error("No se pudieron leer los de /cada: %s", e)
        return
    for p in tocan:
        # Apuntado antes de mandarlo: si el comando revienta, que no se repita
        # en cada vuelta hasta pasadas las dos horas.
        database.guardar_programado(
            config.database_path, replace(p, ultimo=ahora.date())
        )
        logger.info("Toca el /cada %d: %s", p.numero, p.comando)
        try:
            contestar(config, p.comando)
        except Exception:
            logger.exception("Error con el /cada %d", p.numero)


def _historico(config: Config, argumento: str) -> str | comandos.Foto:
    en_velas, argumento = velas.pedidas(argumento)
    en_heikin, argumento = velas.heikin_pedido(argumento)
    en_velas = en_velas or en_heikin
    con_volumen, argumento = velas.volumen_pedido(argumento)
    con_medias, argumento = media.pedidas(argumento)
    ahora = datetime.now(timezone.utc)
    hoy = ahora.astimezone().date()
    try:
        sin_fechas, fechas = dia_.separar_tramo(argumento, hoy)
        coin_id, horas = periodo.interpretar(sin_fechas)
    except (periodo.PeriodoError, dia_.DiaError) as e:
        return telegram.escape(str(e))
    # atras es hasta dónde leer y horas, lo que dura: con fechas no es lo mismo.
    atras, tramo, hasta = horas, periodo.nombre(horas), None
    if fechas:
        inicio = datetime.combine(fechas[0], dtime()).astimezone()
        if fechas[1] < hoy:
            hasta = datetime.combine(
                fechas[1] + timedelta(days=1), dtime()
            ).astimezone()
        atras = (ahora - inicio).total_seconds() / 3600
        horas = ((hasta or ahora) - inicio).total_seconds() / 3600
        tramo = dia_.nombre_tramo(*fechas, hoy)

    if not coin_id:
        # A secas, la primera que vigilas: suele ser la que mas te importa.
        vigiladas = _con_cambios(config).watchlist
        if not vigiladas:
            return "¿De cuál? Por ejemplo: /historico bitcoin o /historico bitcoin 7d"
        coin_id = vigiladas[0].coin_id

    serie = database.get_serie(config.database_path, coin_id, atras, config.vs_currency)
    if hasta:
        serie = [(c, p) for c, p in serie if c < hasta]
    precios = [precio for _, precio in serie]
    if len(precios) < 2 and fechas:
        return (
            f"No tengo precios guardados de <b>{telegram.escape(coin_id)}</b> "
            f"{tramo}. Puedo bajarlos con /rellenar {telegram.escape(coin_id)} "
            f"{math.ceil(atras / 24)}d"
        )
    mias = {w.coin_id for w in _con_cambios(config).watchlist}
    if len(precios) < 2 and coin_id in mias:
        # Recien instalado: el id esta bien, lo que falta es tiempo.
        return (
            f"Aún tengo pocos precios de <b>{telegram.escape(coin_id)}</b>. "
            "Vuelve a preguntar dentro de un rato."
        )
    if len(precios) < 2:
        return (
            f"No tengo precios de <b>{telegram.escape(coin_id)}</b> "
            f"({tramo}). Si no das con el nombre, prueba con "
            f"/buscar {telegram.escape(coin_id)}"
        )

    primero = serie[0][0]
    desde = primero if periodo.falta_principio(primero, hasta or ahora, horas) else None

    cada = velas.tamaño(horas)
    negociado = _volumen_de(config, coin_id, atras, cada, hasta) if con_volumen else {}
    pie = ""
    if con_volumen:
        pie = "\n" + alerts.linea_negociado(
            list(negociado.values()), config.vs_currency
        )

    def mensaje(con_linea: bool) -> str:
        return alerts.con_fuente(
            alerts.formatear_historico(
                coin_id,
                precios,
                config.vs_currency,
                horas,
                con_linea,
                desde,
                {d: v[-1] for d, v in medias.items()} if con_medias else None,
                tramo,
                hasta is not None,
            )
            + pie
        )

    # Los botones repiten lo que escribiste, cambiando solo la forma.
    comando = f"/historico {argumento or coin_id}"

    def repetir(
        en_velas: bool, con_medias: bool, con_volumen: bool, en_heikin: bool = False
    ) -> str:
        return (
            comando
            + (" heikin" if en_heikin else " velas" if en_velas else "")
            + (" medias" if con_medias else "")
            + (" volumen" if con_volumen else "")
        )

    medias_o_no = (
        "📈 Sin medias" if con_medias else "〰️ Con medias",
        repetir(en_velas, not con_medias, con_volumen, en_heikin),
    )
    volumen_o_no = (
        "📈 Sin volumen" if con_volumen else "📊 Con volumen",
        repetir(en_velas, con_medias, not con_volumen, en_heikin),
    )
    heikin_o_no = (
        "🕯️ Velas normales" if en_heikin else "🧱 Heikin Ashi",
        repetir(True, con_medias, con_volumen, not en_heikin),
    )
    boton = (
        "📈 En línea" if en_velas else "🕯️ En velas",
        repetir(not en_velas, con_medias, con_volumen),
    )
    momentos = [cuando for cuando, _ in serie]
    if en_velas:
        lista = velas.agrupar(serie, cada)
        reales = None
        if en_heikin:
            reales = (lista[0].apertura, lista[-1].cierre) if lista else None
            lista = velas.heikin(lista)
        if len(lista) < velas.MINIMO:
            salen = "sale 1 vela" if len(lista) == 1 else f"salen {len(lista)} velas"
            return (
                f"Con los precios que tengo ({tramo}) solo {salen}, "
                "y así no se ve nada. Míralo en línea, "
                f"{telegram.escape(comando)}, o vuelve cuando lleve más días "
                "guardando precios."
            )
        # La media de cada vela, la de cuando cierra; la última aún no ha cerrado.
        cierres = [v.inicio + timedelta(hours=cada) for v in lista]
        momentos = [min(c, momentos[-1]) for c in cierres]
    medias = _medias_de(config, coin_id, atras, momentos) if con_medias else {}

    try:
        marcas, medio = _lo_tuyo(config, coin_id, serie[0][0], hasta)
        rayas = _rayas_de(config, coin_id)
        if hasta:
            # Son de hoy: en una gráfica de hace meses solo la estirarían.
            medio, rayas = None, []
        if en_velas:
            png = grafica.dibujar_velas(
                coin_id,
                lista,
                cada,
                config.vs_currency,
                horas,
                marcas=marcas,
                medio=medio,
                medias=medias,
                alertas=rayas,
                volumen=negociado,
                subtitulo=f"{tramo} · Heikin Ashi" if en_heikin else tramo,
                tinta=_tinta(config),
                reales=reales,
            )
        else:
            png = grafica.dibujar(
                coin_id,
                serie,
                config.vs_currency,
                horas,
                marcas=marcas,
                medio=medio,
                medias=medias,
                alertas=rayas,
                volumen=negociado,
                cada=cada,
                subtitulo=tramo,
                tinta=_tinta(config),
            )
    except Exception as e:
        # Sin imagen no pasa nada: el texto ya lleva lo importante.
        logger.warning("Mando /historico sin imagen: %s", e)
        return mensaje(con_linea=True)

    return comandos.Foto(
        png,
        mensaje(con_linea=False),
        mensaje(con_linea=True),
        [
            fila
            for fila in (
                [boton, medias_o_no],
                [volumen_o_no, heikin_o_no] if en_velas else [volumen_o_no],
            )
            # Telegram no traga botones con un comando más largo.
            if all(len(b[1].encode()) <= botones.MAX_DATOS for b in fila)
        ],
    )


def _volumen_de(
    config: Config,
    coin_id: str,
    horas: float,
    cada: int,
    hasta: datetime | None = None,
) -> dict[datetime, float]:
    """Lo negociado en cada rato del tramo. Vacío si no da ni para dos barras."""
    try:
        serie = database.get_volumenes(
            config.database_path, coin_id, horas, config.vs_currency
        )
    except database.DatabaseError as e:
        logger.error("No se pudo leer el volumen para /historico: %s", e)
        return {}
    if hasta:
        serie = [(c, v) for c, v in serie if c < hasta]
    lista = velas.volumenes(serie, cada)
    return lista if len(lista) >= 2 else {}


def _medias_de(
    config: Config, coin_id: str, horas: float, momentos: list[datetime]
) -> dict[int, list[float | None]]:
    """Las medias de 7 y 30 días en cada momento, si hay días para calcularlas."""
    # Un mes más para atrás: la del primer día sale de los de antes.
    atras = horas + (max(media.EN_GRAFICA) + 2) * 24
    serie = database.get_serie(config.database_path, coin_id, atras, config.vs_currency)
    lineas = {d: media.linea(serie, d, momentos) for d in media.EN_GRAFICA}
    return {d: v for d, v in lineas.items() if any(x is not None for x in v)}


def _rayas_de(config: Config, coin_id: str) -> list[tuple[float, bool]]:
    """(precio, si es un /stop) de las alertas de esa, menos las que están en pausa."""
    try:
        lista = database.get_puntuales(config.database_path, config.vs_currency)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer las alertas para /historico: %s", e)
        return []
    return [
        (a.objetivo, stop.es_stop(a.nota))
        for a in lista
        if a.coin_id == coin_id and not a.pausada
    ]


def _lo_tuyo(
    config: Config, coin_id: str, desde: datetime, hasta: datetime | None = None
) -> tuple[list[tuple[datetime, float, str]], float | None]:
    """Tus compras y ventas del tramo y tu precio medio, para la gráfica."""
    try:
        lista = database.get_movimientos(config.database_path, None, coin_id)
    except database.DatabaseError as e:
        logger.error("No se pudieron leer las compras para /historico: %s", e)
        lista = []
    posicion = movimientos.buscar(_con_cambios(config).cartera, coin_id)
    return movimientos.marcas(lista, desde, hasta), movimientos.precio_medio(posicion)


def _avisar_salud(config: Config, texto: str) -> bool:
    """Manda los avisos de caida y vuelta. No se callan con --mute."""
    if telegram.send_message(
        config.telegram_token,
        config.telegram_chat_id,
        texto,
        sin_sonido=_sin_sonido(config),
    ):
        logger.info("Aviso de estado enviado")
        return True

    logger.error("No se pudo mandar el aviso de estado")
    return False


def mensaje_de_prueba(config: Config) -> int:
    """Comprueba que el token y el chat_id son correctos."""
    logger.info("Enviando mensaje de prueba...")
    ok = telegram.send_message(
        config.telegram_token,
        config.telegram_chat_id,
        "✅ <b>CryptoPriceTracker</b>\nSi lees esto, la configuracion funciona.",
    )
    if ok:
        logger.info("Mensaje enviado, revisa tu Telegram")
        return 0

    logger.error("No se pudo enviar. Revisa el token y el chat_id del .env")
    return 1


def _lo_perdido(config: Config, desde: datetime) -> str:
    config = _con_cambios(config)
    ahora = datetime.now(timezone.utc)
    horas = (ahora - desde).total_seconds() / 3600
    coin_ids = [w.coin_id for w in config.watchlist]
    series = {
        c: database.get_serie(config.database_path, c, horas, config.vs_currency)
        for c in coin_ids
    }
    posiciones = list(config.cartera)
    serie_cartera = []
    if posiciones:
        filas = database.get_series(
            config.database_path,
            [p.coin_id for p in posiciones],
            horas,
            config.vs_currency,
        )
        serie_cartera = cartera.serie_valor(posiciones, filas)
    resultado = perdido.calcular(desde, ahora, series, serie_cartera)
    return alerts.formatear_perdido(
        resultado, config.vs_currency, salud.cuanto(resultado.tiempo)
    )


def fin_del_silencio(config: Config) -> None:
    """Si el silencio se acabó solo, lo que te has perdido. Con /unmute va en él."""
    try:
        desde = database.inicio_silencio(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudo leer el inicio del silencio: %s", e)
        return
    if desde is None or _silenciado(config):
        return

    try:
        texto = "🔔 <b>Se acabó el silencio</b>, vuelvo a avisar.\n\n" + _lo_perdido(
            config, desde
        )
    except database.DatabaseError as e:
        logger.error("No se pudo mirar lo que pasó mientras callaba: %s", e)
        return
    if not telegram.send_message(config.telegram_token, config.telegram_chat_id, texto):
        logger.error("No se pudo contar lo que pasó mientras callaba, lo reintento")
        return
    try:
        database.acabar_silencio(config.database_path)
    except database.DatabaseError as e:
        logger.error("No se pudo apuntar el final del silencio: %s", e)


def silenciar(config: Config, duracion: str) -> int:
    """Calla los avisos durante el tiempo que se pida."""
    try:
        minutos = minutos_mute(duracion, datetime.now().astimezone())
    except ConfigError as e:
        logger.error("%s", e)
        return 1

    hasta = datetime.now(timezone.utc) + timedelta(minutes=minutos)

    try:
        database.silenciar_hasta(config.database_path, hasta)
    except database.DatabaseError as e:
        logger.error("No se pudo guardar el silencio: %s", e)
        return 1

    logger.info(
        "Callado hasta las %s. Para volver antes: --unmute",
        hasta.astimezone().strftime("%H:%M del %d/%m"),
    )
    return 0


def quitar_silencio(config: Config) -> int:
    """Vuelve a avisar."""
    try:
        estaba = database.silenciado_hasta(config.database_path)
        database.silenciar_hasta(config.database_path, None)
    except database.DatabaseError as e:
        logger.error("No se pudo quitar el silencio: %s", e)
        return 1

    if estaba:
        logger.info("Vuelvo a avisar")
    else:
        logger.info("No estaba silenciado")
    return 0


def mostrar_historico(config: Config, coin_id: str, limite: int = 20) -> int:
    """Imprime los ultimos precios guardados de una cripto."""
    coin_id = coin_id.strip().lower()

    try:
        filas = database.get_history(config.database_path, coin_id, limite)
    except database.DatabaseError as e:
        logger.error("No se pudo leer el historico: %s", e)
        return 1

    if not filas:
        logger.warning(
            "No hay precios guardados de '%s'. Ejecuta el programa al menos "
            "una vez, y revisa que el id sea el de CoinGecko (bitcoin, no BTC).",
            coin_id,
        )
        return 1

    print(f"\nUltimos {len(filas)} precios de {coin_id}:\n")
    for fila in filas:
        # de 2026-08-28T10:30:00+00:00 a algo legible
        fecha = fila["created_at"].replace("T", " ")[:19]
        print(f"  {fecha}  {fila['price']:>14,.4f} {fila['currency'].upper()}")

    # solo mezclamos precios de la misma moneda, si no salen cuentas falsas
    misma = [f["price"] for f in filas if f["currency"] == config.vs_currency]
    _imprimir_resumen(misma, config.vs_currency)

    print()
    return 0


def _imprimir_resumen(precios: list[float], currency: str) -> None:
    """Maximo, minimo, media y variacion del tramo que se acaba de listar."""
    if len(precios) < 2:
        return

    moneda = currency.upper()
    print()
    # al reves: el grafico se lee de izquierda a derecha, del mas viejo al de ahora
    print(f"  {alerts.sparkline(list(reversed(precios)))}")
    print()
    print(f"  Maximo  {max(precios):>14,.4f} {moneda}")
    print(f"  Minimo  {min(precios):>14,.4f} {moneda}")
    print(f"  Media   {sum(precios) / len(precios):>14,.4f} {moneda}")

    # las filas vienen de la mas nueva a la mas vieja
    primero, ultimo = precios[-1], precios[0]
    if primero:
        variacion = (ultimo - primero) / primero * 100
        print(f"  Variacion en el tramo mostrado: {variacion:+.2f}%")


def salirse_panel(config: Config) -> panel.Salirse | None:
    """Los mejores días de bitcoin en el último año guardado, como /mejoresdias."""
    serie = database.get_serie(
        config.database_path, "bitcoin", mejoresdias.POR_DEFECTO, config.vs_currency
    )
    return panel.salirse("bitcoin", volatilidad.por_dias(serie))


def contra_btc_panel(
    config: Config, todos: list, precios: dict[str, float]
) -> vsbtc.Contra | None:
    """Lo de /vsbtc con lo guardado: un precio de bitcoin por hora basta."""
    if not todos:
        return None
    precios = dict(precios)
    if vsbtc.BITCOIN not in precios:
        precio = database.get_last_price(config.database_path, vsbtc.BITCOIN)
        if precio is None:
            return None
        precios[vsbtc.BITCOIN] = precio
    primero = min(m.cuando for m in todos)
    horas = (datetime.now(timezone.utc) - primero).total_seconds() / 3600 + 24
    serie = [
        (cuando, precio)
        for cuando, _, precio in database.get_series(
            config.database_path, [vsbtc.BITCOIN], horas, config.vs_currency, 1
        )
    ]
    return panel.contra_btc(todos, serie, precios)


# El IPC sale una vez al mes: con mirarlo una al día sobra. Si Eurostat falla, a la
# hora, y sin esperarle mucho, que mientras tanto el panel no se abre.
CADA_IPC = 24 * 3600
ESPERA_IPC = 5
_ipc_panel: dict = {"toca": 0.0, "ipc": {}}


def ipc_panel(ahora: float) -> dict[date, float]:
    if ahora >= _ipc_panel["toca"]:
        try:
            _ipc_panel["ipc"] = inflacion.pedir(ESPERA_IPC)
            _ipc_panel["toca"] = ahora + CADA_IPC
        except inflacion.InflacionError as e:
            logger.debug("Sin el IPC para el panel: %s", e)
            _ipc_panel["toca"] = ahora + 3600
    return _ipc_panel["ipc"]


# Con compras de este mes el IPC aún no ha salido y diría que no ha subido nada.
SUBIDA_MINIMA = 0.05


def inflacion_panel(
    todos: list, precios: dict[str, float], ahora: float
) -> inflacion.Inflacion | None:
    """Lo de /inflacion. Sin compras con precio, ni pregunto a Eurostat."""
    if not rentabilidad.contables(todos)[0]:
        return None
    ipc = ipc_panel(ahora)
    if not ipc:
        return None
    i = inflacion.calcular(todos, precios, datetime.now(timezone.utc), ipc)
    if i is None or i.necesario <= 0 or abs(i.subida) < SUBIDA_MINIMA:
        return None
    return i


def fantasma_panel(config: Config) -> panel.FantasmaPanel | None:
    """La cartera fantasma con los últimos precios guardados: el panel no consulta."""
    f = database.get_fantasma(config.database_path)
    if f is None:
        return None
    precios = {}
    for coin_id in dict.fromkeys([*f.posiciones, fantasma.BITCOIN]):
        precio = database.get_last_price(config.database_path, coin_id)
        if precio:
            precios[coin_id] = precio
    return panel.fantasma(f, precios)


def datos_panel(
    config: Config,
    tramo: str = panel.TRAMO,
    orden: str = panel.ORDENES[0],
    vigilo: str = panel.ORDENES_VIGILO[0],
) -> panel.Panel:
    """Lo que sale en el panel, todo de la base de datos: no gasta consultas."""
    config = _con_cambios(config)
    horas, cada = panel.TRAMOS[tramo], panel.CADA.get(tramo)
    posiciones = list(config.cartera)
    pendientes = database.get_puntuales(config.database_path, config.vs_currency)
    ids = [p.coin_id for p in posiciones] + [w.coin_id for w in config.watchlist]
    ids += [a.coin_id for a in pendientes if a.coin_id != puntuales.CARTERA]
    ids = list(dict.fromkeys(ids))

    precios, antes = {}, {}
    for coin_id in ids:
        precio = database.get_last_price(config.database_path, coin_id)
        if precio is not None:
            precios[coin_id] = precio
        hace_un_dia = database.get_price_at(config.database_path, coin_id, 24)
        if hace_un_dia is not None:
            antes[coin_id] = hace_un_dia

    lineas: dict[str, list[float]] = {}
    for _, coin_id, precio in database.get_series(
        config.database_path, ids, 24, config.vs_currency
    ):
        lineas.setdefault(coin_id, []).append(precio)

    del_tramo = database.get_series(
        config.database_path,
        [p.coin_id for p in posiciones],
        horas,
        config.vs_currency,
        cada,
    )
    largas: dict[str, list[float]] = {}
    tramos: dict[str, tuple[datetime, datetime]] = {}
    series: dict[str, list[tuple[datetime, float]]] = {}
    for cuando, coin_id, precio in del_tramo:
        largas.setdefault(coin_id, []).append(precio)
        series.setdefault(coin_id, []).append((cuando, precio))
        tramos[coin_id] = (tramos.get(coin_id, (cuando,))[0], cuando)
    velas = {c: panel.velas_detalle(s, horas) for c, s in series.items()}
    # Las que vigilas y no tienes: su gráfica también se abre.
    tuyas = [p.coin_id for p in posiciones]
    otras = [w.coin_id for w in config.watchlist if w.coin_id not in tuyas]
    for cuando, coin_id, precio in database.get_series(
        config.database_path, otras, horas, config.vs_currency, cada
    ):
        series.setdefault(coin_id, []).append((cuando, precio))
        tramos[coin_id] = (tramos.get(coin_id, (cuando,))[0], cuando)
    con_detalle = tuyas + otras
    filas, faltan = panel.filas_cartera(
        posiciones, precios, antes, lineas, largas, velas
    )
    trozos = panel.reparto(filas, [p.coin_id for p in posiciones])
    # Pido de más: entre las últimas puede haber recompensas, que no salen.
    ultimos = database.get_movimientos(config.database_path, 4 * panel.RECIENTES)
    todos = database.get_movimientos(config.database_path, None)
    # Una que ya vendiste entera no está en precios, pero puede salir aquí. Y la
    # rentabilidad necesita las de /compra aunque no estén en la cartera del .env.
    sueltas = [m.coin_id for m in ultimos] + list(rentabilidad.contables(todos)[1])
    sueltas += [m.coin_id for m in todos if m.tipo == "venta"]
    for coin_id in dict.fromkeys(sueltas):
        if coin_id not in precios:
            precio = database.get_last_price(config.database_path, coin_id)
            if precio is not None:
                precios[coin_id] = precio
    tope = database.limite_compras(config.database_path)
    serie = cartera.serie_valor(posiciones, del_tramo)
    # Con los cierres de cada día: los precios de 90 días, en cada refresco, pesan.
    cierres = database.cierres_diarios(
        config.database_path,
        [w.coin_id for w in config.watchlist],
        rsi.HORAS // 24,
        config.vs_currency,
    )
    rsis = panel.rsis(cierres)
    rachas = panel.rachas_criptos(cierres)
    luces = panel.semaforos(cierres, miedo_panel(time.time()))
    impulsos = panel.impulsos(cierres)
    cruces_macd = panel.macds(cierres)
    divergentes = panel.divergencias(cierres)
    fuera = panel.fuera_de_banda(cierres)
    # De aquí salen el supertrend y /lateral, que se conforma con menos días.
    series_vigiladas = {
        w.coin_id: database.get_serie(
            config.database_path, w.coin_id, supertrend.HORAS, config.vs_currency
        )
        for w in config.watchlist
    }
    giros = panel.supertrends(series_vigiladas)
    de_lado = panel.laterales(series_vigiladas)
    cuentas_td = panel.tds(series_vigiladas)
    velas_de_ayer = panel.velas_ayer(
        series_vigiladas, datetime.now().astimezone().date()
    )
    quietas = panel.calmas(
        database.cierres_diarios(
            config.database_path,
            [w.coin_id for w in config.watchlist],
            calma.HORAS // 24,
            config.vs_currency,
        )
    )
    ahora = datetime.now(timezone.utc)
    picos = {
        w.coin_id: pico
        for w in config.watchlist
        if (
            pico := panel.pico_volumen(
                database.get_volumenes(
                    config.database_path,
                    w.coin_id,
                    panel.VOLUMEN_HORAS,
                    config.vs_currency,
                ),
                ahora,
            )
        )
    }
    try:
        estado = database.load_state(config.database_path)
    except database.DatabaseError as e:
        logger.debug("Sin el próximo aviso en el panel: %s", e)
        estado = {}
    vigiladas_ = [
        panel.Vigilada(
            w.coin_id,
            w,
            precios.get(w.coin_id),
            panel.cambio(precios.get(w.coin_id), antes.get(w.coin_id)),
            panel.muestrear(lineas.get(w.coin_id, []), panel.PUNTOS_MINI),
            rsis.get(w.coin_id),
            *panel.siguiente_aviso(w, estado.get(w.coin_id), precios.get(w.coin_id)),
            racha=rachas.get(w.coin_id),
            semaforo=luces.get(w.coin_id),
            impulso=impulsos.get(w.coin_id),
            supertrend=giros.get(w.coin_id),
            lateral=de_lado.get(w.coin_id),
            rango=panel.rango_dia(lineas.get(w.coin_id, []), precios.get(w.coin_id)),
            td=cuentas_td.get(w.coin_id),
            maximo=panel.maximo(
                series_vigiladas.get(w.coin_id, []), precios.get(w.coin_id)
            ),
            volumen=picos.get(w.coin_id),
            macd=cruces_macd.get(w.coin_id),
            divergencia=(
                divergentes[w.coin_id].par if w.coin_id in divergentes else None
            ),
            divergencia_abierta=(
                w.coin_id in divergentes and divergentes[w.coin_id].sin_cerrar
            ),
            vela=velas_de_ayer.get(w.coin_id),
            calma=quietas.get(w.coin_id),
            bandas=fuera.get(w.coin_id),
        )
        for w in config.watchlist
    ]
    historia = cartera.serie_valor(
        posiciones,
        database.get_series(
            config.database_path,
            [p.coin_id for p in posiciones],
            record.horas(config.history_days),
            config.vs_currency,
        ),
    )
    valor = cartera.valor_total(posiciones, precios)
    suyo = ideal.de_texto(database.reparto_ideal(config.database_path))
    objetivos = panel.objetivos(filas, trozos, suyo, faltan)
    calendario = panel.dias_cartera(
        posiciones,
        database.cierres_diarios(
            config.database_path,
            [p.coin_id for p in posiciones],
            371,
            config.vs_currency,
        ),
        date.today(),
    )
    return panel.Panel(
        config.vs_currency,
        panel.ordenar(filas, orden),
        vigiladas_,
        panel.alertas(pendientes, precios, cartera.valor_total(posiciones, precios)),
        serie,
        database.ultimo_guardado(config.database_path),
        faltan,
        panel.total_antes(posiciones, antes),
        database.ultimos_avisos(config.database_path),
        [
            (cuando, precio)
            for cuando, _, precio in database.get_series(
                config.database_path, ["bitcoin"], horas, config.vs_currency, cada
            )
        ],
        calendario,
        miedo_panel(time.time()),
        tramo,
        panel.recientes(ultimos, precios),
        orden,
        fechas_panel(config, todos),
        trozos,
        panel.record(historia, valor, datetime.now(timezone.utc)),
        None
        if tope is None
        else limite.Limite(tope, limite.gastado(todos, date.today())),
        realizada=panel.realizada(todos),
        comisiones=panel.comisiones(todos, date.today().year),
        hodl=panel.hodl(posiciones, todos, date.today()),
        marcas=panel.marcas(todos, tramos),
        pasos_medio=panel.pasos_medio(
            todos, tramos, {f.coin_id: f.medio for f in filas}
        ),
        marcas_cartera=panel.marcas_cartera(todos, serie),
        dominio=dominio_panel(config),
        indices=sorted(
            indices_panel(DIAS_MIEDO, time.time())[:DIAS_MIEDO], key=lambda i: i.dia
        ),
        desde=panel.desde(todos),
        hitos=panel.hitos(
            todos, precios, panel.record(historia, valor, datetime.now(timezone.utc))
        ),
        objetivos=objetivos,
        rebalanceo=panel.rebalanceo(filas, suyo, objetivos, precios),
        huecos=panel.huecos(filas, suyo, faltan, precios),
        caida=panel.caida(historia, valor, datetime.now(timezone.utc)),
        bajo_record=panel.bajo_record(historia, valor, datetime.now(timezone.utc)),
        meta=meta_panel(config),
        hacienda=panel.hacienda(todos, date.today().year, config.vs_currency),
        recompensas=panel.recompensas(todos, date.today().year),
        al_año=panel.al_año(todos, precios, datetime.now(timezone.utc)),
        banco=panel.banco(todos, precios, datetime.now(timezone.utc)),
        contra_btc=contra_btc_panel(config, todos, precios),
        inflacion=inflacion_panel(todos, precios, time.time()),
        kelly=kelly.calcular(database.get_ventas(config.database_path)),
        anual=anual_panel(config, posiciones, todos),
        hace_un_año=hace_un_año_panel(config, posiciones, todos, valor),
        hace_un_año_supuesto=any(
            p.coin_id not in {m.coin_id for m in todos} for p in posiciones
        ),
        tesis=tesis_panel(config, precios),
        **prediccion_panel(config, precios),
        aciertos=tesis.marcador(database.get_tesis(config.database_path)),
        sitios=herencia.sitios(
            herencia.lineas(
                posiciones, precios, database.get_herencia(config.database_path)[0]
            )
        ),
        apilada=cartera.serie_por_cripto(posiciones, del_tramo),
        riesgo=riesgo_panel(config, filas, calendario),
        arrastre=panel.arrastre(filas, betas(config, [f.coin_id for f in filas])),
        abanico=panel.abanico(calendario, valor) if valor else None,
        equilibrio=panel.equilibrio(filas),
        gratis=panel.gratis(posiciones, todos, precios),
        fantasma=fantasma_panel(config),
        salirse=salirse_panel(config),
        lotes=panel.lotes(
            filas, posiciones, todos, date.today().year, config.vs_currency
        ),
        ahorrar=panel.ahorrar(
            todos, posiciones, precios, date.today().year, config.vs_currency
        ),
        compras=compras_panel(config, todos, precios, time.time()),
        podio=panel.podio(pelotazo.jugadas(todos, precios)),
        vendido=panel.vendido(todos, precios),
        emociones=emociones_panel(config, todos, precios),
        **mapa_panel(config),
        semana=semana_panel(config),
        comparadas=comparar_panel(config, horas, series),
        stops_atr=stops_atr_panel(config, posiciones),
        meneos=meneos_panel(config, filas),
        niveles=niveles_panel(config, con_detalle),
        volumenes=volumenes_panel(config, horas, tramos, cada),
        rsi_cartera=panel.rsis_detalle(
            database.cierres_diarios(
                config.database_path,
                con_detalle,
                rsi.HORAS // 24,
                config.vs_currency,
            )
        ),
        medias=panel.medias_detalle(
            database.cierres_diarios(
                config.database_path,
                con_detalle,
                # Los días que miran las medias antes de que empiece el tramo.
                math.ceil(horas / 24) + max(media.EN_GRAFICA) + 2,
                config.vs_currency,
            ),
            series,
            ahora,
        ),
        anterior=panel.tramo_anterior(historia, serie, horas),
        metido=panel.metido_por_mes(todos, date.today()),
        juntado=panel.juntado(filas, todos, ahora),
        orden_vigilo=vigilo,
        sin_tener=panel.filas_vigiladas(otras, precios, antes, series, horas),
        correlacion=correlacion_panel(config, posiciones),
        movimientos=len(todos),
        por_dia=panel.por_dia(todos),
        hay_largo=panel.hay_largo(historia, datetime.now(timezone.utc)),
    )


def fechas_panel(
    config: Config, todos: list, n: int | None = panel.FECHAS
) -> list[panel.Fecha]:
    return panel.proximas(
        datetime.now(timezone.utc),
        config.resumen_diario,
        todos,
        n,
        recordatorios=database.get_recordatorios(config.database_path),
        moneda=config.vs_currency,
    )


def correlacion_panel(config: Config, posiciones: list):
    """Lo tuyo primero y luego lo que vigilas, hasta 8, como /correlacion todas."""
    ids = correlacion.juntar(
        [p.coin_id for p in posiciones], [w.coin_id for w in config.watchlist]
    )
    cierres = database.cierres_diarios(
        config.database_path,
        ids,
        panel.DIAS_CORRELACION + 1,
        config.vs_currency,
    )
    return panel.correlaciones(cierres, ids)


def stops_atr_panel(config: Config, posiciones: list) -> dict[str, float]:
    """El stop de /atr de cada una que tienes, para su detalle."""
    stops = {}
    for p in posiciones:
        serie = database.get_serie(
            config.database_path, p.coin_id, atr.HORAS, config.vs_currency
        )
        stop = panel.stop_atr(serie)
        if stop is not None:
            stops[p.coin_id] = stop
    return stops


def meneos_panel(config: Config, filas: list) -> list[panel.Meneo]:
    """Lo que se mueve al día cada una que tienes, como /atr."""
    series = {
        f.coin_id: database.get_serie(
            config.database_path, f.coin_id, atr.HORAS, config.vs_currency
        )
        for f in filas
    }
    return panel.meneos(series, filas)


def volumenes_panel(
    config: Config,
    horas: float,
    tramos: dict[str, tuple[datetime, datetime]],
    cada: int | None = None,
) -> dict[str, panel.Volumenes]:
    """Lo negociado en el tramo de cada una, para su detalle."""
    lista = {}
    for coin_id, (desde, hasta) in tramos.items():
        serie = database.get_volumenes(
            config.database_path, coin_id, horas, config.vs_currency, cada
        )
        v = panel.volumenes(serie, desde, hasta)
        if v is not None:
            lista[coin_id] = v
    return lista


def niveles_panel(config: Config, ids: list[str]) -> dict[str, panel.Niveles]:
    """El soporte, la resistencia y el pivote de cada una que se puede abrir."""
    hoy = datetime.now().astimezone().date()
    niveles = {}
    for coin_id in ids:
        serie = database.get_serie(
            config.database_path, coin_id, soporte.POR_DEFECTO, config.vs_currency
        )
        n = panel.niveles(serie, hoy)
        if n is not None:
            niveles[coin_id] = n
    return niveles


def comparar_panel(
    config: Config, horas: float, series: dict[str, list[tuple[datetime, float]]]
) -> list[tuple[str, list[tuple[datetime, float]]]]:
    """Lo que vigilas y lo que tienes en base 100, como /comparar. Las de la
    cartera ya vienen en series; las demás las pido aquí."""
    ids = [w.coin_id for w in config.watchlist] + [p.coin_id for p in config.cartera]
    ids = list(dict.fromkeys(ids))[: panel.MAX_COMPARADAS]
    todas = {
        c: series.get(c)
        or database.get_serie(config.database_path, c, horas, config.vs_currency)
        for c in ids
    }
    resultados, _ = comparar.comparar(todas, horas, datetime.now(timezone.utc))
    # Con una sola no hay nada que comparar.
    if len(resultados) < 2:
        return []
    return comparar.en_base_100(todas, resultados)


def prediccion_panel(config: Config, precios: dict[str, float]) -> dict:
    """Lo de /prediccion para el panel: la de esta semana, la última y el marcador."""
    lista = database.get_predicciones(config.database_path, config.vs_currency)
    suyos = dict(precios)
    for p in lista:
        if p.real is None and p.coin_id not in suyos:
            precio = database.get_last_price(config.database_path, p.coin_id)
            if precio is not None:
                suyos[p.coin_id] = precio
    return {
        "predicciones": prediccion.en_juego(lista, suyos),
        "ultima_prediccion": prediccion.ultima(lista),
        "marcador": prediccion.marcador(lista),
    }


def tesis_panel(config: Config, precios: dict[str, float]) -> list[tesis.EnCurso]:
    """Las /tesis que esperan, con el último precio guardado de cada una."""
    lista = database.get_tesis(config.database_path)
    suyos = dict(precios)
    for t in tesis.pendientes(lista):
        if t.coin_id not in suyos:
            precio = database.get_last_price(config.database_path, t.coin_id)
            if precio is not None:
                suyos[t.coin_id] = precio
    return tesis.en_curso(lista, suyos, datetime.now(timezone.utc))


DIAS_DOMINIO = 91
# Los de la tarjeta del miedo: los mismos tres meses que la de la dominancia.
DIAS_MIEDO = 90


def dominio_panel(config: Config) -> panel.Dominio | None:
    # La foto es del mercado: la de un invitado está en el archivo del dueño.
    try:
        # 90 días, para la gráfica; lo de arriba del todo solo mira las últimas.
        fotos = database.get_dominancia(
            config.archivo_dueño or config.database_path, DIAS_DOMINIO * 24
        )
    except database.DatabaseError as e:
        logger.debug("Sin la dominancia en el panel: %s", e)
        return None
    return panel.dominio(fotos, datetime.now(timezone.utc))


def meta_panel(config: Config) -> float | None:
    try:
        guardada = meta.de_texto(database.meta(config.database_path))
    except database.DatabaseError as e:
        logger.debug("Sin la meta en el panel: %s", e)
        return None
    return None if guardada is None else guardada.cifra


def anual_panel(
    config: Config, posiciones: list, todos: list
) -> tarjeta_anual.TarjetaAnual | None:
    """Lo de /anual tarjeta, solo en diciembre y enero. Con los cierres de cada
    día: un año de precios cada cinco minutos, en cada refresco, pesa."""
    hoy = date.today()
    año = anual.año_del_panel(hoy)
    if año is None:
        return None
    cierres = database.cierres_diarios(
        config.database_path,
        [p.coin_id for p in posiciones],
        (hoy - date(año, 1, 1)).days + 1,
        config.vs_currency,
    )
    filas = anual.filas_de_cierres(cierres, año)
    return tarjeta_anual.calcular(anual.calcular(año, posiciones, filas, todos), hoy)


def hace_un_año_panel(
    config: Config, posiciones: list, todos: list, valor: float | None
) -> cartera.Entonces | None:
    """Lo de /cartera de hace un año, con lo que tenías entonces."""
    hoy = date.today()
    # También las que ya vendiste: entonces a lo mejor las tenías.
    ids = list(
        dict.fromkeys([p.coin_id for p in posiciones] + [m.coin_id for m in todos])
    )
    dias = (hoy - panel.hace_un_año(hoy)).days + panel.MARGEN_AÑO + 1
    cierres = database.cierres_diarios(
        config.database_path, ids, dias, config.vs_currency
    )
    encontrado = panel.dia_de_hace_un_año(cierres, hoy)
    if encontrado is None:
        return None
    dia, precios = encontrado
    fin = cartera.fin_del_dia(dia)
    tenias = modelo721.cartera_en(posiciones, todos, fin)
    if not tenias:
        return None
    resultado = cartera.entonces(
        tenias, precios, [m for m in todos if m.cuando > fin], dia, valor
    )
    # Con alguna sin precio, el total saldría de menos y parecería que has ganado.
    return None if resultado.faltan else resultado


# El índice cambia una vez al día: con preguntar cada hora sobra.
CADA_MIEDO = 3600
_miedo_panel: dict = {"cuando": None, "indice": None}


def miedo_panel(ahora: float) -> miedo.Indice | None:
    """El de hoy, guardado una hora. Si alternative.me falla, el de antes."""
    cuando = _miedo_panel["cuando"]
    if cuando is None or ahora - cuando >= CADA_MIEDO:
        _miedo_panel["cuando"] = ahora
        try:
            lista = miedo.historico(1)
        except miedo.MiedoError as e:
            logger.debug("Sin índice de miedo para el panel: %s", e)
            lista = []
        if lista:
            _miedo_panel["indice"] = lista[0]
    return _miedo_panel["indice"]


_indices_panel: dict = {"cuando": None, "dias": 0, "lista": []}


def indices_panel(dias: int, ahora: float) -> list[miedo.Indice]:
    """Los índices de miedo de cada día para /sesgo, guardados una hora como el de
    hoy: si no, sería una consulta a alternative.me por minuto."""
    viejo = _indices_panel["cuando"] is None or ahora - _indices_panel["cuando"] >= (
        CADA_MIEDO
    )
    if viejo or dias > _indices_panel["dias"]:
        _indices_panel.update(cuando=ahora, dias=dias)
        try:
            _indices_panel["lista"] = miedo.historico(dias)
        except miedo.MiedoError as e:
            logger.debug("Sin índices de miedo para el panel: %s", e)
    return _indices_panel["lista"]


def compras_panel(
    config: Config, todos: list, precios: dict[str, float], ahora: float
) -> panel.Compras | None:
    """Lo de /timing con lo guardado y lo de /sesgo, sin gastar consultas a
    CoinGecko."""
    if not todos:
        return None
    hoy = date.today()
    hechas = timing.a_mirar(todos)
    series = {}
    if hechas:
        horas = timing.dias_a_pedir(hechas, hoy) * 24
        for coin_id in dict.fromkeys(m.coin_id for m in hechas):
            series[coin_id] = database.get_serie(
                config.database_path, coin_id, horas, config.vs_currency
            )
    indices = indices_panel(sesgo.dias_hacia_atras(todos, hoy), ahora)
    return panel.compras(todos, series, indices, precios)


def emociones_panel(
    config: Config, todos: list, precios: dict[str, float]
) -> emocion.Emociones | None:
    """Lo de /emociones, con los últimos precios guardados."""
    ids = {m.coin_id for m in todos if m.emocion}
    if not ids:
        return None
    # Aparte: puede haber una que vendiste hace mucho y no está en los del panel.
    suyos = {c: p for c, p in precios.items() if c in ids}
    for coin_id in ids - set(suyos):
        precio = database.get_last_price(config.database_path, coin_id)
        if precio is not None:
            suyos[coin_id] = precio
    return emocion.calcular(todos, suyos)


def pagina_panel(config: Config, ruta: str = "/") -> str:
    """ruta es la dirección pedida: de ahí salen el tramo y el orden."""
    datos = datos_panel(
        config, panel.tramo(ruta), panel.orden(ruta), panel.orden_vigilo(ruta)
    )
    ahora = datetime.now(timezone.utc)
    return panel_html.pagina(
        datos, ahora, panel.parado(datos.actualizado, ahora, config.check_interval)
    )


def riesgo_panel(
    config: Config, filas: list[panel.Fila], calendario: list[panel.Dia]
) -> panel.RiesgoPanel | None:
    """Lo de /sharpe y /riesgo, con los cierres que ya tiene y los de bitcoin."""
    btc = [
        (dia, precio)
        for dia, _, precio in database.cierres_diarios(
            config.database_path, ["bitcoin"], sharpe.DIAS + 1, config.vs_currency
        )
    ]
    # Los mismos días que /riesgo, para que digan lo mismo.
    malo = riesgo.dia_malo(
        [Posicion(f.coin_id, f.cantidad) for f in filas],
        database.cierres_diarios(
            config.database_path,
            [f.coin_id for f in filas],
            riesgo.DIAS_MALO,
            config.vs_currency,
        ),
        date.today(),
    )
    return panel.riesgo(filas, calendario, btc, malo=malo)


# Trece semanas: cada casilla del mapa sale de unos trece días.
DIAS_MAPA = 90


def mapa_panel(config: Config) -> dict:
    """El mapa de horas de la primera que vigilas, como /horas a secas."""
    if not config.watchlist:
        return {}
    coin_id = config.watchlist[0].coin_id
    serie = database.medias_por_hora(
        config.database_path, coin_id, DIAS_MAPA, config.vs_currency
    )
    return {"mapa_horas": horas_.mapa(serie), "mapa_de": coin_id}


def semana_panel(config: Config) -> panel.SemanaPanel | None:
    """La semana de la primera que vigilas, como /diasemana a secas."""
    if not config.watchlist:
        return None
    coin_id = config.watchlist[0].coin_id
    cierres = database.cierres_diarios(
        config.database_path,
        [coin_id],
        diasemana.POR_DEFECTO // 24,
        config.vs_currency,
    )
    return panel.semana(coin_id, [(dia, p) for dia, _, p in cierres], date.today())


def pagina_enlace(config: Config, caduca: int, imagen: str | None = None) -> str:
    return panel_html.pagina_compartida(
        datos_panel(config), datetime.fromtimestamp(caduca, timezone.utc), imagen
    )


# La semana, como la gráfica de la página compartida.
HORAS_IMAGEN_ENLACE = 7 * 24


def imagen_enlace(config: Config) -> bytes | None:
    """La de /tarjeta, para la vista previa del enlace. None si no hay qué enseñar."""
    config = _con_cambios(config)
    posiciones = list(config.cartera)
    precios = {}
    for p in posiciones:
        precio = database.get_last_price(config.database_path, p.coin_id)
        if precio:
            precios[p.coin_id] = precio
    valores, faltan = cartera.valorar(posiciones, precios)
    # Sin una, los % de las demás saldrían inflados.
    if not posiciones or faltan:
        return None
    filas = database.get_series(
        config.database_path,
        [p.coin_id for p in posiciones],
        HORAS_IMAGEN_ENLACE,
        config.vs_currency,
    )
    t = tarjeta.calcular(
        valores,
        cartera.serie_valor(posiciones, filas),
        HORAS_IMAGEN_ENLACE,
        date.today(),
    )
    if t is None or (t.total is None and t.tramo is None):
        return None
    try:
        return grafica.dibujar_tarjeta(t)
    except grafica.GraficaError as e:
        logger.warning("El enlace va sin imagen: %s", e)
        return None


def movimientos_panel(config: Config) -> str:
    """Todas tus compras, ventas y recompensas, para el diálogo del panel."""
    lista = database.get_movimientos(config.database_path, None)
    precios = {}
    for coin_id in {m.coin_id for m in lista}:
        precio = database.get_last_price(config.database_path, coin_id)
        if precio is not None:
            precios[coin_id] = precio
    return panel_html.movimientos(panel.apuntes(lista, precios), config.vs_currency)


def json_panel(config: Config) -> str:
    datos = datos_panel(config)
    ahora = datetime.now(timezone.utc)
    parado = panel.parado(datos.actualizado, ahora, config.check_interval)
    return json.dumps(panel.a_json(datos, parado), ensure_ascii=False)


def ip_local() -> str:
    """La de este ordenador en la red de casa, para decirte a dónde apuntar."""
    # Conectar un socket UDP no manda nada: solo elige por qué tarjeta saldría.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "IP-DE-ESTE-ORDENADOR"


# Lo que hace falta para instalar el panel como app en el móvil.
ESTATICOS: dict[str, Callable[[str], tuple[bytes, str]]] = {
    "manifest.webmanifest": lambda ruta: (
        json.dumps(panel_html.manifiesto(ruta), ensure_ascii=False).encode(),
        "application/manifest+json",
    ),
    **{
        f"icono-{lado}.png": (
            lambda ruta, lado=lado: (icono_app.png(lado), "image/png")
        )
        for lado in (180, 192, 512)
    },
    # Para abrir lo último que viste con el panel apagado.
    "sw.js": lambda ruta: (
        panel_html.SERVICE_WORKER.encode(),
        "text/javascript; charset=utf-8",
    ),
}


def servir_panel(config: Config, puerto: int, red: bool = False) -> int:
    """El panel en http://127.0.0.1:puerto hasta que lo pares con Ctrl+C.

    Con red, en toda la red de casa, y solo con la clave de PANEL_CLAVE. Con
    PANEL_URL, también se abre desde Telegram con el botón de /panel."""
    app = panel.url_app()
    clave = panel.clave_panel() if red or app else ""
    if red and len(clave) < panel.MIN_CLAVE:
        logger.error(
            "Para abrir el panel a tu red pon en el .env PANEL_CLAVE con al menos "
            "%d caracteres. Por ejemplo: PANEL_CLAVE=%s",
            panel.MIN_CLAVE,
            secrets.token_urlsafe(18),
        )
        return 1
    if len(clave) < panel.MIN_CLAVE:
        clave = ""
    # Con un túnel a internet todo llega como local: sin clave, solo vía Telegram.
    cerrado = red or bool(app)
    # Nuevo en cada arranque: reiniciar el panel cierra las sesiones abiertas.
    secreto = secrets.token_bytes(32)
    enlaces = panel.secreto_enlaces(config.telegram_token)

    class Atender(BaseHTTPRequestHandler):
        # Chrome deja conexiones abiertas sin pedir nada: a los 30 s, fuera.
        timeout = 30
        # Sin decir por ahí con qué Python va.
        server_version, sys_version = "Panel", ""

        def end_headers(self) -> None:
            # Aquí y no en _mandar, para que las lleven también los errores. Si la
            # petición no se entiende, no llega a haber path.
            for nombre, valor in panel.cabeceras(getattr(self, "path", "")).items():
                self.send_header(nombre, valor)
            super().end_headers()

        def send_error(self, code, message=None, explain=None) -> None:
            # Solo a quien la va a leer: el widget y el chat se quedan con la de
            # Python. Si la petición no se entiende, no llega a haber cabeceras.
            pide = getattr(self, "headers", None) or {}
            if self.command != "GET" or "text/html" not in pide.get("Accept", ""):
                super().send_error(code, message, explain)
                return
            self.log_error("code %d, message %s", code, message)
            cuerpo = panel_html.pagina_error(int(code), message).encode()
            self._mandar(cuerpo, "text/html; charset=utf-8", estado=int(code))

        def do_GET(self) -> None:
            ruta = self.path.split("?")[0]
            # El manifiesto y los iconos, sin clave: no dicen nada de tu cartera.
            nombre = ruta.removeprefix("/app").lstrip("/")
            if nombre in ESTATICOS:
                self._mandar(*ESTATICOS[nombre](self.path))
                return
            if app and ruta == "/app":
                self._mandar(panel_html.APP.encode(), "text/html; charset=utf-8")
                return
            if app and ruta == "/app/panel":
                if not panel.sesion_valida(self.path, secreto, time.time()):
                    self.send_error(403, "La sesión ha caducado: vuelve a /panel")
                    return
                self._pagina("/")
                return
            if ruta == "/ver":
                self._enlace()
                return
            if ruta == "/ver.png":
                self._imagen_enlace()
                return
            descargas = {
                "/movimientos.csv": self._movimientos,
                "/movimientos.html": self._todos,
                "/fechas.ics": self._fechas,
            }
            if descargar := descargas.get(ruta.removeprefix("/app")):
                # Desde Telegram no hay clave: vale la sesión que dio /app/entrar.
                desde_app = app and panel.sesion_valida(self.path, secreto, time.time())
                con_clave = clave and panel.acceso(self.path, clave)
                if cerrado and not (con_clave or desde_app):
                    self.send_error(403, "Falta la clave del panel")
                    return
                descargar()
                return
            if ruta not in ("/", "/api.json"):
                self.send_error(404)
                return
            if cerrado and not (clave and panel.acceso(self.path, clave)):
                self.send_error(403, "Falta la clave del panel")
                return
            self._pagina(ruta)

        def do_POST(self) -> None:
            if not app or self.path != "/app/entrar":
                self.send_error(404)
                return
            try:
                largo = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                largo = 0
            # La firma de Telegram ocupa poco: más que esto no es suya.
            if not 0 < largo <= 8192:
                self.send_error(400)
                return
            datos = self.rfile.read(largo).decode(errors="replace")
            quien = panel.usuario_telegram(datos, config.telegram_token, time.time())
            if quien is None or str(quien) != config.telegram_chat_id:
                self.send_error(403, "Este panel no es tuyo")
                return
            pase = json.dumps({"sesion": panel.sesion(secreto, time.time())})
            self._mandar(pase.encode(), "application/json")

        def _enlace(self) -> None:
            # Lo firma el bot con /enlace: no hace falta ni clave ni Telegram.
            if not panel.sesion_valida(self.path, enlaces, time.time(), "pase"):
                self.send_error(403, "Este enlace ha caducado o no vale")
                return
            # La pide el chat al pegar el enlace, con el mismo pase. Sin
            # PANEL_URL no sabría dar su dirección entera, y sin ella no vale.
            imagen = f"{app}/ver.png?{urlsplit(self.path).query}" if app else None
            try:
                cuerpo = pagina_enlace(
                    config, panel.caducidad(self.path, "pase"), imagen
                )
            except database.DatabaseError as e:
                logger.error("No se pudo montar el enlace: %s", e)
                self.send_error(500, "No se pudo leer la base de datos")
                return
            self._mandar(cuerpo.encode(), "text/html; charset=utf-8")

        def _imagen_enlace(self) -> None:
            if not panel.sesion_valida(self.path, enlaces, time.time(), "pase"):
                self.send_error(403, "Este enlace ha caducado o no vale")
                return
            try:
                png = imagen_enlace(config)
            except database.DatabaseError as e:
                logger.error("No se pudo hacer la imagen del enlace: %s", e)
                png = None
            if png is None:
                self.send_error(404)
                return
            self._mandar(png, "image/png")

        def _pagina(self, ruta: str) -> None:
            try:
                if ruta == "/api.json":
                    cuerpo = json_panel(config).encode()
                    tipo = "application/json; charset=utf-8"
                else:
                    cuerpo = pagina_panel(config, self.path).encode()
                    tipo = "text/html; charset=utf-8"
            except database.DatabaseError as e:
                logger.error("No se pudo montar el panel: %s", e)
                self.send_error(500, "No se pudo leer la base de datos")
                return
            self._mandar(cuerpo, tipo)

        def _movimientos(self) -> None:
            try:
                lista = database.get_movimientos(config.database_path, None)
            except database.DatabaseError as e:
                logger.error("No se pudo sacar el CSV del panel: %s", e)
                self.send_error(500, "No se pudo leer la base de datos")
                return
            self._mandar(
                exportar.movimientos_a_csv(lista, config.vs_currency),
                "text/csv; charset=utf-8",
                exportar.nombre_movimientos(date.today()),
            )

        def _todos(self) -> None:
            try:
                cuerpo = movimientos_panel(config)
            except database.DatabaseError as e:
                logger.error("No se pudieron sacar los movimientos: %s", e)
                self.send_error(500, "No se pudo leer la base de datos")
                return
            self._mandar(cuerpo.encode(), "text/html; charset=utf-8")

        def _fechas(self) -> None:
            try:
                todos = database.get_movimientos(config.database_path, None)
                # Todas, no solo las cinco que caben en la tarjeta.
                fechas = fechas_panel(_con_cambios(config), todos, None)
            except database.DatabaseError as e:
                logger.error("No se pudo sacar el calendario del panel: %s", e)
                self.send_error(500, "No se pudo leer la base de datos")
                return
            self._mandar(
                exportar.fechas_a_ics(fechas, datetime.now(timezone.utc)),
                "text/calendar; charset=utf-8",
                exportar.nombre_fechas(),
            )

        def _mandar(
            self, cuerpo: bytes, tipo: str, archivo: str = "", estado: int = 200
        ) -> None:
            menos = panel.comprimir(
                cuerpo, tipo, self.headers.get("Accept-Encoding", "")
            )
            self.send_response(estado)
            self.send_header("Content-Type", tipo)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Vary", "Accept-Encoding")
            if menos is not None:
                self.send_header("Content-Encoding", "gzip")
                cuerpo = menos
            self.send_header("Content-Length", str(len(cuerpo)))
            if archivo:
                self.send_header(
                    "Content-Disposition", f'attachment; filename="{archivo}"'
                )
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, formato: str, *args) -> None:
            logger.debug("Panel: " + formato, *args)

    # Sin --red, solo en este ordenador: así no hace falta clave.
    host = "0.0.0.0" if red else "127.0.0.1"
    try:
        servidor = ThreadingHTTPServer((host, puerto), Atender)
    except OSError as e:
        logger.error("No se pudo abrir el panel en el puerto %d: %s", puerto, e)
        return 1
    if red:
        logger.info(
            "Panel en tu red: http://%s:%d/?clave=(la de PANEL_CLAVE). "
            "Para el widget: /api.json?clave=... (Ctrl+C para pararlo)",
            ip_local(),
            servidor.server_address[1],
        )
    else:
        logger.info("Panel en http://127.0.0.1:%d (Ctrl+C para pararlo)", puerto)
    if app:
        logger.info("Desde Telegram: /panel abre %s/app", app)
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()
    return 0


def buscar_id(texto: str) -> int:
    """Imprime los ids de CoinGecko que encajan con lo que buscas."""
    try:
        resultados = coingecko.buscar(texto)
    except coingecko.CoinGeckoError as e:
        logger.error("No se pudo buscar: %s", e)
        return 1

    if not resultados:
        print(f"\nNo encuentro nada con '{texto}' en CoinGecko.\n")
        return 1

    print(f"\nResultados para '{texto}':\n")
    for m in resultados:
        rango = f"#{m['market_cap_rank']}" if m.get("market_cap_rank") else ""
        nombre = f"{m.get('name', '')} ({str(m.get('symbol', '')).upper()})"
        print(f"  {m['id']:<28} {nombre:<32} {rango}")

    print(f"\nEn WATCHLIST va el id, por ejemplo: {resultados[0]['id']}:%5\n")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Notificador de precios de cripto")
    parser.add_argument(
        "--test", action="store_true", help="manda un mensaje de prueba y sale"
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="vigila en bucle cada CHECK_INTERVAL segundos",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="manda un resumen de como van los precios y sale",
    )
    parser.add_argument(
        "--mute",
        metavar="TIEMPO",
        help="calla los avisos un rato (30m, 2h, 1d, 'hasta 8:00') y sale",
    )
    parser.add_argument("--unmute", action="store_true", help="vuelve a avisar y sale")
    parser.add_argument(
        "--history",
        metavar="CRIPTO",
        help="muestra el historico guardado de una cripto y sale",
    )
    parser.add_argument(
        "--buscar",
        metavar="TEXTO",
        help="busca el id de CoinGecko de una cripto (ej: btc) y sale",
    )
    parser.add_argument(
        "--panel",
        nargs="?",
        const=8000,
        type=int,
        metavar="PUERTO",
        help="abre el panel web en http://127.0.0.1:8000 (u otro puerto)",
    )
    parser.add_argument(
        "--red",
        action="store_true",
        help="con --panel, ábrelo a tu red de casa (pide PANEL_CLAVE en el .env)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="logs detallados")
    args = parser.parse_args()

    configurar_logs(args.verbose)

    # Antes de leer el .env: sirve justo para rellenarlo la primera vez.
    if args.buscar:
        return buscar_id(args.buscar)

    try:
        config = load_config()
    except ConfigError as e:
        logger.error("%s", e)
        return 1

    if args.test:
        return mensaje_de_prueba(config)

    try:
        database.init_db(config.database_path)
    except database.DatabaseError as e:
        logger.error("%s", e)
        return 1

    if args.history:
        return mostrar_historico(config, args.history)

    if args.panel:
        return servir_panel(config, args.panel, args.red)

    if args.mute:
        return silenciar(config, args.mute)

    if args.unmute:
        return quitar_silencio(config)

    if args.status:
        resultado = enviar_resumen(config)
        apuntar_consultas(config)
        return resultado

    # Recuperamos en que zona quedo cada cripto la ultima vez, asi no
    # repetimos avisos ya mandados aunque el programa se haya reiniciado.
    try:
        estado = database.load_state(config.database_path)
    except database.DatabaseError as e:
        logger.warning("No se pudo leer el estado anterior: %s", e)
        estado = {}

    logger.info(
        "Vigilando %d criptos en %s",
        len(_con_cambios(config).watchlist),
        config.vs_currency,
    )

    if args.loop:
        return ejecutar_bucle(config, estado)

    ejecutar_ciclo(config, estado)
    apuntar_consultas(config)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        # Ctrl+C es una salida normal, no un error: nada de traceback.
        logger.info("Parado por el usuario")
        sys.exit(0)
