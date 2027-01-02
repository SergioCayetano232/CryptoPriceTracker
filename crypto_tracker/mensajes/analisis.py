"""Los mensajes de los indicadores y del análisis de precios."""

import math
from datetime import date, datetime

from ..avisos.aviso_patron import EJEMPLO as EJEMPLO_PATRON
from ..avisos.aviso_semaforo import EJEMPLO as EJEMPLO_SEMAFORO
from ..avisos.aviso_semaforo import AvisoSemaforo
from ..avisos.aviso_supertrend import EJEMPLO as EJEMPLO_SUPERTREND
from ..avisos.aviso_supertrend import AvisoSupertrend
from ..avisos.direccion import EJEMPLO as EJEMPLO_DIRECCION
from ..avisos.direccion import Saldo, Vigilada, a_moneda, coin_id, es_eth, ver
from ..avisos.perdido import Perdido
from ..avisos.puntuales import CARTERA
from ..avisos.recordar import DIAS as DIAS_SEMANA
from ..indicadores.acelerador import SUAVE as SUAVE_ACELERADOR
from ..indicadores.acelerador import Acelerador
from ..indicadores.acumulacion import DIAS as DIAS_ACUMULACION
from ..indicadores.acumulacion import SEMANA as SEMANA_ACUMULACION
from ..indicadores.acumulacion import Acumulacion
from ..indicadores.adx import ATRAS as ATRAS_ADX
from ..indicadores.adx import PERIODO as PERIODO_ADX
from ..indicadores.adx import Adx
from ..indicadores.ahr999 import COMPRAR, ESPERAR, Ahr999
from ..indicadores.alligator import Alligator
from ..indicadores.alma import PERIODO as PERIODO_ALMA
from ..indicadores.alma import Alma
from ..indicadores.arcoiris import FRANJAS, Arcoiris
from ..indicadores.aroon import PERIODO as PERIODO_AROON
from ..indicadores.aroon import Aroon
from ..indicadores.asimetria import Asimetria
from ..indicadores.atr import PERIODO as PERIODO_ATR
from ..indicadores.atr import VECES as VECES_ATR
from ..indicadores.atr import Atr
from ..indicadores.awesome import LENTA as LENTA_AWESOME
from ..indicadores.awesome import RAPIDA as RAPIDA_AWESOME
from ..indicadores.awesome import Awesome
from ..indicadores.backtest import INICIAL as INICIAL_BACKTEST
from ..indicadores.backtest import Backtest
from ..indicadores.beta import POCO_JUNTAS, Beta
from ..indicadores.bollinger import PERIODO as PERIODO_BOLLINGER
from ..indicadores.bollinger import Bandas
from ..indicadores.bop import PERIODO as PERIODO_BOP
from ..indicadores.bop import Bop
from ..indicadores.caida import Caida
from ..indicadores.caidas import Caidas
from ..indicadores.cci import EXTREMO as EXTREMO_CCI
from ..indicadores.cci import FUERTE as FUERTE_CCI
from ..indicadores.cci import PERIODO as PERIODO_CCI
from ..indicadores.cci import Cci
from ..indicadores.chaikin import PERIODO as PERIODO_CHAIKIN
from ..indicadores.chaikin import Chaikin
from ..indicadores.chande import PERIODO as PERIODO_CHANDE
from ..indicadores.chande import SOBRECOMPRA as SOBRECOMPRA_CHANDE
from ..indicadores.chande import Chande
from ..indicadores.chandelier import PERIODO as PERIODO_CHANDELIER
from ..indicadores.chandelier import VECES as VECES_CHANDELIER
from ..indicadores.chandelier import Chandelier
from ..indicadores.ciclo import FONDO, TECHO
from ..indicadores.cme import Cme
from ..indicadores.cog import PERIODO as PERIODO_COG
from ..indicadores.cog import Cog
from ..indicadores.connors import ALTO as ALTO_CONNORS
from ..indicadores.connors import BAJO as BAJO_CONNORS
from ..indicadores.connors import RANGO as RANGO_CONNORS
from ..indicadores.connors import Connors
from ..indicadores.coppock import Coppock
from ..indicadores.correlacion import Correlacion, Matriz
from ..indicadores.cuando import Cuando
from ..indicadores.demarker import PERIODO as PERIODO_DEMARKER
from ..indicadores.demarker import SOBRECOMPRA as SOBRECOMPRA_DEMARKER
from ..indicadores.demarker import SOBREVENTA as SOBREVENTA_DEMARKER
from ..indicadores.demarker import DeMarker
from ..indicadores.despues import POCAS as POCAS_DESPUES
from ..indicadores.despues import Despues
from ..indicadores.diames import POCOS_MESES as POCOS_MESES_DIAMES
from ..indicadores.diames import DiasMes
from ..indicadores.diasemana import DiasSemana
from ..indicadores.disparidad import HISTORIA as HISTORIA_DISPARIDAD
from ..indicadores.disparidad import PERIODO as PERIODO_DISPARIDAD
from ..indicadores.disparidad import Disparidad
from ..indicadores.divergencia import Divergencia
from ..indicadores.dominancia import Dominancia
from ..indicadores.donchian import DIAS as DIAS_DONCHIAN
from ..indicadores.donchian import Donchian
from ..indicadores.dpo import PERIODO as PERIODO_DPO
from ..indicadores.dpo import RETRASO as RETRASO_DPO
from ..indicadores.dpo import Dpo
from ..indicadores.dvol import Dvol
from ..indicadores.elder import PERIODO as PERIODO_ELDER
from ..indicadores.elder import Elder
from ..indicadores.encima import Encima
from ..indicadores.eom import PERIODO as PERIODO_EOM
from ..indicadores.eom import Eom
from ..indicadores.estacional import MESES as MESES_ESTACIONAL
from ..indicadores.estacional import POCOS_AÑOS, Estacional
from ..indicadores.estocastico import ALTO as ALTO_ESTOCASTICO
from ..indicadores.estocastico import BAJO as BAJO_ESTOCASTICO
from ..indicadores.estocastico import PERIODO as PERIODO_ESTOCASTICO
from ..indicadores.estocastico import Estocastico
from ..indicadores.fibonacci import Fibonacci
from ..indicadores.finde import Finde
from ..indicadores.fisher import EXTREMO as EXTREMO_FISHER
from ..indicadores.fisher import Fisher
from ..indicadores.fractales import Fractales
from ..indicadores.frama import PERIODO as PERIODO_FRAMA
from ..indicadores.frama import Frama
from ..indicadores.fuerza import CORTA as CORTA_FUERZA
from ..indicadores.fuerza import LARGA as LARGA_FUERZA
from ..indicadores.fuerza import Fuerza
from ..indicadores.funding import Funding
from ..indicadores.guppy import LENTAS as LENTAS_GUPPY
from ..indicadores.guppy import RAPIDAS as RAPIDAS_GUPPY
from ..indicadores.guppy import Guppy
from ..indicadores.horas import Horas
from ..indicadores.hull import PERIODO as PERIODO_HULL
from ..indicadores.hull import Hull
from ..indicadores.hurst import RETARDOS as RETARDOS_HURST
from ..indicadores.hurst import Hurst
from ..indicadores.ichimoku import MEDIA as MEDIA_ICHIMOKU
from ..indicadores.ichimoku import Ichimoku
from ..indicadores.ift import CORTE as CORTE_IFT
from ..indicadores.ift import PERIODO as PERIODO_IFT
from ..indicadores.ift import Ift
from ..indicadores.impulso import MEDIA as MEDIA_IMPULSO
from ..indicadores.impulso import TIRA as TIRA_IMPULSO
from ..indicadores.impulso import Impulso
from ..indicadores.kama import RUIDO as RUIDO_KAMA
from ..indicadores.kama import Kama
from ..indicadores.kdj import PERIODO as PERIODO_KDJ
from ..indicadores.kdj import Kdj
from ..indicadores.keltner import PERIODO as PERIODO_KELTNER
from ..indicadores.keltner import PERIODO_ATR as PERIODO_ATR_KELTNER
from ..indicadores.keltner import VECES as VECES_KELTNER
from ..indicadores.keltner import VECES_SQUEEZE, Keltner
from ..indicadores.kimchi import Kimchi
from ..indicadores.klinger import Klinger
from ..indicadores.kst import Kst
from ..indicadores.laguerre import ALTO as ALTO_LAGUERRE
from ..indicadores.laguerre import BAJO as BAJO_LAGUERRE
from ..indicadores.laguerre import GAMMA as GAMMA_LAGUERRE
from ..indicadores.laguerre import Laguerre
from ..indicadores.lateral import LADO as LADO_LATERAL
from ..indicadores.lateral import PERIODO as PERIODO_LATERAL
from ..indicadores.lateral import TENDENCIA as TENDENCIA_LATERAL
from ..indicadores.lateral import Lateral
from ..indicadores.longshort import LongShort
from ..indicadores.longshort import lectura as lectura_longshort
from ..indicadores.macd import LENTA, RAPIDA, Macd
from ..indicadores.macd import SEÑAL as SEÑAL_MACD
from ..indicadores.masa import ALTO as ALTO_MASA
from ..indicadores.masa import VUELTA as VUELTA_MASA
from ..indicadores.masa import Masa
from ..indicadores.maximo import hace
from ..indicadores.maxpain import MaxPain, Vencimiento
from ..indicadores.mayer import BURBUJA, Mayer
from ..indicadores.mcginley import PERIODO as PERIODO_MCGINLEY
from ..indicadores.mcginley import McGinley
from ..indicadores.media import lado_de_todas
from ..indicadores.mejor import Extremo
from ..indicadores.mejoresdias import MejoresDias
from ..indicadores.mercado import grande
from ..indicadores.mfi import PERIODO as PERIODO_MFI
from ..indicadores.mfi import SOBRECOMPRA as SOBRECOMPRA_MFI
from ..indicadores.mfi import SOBREVENTA as SOBREVENTA_MFI
from ..indicadores.mfi import Mfi
from ..indicadores.normal import Normal
from ..indicadores.nvi import DIAS as DIAS_NVI
from ..indicadores.nvi import MEDIA as MEDIA_NVI
from ..indicadores.nvi import Nvi
from ..indicadores.obv import DIAS as DIAS_OBV
from ..indicadores.obv import Obv
from ..indicadores.oi import Interes, lectura
from ..indicadores.paciencia import Paciencia
from ..indicadores.patron import Patron, Patrones
from ..indicadores.pfe import PERIODO as PERIODO_PFE
from ..indicadores.pfe import RECTO as RECTO_PFE
from ..indicadores.pfe import Pfe
from ..indicadores.pgo import PERIODO as PERIODO_PGO
from ..indicadores.pgo import SALIDA as SALIDA_PGO
from ..indicadores.pgo import Pgo
from ..indicadores.picycle import PiCycle
from ..indicadores.pivotes import Camarilla, Pivotes
from ..indicadores.pmo import Pmo
from ..indicadores.ppo import Ppo
from ..indicadores.premium import Premium
from ..indicadores.probabilidad import Probabilidad
from ..indicadores.profundidad import Profundidad
from ..indicadores.pvo import DIAS_PRECIO as DIAS_PRECIO_PVO
from ..indicadores.pvo import Pvo
from ..indicadores.pvt import DIAS as DIAS_PVT
from ..indicadores.pvt import Pvt
from ..indicadores.qqe import Qqe
from ..indicadores.qstick import PERIODO as PERIODO_QSTICK
from ..indicadores.qstick import Qstick
from ..indicadores.racha import Racha
from ..indicadores.rango import Rango, barra
from ..indicadores.ratio import Ratio
from ..indicadores.ravi import CORTA as CORTA_RAVI
from ..indicadores.ravi import LARGA as LARGA_RAVI
from ..indicadores.ravi import TENDENCIA as TENDENCIA_RAVI
from ..indicadores.ravi import Ravi
from ..indicadores.regresion import ANCHO as ANCHO_REGRESION
from ..indicadores.regresion import Regresion
from ..indicadores.rmi import MOMENTO as MOMENTO_RMI
from ..indicadores.rmi import SOBRECOMPRA as SOBRECOMPRA_RMI
from ..indicadores.rmi import SOBREVENTA as SOBREVENTA_RMI
from ..indicadores.rmi import Rmi
from ..indicadores.roc import Roc
from ..indicadores.rsi import PERIODO, SOBRECOMPRA, SOBREVENTA, Rsi, hasta_zona
from ..indicadores.rvi import PERIODO as PERIODO_RVI
from ..indicadores.rvi import Rvi
from ..indicadores.rwi import PERIODO as PERIODO_RWI
from ..indicadores.rwi import Rwi
from ..indicadores.sar import PASO as PASO_SAR
from ..indicadores.sar import TOPE as TOPE_SAR
from ..indicadores.sar import Sar
from ..indicadores.semaforo import AMBAR, VERDE, Voto
from ..indicadores.smi import PERIODO as PERIODO_SMI
from ..indicadores.smi import SOBRECOMPRA as SOBRECOMPRA_SMI
from ..indicadores.smi import Smi
from ..indicadores.sobres import MAXIMO as MAXIMO_SOBRES
from ..indicadores.sobres import PERIODO as PERIODO_SOBRES
from ..indicadores.sobres import Sobres
from ..indicadores.soporte import Nivel, Soportes
from ..indicadores.stc import ALTO as ALTO_STC
from ..indicadores.stc import BAJO as BAJO_STC
from ..indicadores.stc import Stc
from ..indicadores.stochrsi import ALTO as ALTO_STOCHRSI
from ..indicadores.stochrsi import BAJO as BAJO_STOCHRSI
from ..indicadores.stochrsi import StochRsi
from ..indicadores.sube import Subida
from ..indicadores.suelo import Suelo
from ..indicadores.supertrend import PERIODO as PERIODO_SUPERTREND
from ..indicadores.supertrend import VECES as VECES_SUPERTREND
from ..indicadores.supertrend import Supertrend
from ..indicadores.t3 import FACTOR as FACTOR_T3
from ..indicadores.t3 import PERIODO as PERIODO_T3
from ..indicadores.t3 import T3
from ..indicadores.td import NUEVE as NUEVE_TD
from ..indicadores.td import Td
from ..indicadores.tema import PERIODO as PERIODO_TEMA
from ..indicadores.tema import Tema
from ..indicadores.trix import PERIODO as PERIODO_TRIX
from ..indicadores.trix import Trix
from ..indicadores.tsi import CORTO as CORTO_TSI
from ..indicadores.tsi import LARGO as LARGO_TSI
from ..indicadores.tsi import SOBRECOMPRA as SOBRECOMPRA_TSI
from ..indicadores.tsi import Tsi
from ..indicadores.ulcer import DURA as DURA_ULCER
from ..indicadores.ulcer import TRANQUILA as TRANQUILA_ULCER
from ..indicadores.ulcer import Ulcer
from ..indicadores.ultimate import SOBRECOMPRA as SOBRECOMPRA_UO
from ..indicadores.ultimate import SOBREVENTA as SOBREVENTA_UO
from ..indicadores.ultimate import Ultimate
from ..indicadores.verdes import Verdes
from ..indicadores.vhf import ANTES as ANTES_VHF
from ..indicadores.vhf import PERIODO as PERIODO_VHF
from ..indicadores.vhf import Vhf
from ..indicadores.vidya import IMPULSO as IMPULSO_VIDYA
from ..indicadores.vidya import PERIODO as PERIODO_VIDYA
from ..indicadores.vidya import Vidya
from ..indicadores.vortex import PERIODO as PERIODO_VORTEX
from ..indicadores.vortex import Vortex
from ..indicadores.vwap import Vwap
from ..indicadores.vwma import PERIODO as PERIODO_VWMA
from ..indicadores.vwma import Vwma
from ..indicadores.wavetrend import SENAL_ABAJO as SENAL_ABAJO_WAVETREND
from ..indicadores.wavetrend import SENAL_ARRIBA as SENAL_ARRIBA_WAVETREND
from ..indicadores.wavetrend import SOBRECOMPRA as SOBRECOMPRA_WAVETREND
from ..indicadores.wavetrend import SOBREVENTA as SOBREVENTA_WAVETREND
from ..indicadores.wavetrend import WaveTrend
from ..indicadores.williams import PERIODO as PERIODO_WILLIAMS
from ..indicadores.williams import SOBRECOMPRA as SOBRECOMPRA_WILLIAMS
from ..indicadores.williams import SOBREVENTA as SOBREVENTA_WILLIAMS
from ..indicadores.williams import Williams
from ..indicadores.zigzag import ZigZag
from ..indicadores.zlema import PERIODO as PERIODO_ZLEMA
from ..indicadores.zlema import RETRASO as RETRASO_ZLEMA
from ..indicadores.zlema import Zlema
from ..indicadores.zonas import Zonas
from ..informes.mes import MESES as NOMBRES_MESES
from ..informes.tarjeta import Tarjeta
from ..inversion.alfa import Alfa
from ..inversion.calmar import Calmar
from ..inversion.doble import Cartera as CarteraDoble
from ..inversion.equilibrio import Cartera, Equilibrio
from ..inversion.futuro import Futuro
from ..inversion.mitad import Cartera as CarteraMitad
from ..inversion.movimientos import texto_cantidad
from ..inversion.omega import Omega
from ..inversion.rebalanceo import EJEMPLO as EJEMPLO_REBALANCEO
from ..inversion.rebalanceo import Compra, Paso
from ..inversion.reparto import OTRAS, Trozo, demasiado
from ..inversion.sharpe import Sharpe
from ..nucleo.periodo import nombre as nombre_periodo
from ..nucleo.telegram import escape
from .base import (
    BARRAS_MOVIL,
    MINIMO_BARRAS,
    POR_BTC,
    SIMBOLOS,
    _barra_progreso,
    _decimal,
    _es,
    _flecha,
    _nombre,
    _num,
    _pct,
    _signo,
    _veces,
    muestrear,
    sparkline,
)


def formatear_conversion(
    dinero: float,
    cripto: float,
    coin_id: str,
    precio: float,
    desde_dinero: bool,
    currency: str,
    sats: bool = False,
    variacion: float | None = None,
) -> str:
    """Respuesta de /convertir. Lo que escribiste va primero."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    lado_dinero = f"{simbolo}{_num(dinero)}"
    lado_cripto = _cripto(cripto, nombre, sats)
    if desde_dinero:
        linea = f"{lado_dinero} = <b>{lado_cripto}</b>"
    else:
        linea = f"{lado_cripto} = <b>{lado_dinero}</b>"
    texto = f"💱 {linea}\n<i>1 {nombre} = {simbolo}{_num(precio)}"
    if sats:
        texto += f" · 1 sat = {simbolo}{_num(precio / POR_BTC)}"
        texto += f"\n{_cripto(cripto, nombre, False)}"
    texto += "</i>"
    # Si escribes dinero, lo que cambia es la cripto que te dan, no lo que vale.
    if variacion is None or desde_dinero:
        return texto
    antes = dinero / (1 + variacion / 100)
    return (
        f"{texto}\nHace 24 h valía {simbolo}{_num(antes)}  "
        f"{_flecha(variacion)} {variacion:+.2f}%"
    )


def _cripto(cantidad: float, nombre: str, sats: bool) -> str:
    """'0,05 Bitcoin', o '5.000.000 sats' si va en satoshis."""
    if sats:
        return f"{texto_cantidad(round(cantidad * POR_BTC))} sats"
    return f"{texto_cantidad(cantidad)} {nombre}"


def formatear_cambio(
    cantidad: float,
    coin_id: str,
    resultado: float,
    hacia: str,
    precios: tuple[float, float],
    currency: str,
    sats: bool = False,
    hacia_sats: bool = False,
) -> str:
    """Respuesta de /convertir de una cripto a otra."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    otra = escape(hacia.replace("-", " ").title())
    # Al revés también, que "1 BTC son 32 ETH" se entiende mejor que 0,03.
    return (
        f"💱 {_cripto(cantidad, nombre, sats)} = "
        f"<b>{_cripto(resultado, otra, hacia_sats)}</b>\n"
        f"<i>1 {otra} = {texto_cantidad(precios[1] / precios[0])} {nombre}\n"
        f"1 {nombre} = {simbolo}{_num(precios[0])} · "
        f"1 {otra} = {simbolo}{_num(precios[1])}</i>"
    )


def formatear_media(
    coin_id: str, ahora: float, medias: dict[int, float | None], currency: str
) -> str:
    """Respuesta de /media. medias va de los días de la ventana a su media."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    lineas = [f"📐 <b>{nombre}</b>  ahora {simbolo}{_num(ahora)}", ""]
    for dias, media in medias.items():
        if media is None:
            lineas.append(
                f"Media de {dias} días  <i>no tengo tantos días guardados</i>"
            )
            continue
        diferencia = (ahora / media - 1) * 100
        lado = "por encima" if diferencia >= 0 else "por debajo"
        lineas.append(
            f"Media de {dias} días  {simbolo}{_num(media)}  "
            f"{_flecha(diferencia)} {diferencia:+.2f}% {lado}"
        )
    lado = lado_de_todas(ahora, medias)
    if lado is not None:
        lineas.append(
            "\n🟢 Por encima de todas: va hacia arriba"
            if lado
            else "\n🔴 Por debajo de todas: va hacia abajo"
        )
    lineas.append("\n<i>Con el precio del final de cada día</i>")
    return "\n".join(lineas)


def formatear_racha(
    coin_id: str,
    r: Racha,
    currency: str,
    record: int | None = None,
    desde: date | None = None,
) -> str:
    """Respuesta de /racha. record es la más larga hacia ese lado desde ese día."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    cartera = coin_id == CARTERA
    nombre = "Tu cartera" if cartera else escape(coin_id.replace("-", " ").title())
    hacia = "subiendo" if r.sube else "bajando"
    dias = "1 día" if r.dias == 1 else f"{r.dias} días"
    # Si los datos se acaban antes que la racha, puede ser más larga.
    cuantos = dias if r.entera else f"al menos {dias}"
    texto = (
        f"{_flecha(r.cambio)} <b>{nombre}</b> lleva <b>{cuantos}</b> "
        f"{'' if r.dias == 1 else 'seguidos '}{hacia}, contando hoy\n"
        f"{r.cambio:+.2f}% desde el {r.desde:%d/%m}: "
        f"{simbolo}{_num(r.antes)} → {simbolo}{_num(r.ahora)}\n"
    )
    if r.dias > 1:
        texto += f"De media, {r.al_dia:+.2f}% al día\n"
    # Si no sé dónde empieza la de ahora, compararla con otra no vale.
    if r.entera and record and desde:
        if record <= r.dias:
            texto += f"🏆 Es la más larga {hacia} desde el {desde:%d/%m}\n"
        else:
            texto += (
                f"La más larga {hacia} desde el {desde:%d/%m} fue de {record} días\n"
            )
    if cartera:
        return texto + "<i>Con lo que tienes hoy, al precio del final de cada día</i>"
    return texto + "<i>Con el precio del final de cada día</i>"


def formatear_rsi(coin_id: str, r: Rsi, currency: str) -> str:
    """Respuesta de /rsi."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    if r.valor >= SOBRECOMPRA:
        zona = "🔥 <b>Sobrecomprada</b>: ha subido mucho y rápido, suele frenar"
    elif r.valor <= SOBREVENTA:
        zona = "🧊 <b>Sobrevendida</b>: ha bajado mucho y rápido, suele rebotar"
    else:
        zona = "😐 <b>Neutral</b>: ni pasada de subidas ni de bajadas"
        puntos, arriba = hasta_zona(r.valor)
        cuantos = "menos de 1 punto" if puntos < 1 else f"{puntos:.0f} puntos"
        zona += (
            f"\nLe faltan {cuantos} para "
            f"{'sobrecomprada' if arriba else 'sobrevendida'}"
        )

    texto = (
        f"📊 <b>{nombre}</b>, RSI de {PERIODO} días: <b>{r.valor:.0f}</b>\n"
        f"<code>0 {barra(r.valor)} 100</code>\n"
        f"{zona}\n"
        f"{_rsi_antes(r)}\n"
        f"Ahora {simbolo}{_num(r.ahora)}\n"
        f"<i>Por encima de {SOBRECOMPRA} se dice sobrecomprada; por debajo de "
        f"{SOBREVENTA}, sobrevendida. Con el precio del final de cada día</i>"
    )
    # El suavizado tarda en asentarse: con pocos días no cuadra con las webs.
    if r.dias < 30:
        texto += (
            f"\n<i>Con solo {r.dias} días puede salir algo distinto que en otras "
            "webs.</i>"
        )
    return texto


def formatear_divergencia(coin_id: str, d: Divergencia, currency: str) -> str:
    """Respuesta de /divergencia."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    texto = f"🔀 <b>{nombre}</b>, el precio contra el RSI\n\n"

    if d.par is None:
        texto += "✅ <b>Sin divergencia</b>: "
        if d.pares:
            texto += "el precio y el RSI no se llevan la contraria\n"
        else:
            texto += "no hay dos máximos ni dos mínimos recientes que comparar\n"
    elif d.par.maximos:
        texto += (
            "⚠️ <b>Divergencia a la baja</b>: ha hecho un máximo más alto, pero con "
            "menos fuerza. La subida puede estar cansándose\n"
        )
    else:
        texto += (
            "🌱 <b>Divergencia al alza</b>: ha hecho un mínimo más bajo, pero con "
            "menos fuerza. La caída puede estar cansándose\n"
        )

    for par in [d.par] if d.par else d.pares:
        texto += f"\n<b>Sus dos últimos {'máximos' if par.maximos else 'mínimos'}</b>\n"
        for pico in (par.antes, par.ahora):
            texto += (
                f"{pico.dia:%d/%m}  {simbolo}{_num(pico.precio)} · RSI {pico.rsi:.0f}\n"
            )

    texto += f"\nEl RSI de hoy: {d.rsi:.0f}\n"
    if d.sin_cerrar:
        texto += "<i>El último es de estos días: aún puede cambiar.</i>\n"
    return texto + (
        "<i>Es una pista, no una señal: muchas veces el precio sigue igual. Con el "
        "precio del final de cada día</i>"
    )


PATRONES = {
    "martillo": (
        "🔨",
        "Martillo",
        "cayó mucho y lo recuperó casi todo, y venía bajando: puede rebotar",
    ),
    "colgado": (
        "🪢",
        "Hombre colgado",
        "como un martillo, pero venía subiendo: puede estar cansándose",
    ),
    "martillo_invertido": (
        "⛏️",
        "Martillo invertido",
        "subió y no aguantó arriba, pero venía bajando: ya hay quien compra",
    ),
    "fugaz": (
        "🌠",
        "Estrella fugaz",
        "subió y lo perdió casi todo, y venía subiendo: puede darse la vuelta",
    ),
    "envolvente_alza": (
        "🟢",
        "Envolvente alcista",
        "se come entera la vela roja de antes, y venía bajando: puede subir",
    ),
    "envolvente_baja": (
        "🔴",
        "Envolvente bajista",
        "se come entera la vela verde de antes, y venía subiendo: puede bajar",
    ),
    "doji": ("➕", "Doji", "acabó donde empezó: nadie manda, hay dudas"),
}


def formatear_patrones(coin_id: str, p: Patrones, cada: int) -> str:
    """Respuesta de /patron."""
    nombre = escape(coin_id.replace("-", " ").title())
    diarias = cada == 24
    texto = f"🕯️ <b>{nombre}</b>, velas de {'un día' if diarias else f'{cada} horas'}\n"
    for x in p.lista:
        icono, titulo, dice = PATRONES[x.clave]
        cuando = f"{x.vela.inicio:%d/%m}" if diarias else f"{x.vela.inicio:%d/%m %H:%M}"
        desde = (p.ahora / x.vela.cierre - 1) * 100
        texto += (
            f"\n{icono} <b>{titulo}</b> · {cuando}\n"
            f"{dice[0].upper()}{dice[1:]}\n"
            f"<i>Desde entonces: {_flecha(desde)} {_es(f'{desde:+.1f}')}%</i>\n"
        )
    if not p.lista:
        cuantas = (
            f"las {p.miradas} últimas cerradas"
            if p.miradas > 1
            else "la última cerrada"
        )
        texto += f"\nNada en {cuantas}: ni martillos, ni envolventes, ni dojis\n"
    return texto + (
        "\n<i>Son pistas, no señales: fallan mucho. Solo miro velas ya cerradas, con "
        "los precios que guarda el bot</i>"
    )


def formatear_patron_puesto(coin_id: str) -> str:
    """Respuesta al poner /patron btc avisa."""
    return (
        f"🔔 Te aviso cuando <b>{_nombre(coin_id)}</b> cierre un día con un "
        "martillo, una envolvente, un doji...\n"
        "<i>Lo miro una vez al día, al acabar la vela.</i>\n"
        f"Para quitarlo: /patron {escape(coin_id)} avisa no"
    )


def formatear_avisos_patron(coin_ids: list[str]) -> str:
    """/patron avisa a secas: las que tienes puestas."""
    if not coin_ids:
        return f"No tienes ningún aviso de patrones. Ponlo así: {EJEMPLO_PATRON}"
    return "\n".join(
        [
            "🕯️ <b>Avisos de patrones</b>",
            "",
            *(_nombre(c) for c in coin_ids),
            "",
            "<i>Para quitar uno: /patron btc avisa no</i>",
        ]
    )


def formatear_aviso_patron(coin_id: str, p: Patron, currency: str) -> str:
    """El aviso de que la vela de ayer cerró con un dibujo conocido."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    icono, titulo, dice = PATRONES[p.clave]
    cambio = (p.vela.cierre / p.vela.apertura - 1) * 100
    return (
        f"{icono} <b>{_nombre(coin_id)}</b>, vela de ayer: <b>{titulo}</b>\n"
        f"{dice[0].upper()}{dice[1:]}\n"
        f"Cerró a {simbolo}{_num(p.vela.cierre)} ({_es(f'{cambio:+.1f}')}% en el día)\n"
        f"<i>Es una pista, no una señal: falla mucho. Más en /patron "
        f"{escape(coin_id)}</i>"
    )


def _rsi_antes(r: Rsi) -> str:
    if r.hace_semana is None:
        return ""
    antes, ahora = round(r.hace_semana), round(r.valor)
    if antes == ahora:
        return "Igual que hace una semana\n"
    rumbo = "subiendo ↗️" if ahora > antes else "bajando ↘️"
    return f"Hace una semana {antes}, va {rumbo}\n"


def _opciones(parte: float) -> str:
    # Ni 0 ni 100: con esto no se puede estar seguro de nada.
    if parte < 0.01:
        return "menos de un 1%"
    if parte > 0.99:
        return "más de un 99%"
    return f"un {parte * 100:.0f}%"


def formatear_probabilidad(coin_id: str, p: Probabilidad, currency: str) -> str:
    """Respuesta de /probabilidad."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    objetivo = f"{simbolo}{_num(p.objetivo)}"
    plazo = "un día" if p.dias == 1 else f"{_pct(p.dias)} días"
    que = "subir" if p.falta > 0 else "bajar"
    otros = " · ".join(
        f"{'un año' if dias == 365 else f'{dias} días'}, "
        f"{_opciones(parte).removeprefix('un ')}"
        for dias, parte in p.otros
    )
    return "\n".join(
        [
            f"🎲 <b>¿{_nombre(coin_id)} a {objetivo} en {plazo}?</b>",
            f"Ahora {simbolo}{_num(p.ahora)}: tendría que {que} un "
            f"{_decimal(abs(p.falta))}%",
            "",
            f"🎯 Que lo toque: <b>{_opciones(p.toca)}</b>",
            f"🏁 Que acabe el plazo ahí o más allá: {_opciones(p.acaba)}",
            "",
            f"Con otro plazo, que lo toque: {otros}",
            "",
            f"<i>Según lo que se ha movido en los últimos {p.contados} días, un "
            f"{_decimal(p.al_dia)}% al día, y sin contar con que vaya a subir ni a "
            "bajar. No es una predicción: una noticia gorda se lo salta</i>",
        ]
    )


def formatear_encima(coin_id: str, e: Encima, currency: str) -> str:
    """Respuesta de /encima."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre, objetivo = _nombre(coin_id), f"{simbolo}{_num(e.objetivo)}"
    dias = _veces(e.contados, "día", "días")
    if not e.encima:
        cabecera = f"📐 <b>{nombre}</b> no ha cerrado ningún día por encima de "
        cabecera += f"<b>{objetivo}</b>"
    elif e.encima == e.contados:
        cabecera = f"📐 <b>{nombre}</b> ha cerrado todos los días por encima de "
        cabecera += f"<b>{objetivo}</b>"
    else:
        cerrado = _veces(e.encima, "día", "días")
        cabecera = (
            f"📐 <b>{nombre}</b> ha cerrado <b>{cerrado} de {e.contados}</b> por "
            f"encima de <b>{objetivo}</b>, {_de_cada(e.parte)}"
        )
    texto = [cabecera, ""]
    if e.larga is not None and e.encima < e.contados:
        r = e.larga
        cuando = (
            f"el {r.desde:%d/%m/%y}"
            if r.dias == 1
            else f"del {r.desde:%d/%m/%y} al {r.hasta:%d/%m/%y}"
        )
        seguidos = _veces(r.dias, "día", "días seguidos")
        texto.append(f"🏅 La racha más larga: <b>{seguidos}</b>, {cuando}")
    flecha, lado = ("🔺", "encima") if e.arriba else ("🔻", "debajo")
    lleva = _veces(e.ahora.dias, "día", "días seguidos")
    texto.append(f"{flecha} Ahora lleva {lleva} cerrando por {lado}")
    texto += [
        "",
        f"<i>Son los cierres de {dias}, desde el {e.desde:%d/%m/%Y} y sin contar hoy. "
        "Sale de lo guardado</i>",
    ]
    return "\n".join(texto)


ANCHO_ZONA = 10


def formatear_zonas(coin_id: str, z: Zonas, currency: str) -> str:
    """Respuesta de /zonas."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    mayor = z.mayor
    # Los límites son redondos: solo los decimales que hagan falta.
    paso = mayor.hasta - mayor.desde
    decimales = next(
        (d for d in range(12) if abs(round(paso, d) / paso - 1) < 1e-6), 12
    )

    def limite(valor: float) -> str:
        texto = f"{valor:,.{decimales}f}"
        return texto.replace(",", "@").replace(".", ",").replace("@", ".")

    nombres = [f"{limite(s.desde)}-{limite(s.hasta)}" for s in z.zonas]
    ancho = max(map(len, nombres))
    lineas = []
    # La más cara arriba, como en una gráfica.
    for nombre, s in reversed(list(zip(nombres, z.zonas, strict=True))):
        barra_ = "█" * round(s.dias / mayor.dias * ANCHO_ZONA)
        if s.dias and not barra_:
            barra_ = "▏"
        aqui = " ◀" if z.es_la_de_ahora(s) else ""
        lineas.append(
            f"{nombre:>{ancho}} {barra_}{' ' if barra_ else ''}{s.dias}{aqui}"
        )

    entre = f"{simbolo}{limite(mayor.desde)} y {simbolo}{limite(mayor.hasta)}"
    texto = [
        f"🧱 Donde más ha estado <b>{_nombre(coin_id)}</b>: entre <b>{entre}</b>",
        f"{_veces(mayor.dias, 'día', 'días')} de {z.contados}, "
        f"{_de_cada(mayor.dias / z.contados * 100)}",
        "",
        "<code>" + "\n".join(lineas) + "</code>",
        "",
    ]
    ahora = f"Ahora, a <b>{simbolo}{_num(z.ahora)}</b>,"
    if z.ahora >= z.zonas[-1].hasta:
        texto.append(f"🔺 {ahora} está por encima de todas")
    elif z.ahora < z.zonas[0].desde:
        texto.append(f"🔻 {ahora} está por debajo de todas")
    elif not z.debajo:
        texto.append(f"📍 {ahora} está más barata que en todos esos días")
    elif z.debajo == z.contados:
        texto.append(f"📍 {ahora} está más cara que en todos esos días")
    else:
        parte = _de_cada(z.debajo / z.contados * 100)
        texto.append(f"📍 {ahora} está más cara que {parte} de esos días")
    texto += [
        "",
        f"<i>Con el precio al final de cada día, desde el {z.primero:%d/%m/%Y} y sin "
        "contar hoy. Dice dónde ha estado, no adónde va</i>",
    ]
    return "\n".join(texto)


def _de_cada(parte: float) -> str:
    return "menos de un 1%" if parte < 1 else f"un {min(99, round(parte))}%"


def formatear_cuando(
    coin_id: str, c: Cuando, currency: str, ahora: datetime | None = None
) -> str:
    """Respuesta de /cuando."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    objetivo = f"{simbolo}{_num(c.objetivo)}"

    if c.objetivo == c.ahora:
        return f"🔎 <b>{nombre}</b> está justo a ese precio ahora, {objetivo}"
    if c.cuando is None:
        return (
            f"🔎 <b>{nombre}</b> no ha {'bajado' if c.por_debajo else 'subido'} "
            f"a {objetivo} desde el {c.desde.astimezone():%d/%m}, que es desde cuando "
            f"tengo precios\n"
            f"Lo más {'bajo' if c.por_debajo else 'alto'}, {simbolo}{_num(c.extremo)}. "
            f"Ahora {simbolo}{_num(c.ahora)}\n"
            f"Tendría que {'bajar' if c.por_debajo else 'subir'} un "
            f"<b>{abs(c.falta):.2f}%</b> para llegar"
        )

    momento = c.cuando.astimezone()
    cuanto = hace(c.cuando, ahora or datetime.now(momento.tzinfo))
    # Si fue hoy, la hora dice más que la fecha.
    fecha = f"hoy a las {momento:%H:%M}" if cuanto == "hoy" else f"el {momento:%d/%m}"
    texto = (
        f"🔎 La última vez que <b>{nombre}</b> estuvo a <b>{objetivo}</b> o "
        f"{'menos' if c.por_debajo else 'más'} fue <b>{fecha}</b>"
    )
    if cuanto != "hoy":
        texto += f", {cuanto}"
    return (
        texto + f"\nEntonces {simbolo}{_num(c.precio)}, ahora {simbolo}{_num(c.ahora)} "
        f"({c.cambio:+.2f}%)"
    )


def formatear_copia(lineas: list[str]) -> str:
    """Respuesta de /copia."""
    return (
        "📋 <b>Cómo está ahora, para pegar en el .env</b>\n\n"
        f"<code>{escape(chr(10).join(lineas))}</code>\n\n"
        "<i>Ya incluye lo que has cambiado por Telegram. Guárdalo por si cambias de "
        "servidor o se pierde la base de datos.</i>"
    )


def formatear_correlacion(una: str, otra: str, c: Correlacion, horas: float) -> str:
    """Respuesta de /correlacion."""
    nombres = [escape(x.replace("-", " ").title()) for x in (una, otra)]
    if c.valor >= 0.7:
        como = "van muy juntas"
    elif c.valor >= 0.4:
        como = "suelen ir juntas"
    elif c.valor > -0.4:
        como = "cada una va a lo suyo"
    else:
        como = "suelen ir al revés"
    valor = f"{c.valor:+.2f}".replace(".", ",")
    return (
        f"🔗 <b>{nombres[0]}</b> y <b>{nombres[1]}</b>, {nombre_periodo(horas)}\n\n"
        f"Correlación <b>{valor}</b>: {como}\n"
        f"<code>-1 {barra((c.valor + 1) * 50)} +1</code>\n\n"
        f"<i>Con {c.dias} días. +1 es que se mueven igual, 0 que no tienen nada que "
        "ver y -1 que una sube cuando la otra baja</i>"
    )


def _decimal_beta(valor: float) -> str:
    return f"{valor:.2f}".replace(".", ",")


def _como_beta(b: Beta) -> str:
    if b.correlacion < POCO_JUNTAS:
        return "va a lo suyo"
    if b.beta >= 1.2:
        return "más que bitcoin"
    if b.beta <= 0.8:
        return "menos que bitcoin"
    return "como bitcoin"


def formatear_beta(b: Beta, horas: float) -> str:
    """Respuesta de /beta con una sola."""
    nombre = _nombre(b.coin_id)
    texto = [f"🎢 <b>{nombre}</b> contra bitcoin, {nombre_periodo(horas)}", ""]
    if b.beta >= 0:
        texto.append(
            f"Beta <b>{_decimal_beta(b.beta)}</b>: cuando bitcoin se mueve un 1%, "
            f"{nombre} suele moverse un {_decimal_beta(b.beta)}% hacia el mismo lado"
        )
        caeria = f"{b.beta * 10:.0f}".replace(".", ",")
        texto.append(f"Si bitcoin cae un 10%, de media caería un {caeria}%")
    else:
        texto.append(
            f"Beta <b>{_decimal_beta(b.beta)}</b>: suele ir al revés que bitcoin"
        )
    correl = f"{b.correlacion:+.2f}".replace(".", ",")
    texto.append(f"Correlación {correl}")
    if b.correlacion < POCO_JUNTAS:
        texto.append(
            "⚠️ Se mueven tan poco juntas que la beta dice poco: lo suyo va por "
            "otro lado"
        )
    texto.append(
        f"<i>Con {b.dias} días. 1 es que se mueve lo mismo que bitcoin, 2 el doble "
        "y 0,5 la mitad. Sale de lo guardado y no gasta consultas</i>"
    )
    return "\n".join(texto)


def formatear_betas(lista: list[Beta], faltan: list[str], horas: float) -> str:
    """Respuesta de /beta a secas: todas las tuyas, de la que más a la que menos."""
    texto = [f"🎢 <b>Cuánto se mueven con bitcoin</b>, {nombre_periodo(horas)}", ""]
    for b in sorted(lista, key=lambda b: b.beta, reverse=True):
        texto.append(
            f"{_nombre(b.coin_id)}  <b>{_decimal_beta(b.beta)}</b> · {_como_beta(b)}"
        )
    if faltan:
        nombres = ", ".join(_nombre(c) for c in faltan)
        texto.append(f"<i>Sin días bastantes: {nombres}</i>")
    texto.append(
        "<i>1 es que se mueve lo mismo que bitcoin, 2 el doble y 0,5 la mitad. "
        "Con una sola, /beta sol, te cuento más</i>"
    )
    return "\n".join(texto)


def formatear_correlaciones(m: Matriz, horas: float) -> str:
    """Pie de /correlacion todas: lo que hay que mirar de la imagen."""
    pares = m.con_valor

    def par(a: str, b: str, v: float) -> str:
        valor = f"{v:+.2f}".replace(".", ",")
        return f"{_nombre(a)} y {_nombre(b)} ({valor})"

    lineas = [f"🔗 <b>Cómo se mueven juntas</b>, {nombre_periodo(horas)}", ""]
    lineas.append(f"Las que más: {par(*pares[0])}")
    if len(pares) > 1:
        lineas.append(f"Las que menos: {par(*pares[-1])}")
    media = m.media
    if media >= 0.7:
        como = "se mueven casi como una sola, tenerlas todas reparte poco el riesgo"
    elif media >= 0.4:
        como = "suelen ir juntas"
    else:
        como = "van bastante por libre"
    lineas += ["", f"De media {f'{media:+.2f}'.replace('.', ',')}: {como}"]

    medidas = {c for a, b, _ in pares for c in (a, b)}
    sin_datos = [c for c in m.ids if c not in medidas]
    if sin_datos:
        nombres = ", ".join(_nombre(c) for c in sin_datos)
        lineas.append(f"<i>Sin días suficientes para comparar: {nombres}</i>")
    return "\n".join(lineas)


def formatear_ratio(
    una: str, otra: str, r: Ratio, horas: float, barritas: bool = True
) -> str:
    """Respuesta de /ratio. Con la gráfica al lado, las barritas sobran."""
    n1, n2 = (escape(x.replace("-", " ").title()) for x in (una, otra))
    valores = [v for _, v in r.dias]
    texto = (
        f"⚖️ <b>{n1}</b> en <b>{n2}</b>, {nombre_periodo(horas)}\n\n"
        f"1 {n1} = <b>{_num(r.ahora)}</b> {n2}\n"
        f"{_flecha(r.cambio)} {r.cambio:+.2f}% desde el {r.desde:%d/%m} "
        f"({_num(r.antes)})\n"
    )
    if barritas and len(valores) >= MINIMO_BARRAS:
        texto += f"<code>{sparkline(muestrear(valores, BARRAS_MOVIL))}</code>\n"
    texto += f"Máximo {_num(r.maximo)} · Mínimo {_num(r.minimo)}\n"
    if r.posicion is not None:
        texto += (
            f"<code>mín {barra(r.posicion)} máx</code> al {r.posicion:.0f}% del rango\n"
        )
    texto += (
        f"\n<i>Si sube, a {n1} le ha ido mejor que a {n2}. "
        "Con el precio del final de cada día</i>"
    )
    return texto


# Con más, el mensaje ya no se lee de un vistazo, que es la idea.
MAX_PERDIDO = 8


def formatear_perdido(p: Perdido, currency: str, cuanto: str) -> str:
    """Lo que ha pasado mientras callaba. cuanto es el tiempo ya en texto."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = [f"👀 <b>Mientras callaba</b> ({cuanto})", ""]
    if not p.movidas:
        lineas.append("No guardé precios mientras callaba.")
    for m in p.movidas[:MAX_PERDIDO]:
        lineas.append(
            f"{_flecha(m.cambio)} <b>{_nombre(m.coin_id)}</b> {_signo(m.cambio)}: "
            f"de {simbolo}{_num(m.antes)} a {simbolo}{_num(m.ahora)} "
            f"<i>(entre {simbolo}{_num(m.minimo)} y {simbolo}{_num(m.maximo)})</i>"
        )
    if len(p.movidas) > MAX_PERDIDO:
        lineas.append(
            f"<i>y {len(p.movidas) - MAX_PERDIDO} más, que se movieron menos</i>"
        )
    if p.cartera is not None:
        lineas += ["", f"💼 Tu cartera: {_signo(p.cartera)}"]
    return "\n".join(lineas)


def formatear_tarjeta(t: Tarjeta) -> str:
    """El pie de /tarjeta, y lo que va solo si la imagen no sale."""
    lineas = ["🪪 <b>Tu tarjeta</b>, lista para reenviar"]
    if t.total is not None:
        lineas.append(f"{_signo(t.total)} sobre lo que has metido")
    if t.tramo is not None:
        lineas.append(f"{_signo(t.tramo)} en los {nombre_periodo(t.horas)}")
    if t.reparto:
        lineas.append(
            " · ".join(
                f"{'Otras' if r.coin_id == OTRAS else _nombre(r.coin_id)} {r.peso:.0f}%"
                for r in t.reparto
            )
        )
    lineas.append("<i>Solo lleva porcentajes: nadie ve cuánto tienes.</i>")
    return "\n".join(lineas)


def formatear_reparto(trozos: list[Trozo], total: float, currency: str) -> str:
    """Respuesta de /reparto, y el pie de su imagen."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = [f"🥧 <b>Tu cartera</b>: {simbolo}{_num(total)}", ""]
    for t in trozos:
        nombre = escape(t.coin_id.replace("-", " ").title())
        lineas.append(f"<b>{nombre}</b> {t.peso:.0f}% · {simbolo}{_num(t.valor)}")
    grande = demasiado(trozos)
    if grande:
        nombre = escape(grande.coin_id.replace("-", " ").title())
        lineas.append(
            f"\n⚖️ Más de la mitad es <b>{nombre}</b>. "
            "Si cae, lo notará toda la cartera."
        )
    return "\n".join(lineas)


def formatear_rebalanceo(
    pasos: list[Paso], total: float, currency: str, iguales: bool
) -> str:
    """Respuesta de /rebalanceo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    titulo = "a partes iguales" if iguales else "en tu reparto"
    lineas = [
        f"⚖️ <b>Para dejar tu cartera {titulo}</b>",
        f"Ahora vale {simbolo}{_num(total)}",
        "",
    ]
    for p in pasos:
        nombre = escape(p.coin_id.replace("-", " ").title())
        cambio = f"{p.peso:.0f}% → {p.objetivo:.0f}%"
        if not p.mover:
            lineas.append(f"✅ {nombre} ya está bien: {p.peso:.0f}%")
        elif not p.objetivo:
            lineas.append(
                f"💸 Vende toda la de {nombre}: {texto_cantidad(p.cantidad)}, "
                f"<b>{simbolo}{_num(p.ahora)}</b> · {cambio}"
            )
        else:
            verbo = "🛒 Compra" if p.mover > 0 else "💸 Vende"
            lineas.append(
                f"{verbo} <b>{simbolo}{_num(abs(p.mover))}</b> de {nombre} "
                f"({texto_cantidad(p.cantidad)}) · {cambio}"
            )
    if all(not p.mover for p in pasos):
        lineas = lineas[:2] + ["", "👌 Ya la tienes así, no hay nada que mover"]

    pie = "Al precio de ahora y sin contar comisiones."
    if iguales:
        pie += f" Para otro reparto: {EJEMPLO_REBALANCEO}"
    lineas += ["", f"<i>{pie}</i>"]
    return "\n".join(lineas)


def formatear_aportar(
    compras: list[Compra], dinero: float, clavarlo: float | None, currency: str
) -> str:
    """Respuesta de /aportar."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = [f"🧺 <b>Tus {simbolo}{_num(dinero)}, sin vender nada</b>", ""]
    for c in compras:
        lineas.append(
            f"🛒 <b>{simbolo}{_num(c.dinero)}</b> de {_nombre(c.coin_id)} "
            f"({texto_cantidad(c.cantidad)}) · {c.peso:.0f}% → {c.queda:.0f}%, "
            f"quieres {c.objetivo:.0f}%"
        )
    lineas.append("")
    if clavarlo is None:
        lineas.append(
            "Tienes alguna que no está en tu reparto: solo comprando no se va, "
            "pero cada vez pesa menos."
        )
    elif clavarlo <= dinero + 0.01:
        lineas.append("👌 Con esto te quedas justo en tu reparto.")
    else:
        lineas.append(
            f"Para dejarlo clavado sin vender harían falta {simbolo}{_num(clavarlo)}."
        )
    lineas.append(
        "<i>Al precio de ahora y sin comisiones. Sin vender, nada para Hacienda.</i>"
    )
    return "\n".join(lineas)


def formatear_fibonacci(
    coin_id: str,
    f: Fibonacci,
    horas: float,
    currency: str,
    desde: datetime | None = None,
) -> str:
    """Respuesta de /fibonacci. desde va si no hay precios de todo el tramo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    r = f.rango

    def pct(valor: float) -> str:
        return f"{valor:.1f}".replace(".", ",").removesuffix(",0") + "%"

    def precio(valor: float) -> str:
        return f"{simbolo}{_num(valor)}"

    alto = f"{precio(r.maximo)} ({r.cuando_maximo.astimezone():%d/%m})"
    bajo = f"{precio(r.minimo)} ({r.cuando_minimo.astimezone():%d/%m})"
    if f.subiendo:
        que = f"Subió de {bajo} a {alto}: hasta dónde podría corregir"
    else:
        que = f"Bajó de {alto} a {bajo}: hasta dónde podría rebotar"
    texto = [
        f"🌀 <b>{nombre}</b>: Fibonacci, {nombre_periodo(horas)}",
        que,
        "",
    ]

    puesto = False
    for n in f.niveles:
        if not puesto and n.precio < f.ahora:
            texto.append(f"👉 <b>Ahora {precio(f.ahora)}</b>")
            puesto = True
        extremo = ""
        if n.pct == 0:
            extremo = " · el máximo" if f.subiendo else " · el mínimo"
        elif n.pct == 100:
            extremo = " · el mínimo" if f.subiendo else " · el máximo"
        texto.append(f"{pct(n.pct)}: {precio(n.precio)}{extremo}")
    if not puesto:
        texto.append(f"👉 <b>Ahora {precio(f.ahora)}</b>")

    def nombre_nivel(n) -> str:
        if n.pct in (0, 100):
            return "el máximo" if n.precio == r.maximo else "el mínimo"
        return f"el {pct(n.pct)}"

    texto.append("")
    for emoji, donde, n in (
        ("🛟", "Por debajo", f.debajo),
        ("🧱", "Por encima", f.encima),
    ):
        if n:
            a = f"{(n.precio / f.ahora - 1) * 100:+.1f}".replace(".", ",")
            texto.append(
                f"{emoji} {donde}, {nombre_nivel(n)} ({precio(n.precio)}), a un {a}%"
            )
    texto.append(
        "<i>Los niveles entre el máximo y el mínimo donde muchos esperan que "
        "frene el precio, y por eso a veces frena. El que más se mira es el "
        "61,8%. Sale de lo guardado</i>"
    )
    if desde is not None:
        texto.append(f"<i>Solo tengo precios desde el {desde.astimezone():%d/%m}</i>")
    return "\n".join(texto)


def formatear_rango(
    coin_id: str,
    r: Rango,
    horas: float,
    currency: str,
    desde: datetime | None = None,
    ahora: datetime | None = None,
) -> str:
    """Respuesta de /rango. desde va si no hay precios de todo el tramo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    del_maximo = (r.ahora / r.maximo - 1) * 100
    del_minimo = (r.ahora / r.minimo - 1) * 100
    de_la_media = (r.ahora / r.media - 1) * 100

    def hace_cuanto(fecha: datetime) -> str:
        momento = fecha.astimezone()
        cuanto = hace(fecha, ahora or datetime.now(momento.tzinfo))
        return f"el {momento:%d/%m}{'' if cuanto == 'hoy' else ', ' + cuanto}"

    texto = (
        f"📏 <b>{nombre}</b>, {nombre_periodo(horas)}\n\n"
        f"Máximo {simbolo}{_num(r.maximo)}  <i>{hace_cuanto(r.cuando_maximo)}"
        f" · ahora {del_maximo:+.2f}%</i>\n"
        f"Mínimo {simbolo}{_num(r.minimo)}  <i>{hace_cuanto(r.cuando_minimo)}"
        f" · ahora {del_minimo:+.2f}%</i>\n"
        f"Media {simbolo}{_num(r.media)}  <i>ahora {de_la_media:+.2f}%</i>\n"
    )
    # Sin moverse sería un 0% que no dice nada; ya sale abajo.
    if r.posicion is not None:
        texto += f"<i>Del mínimo al máximo, {r.amplitud:+.2f}%</i>\n"
    texto += f"\nAhora <b>{simbolo}{_num(r.ahora)}</b>"
    if r.posicion is None:
        texto += "\n<i>No se ha movido nada en este tramo</i>"
    else:
        texto += (
            f", al {r.posicion:.0f}% del rango\n"
            f"<code>mín {barra(r.posicion)} máx</code>"
        )
    if desde is not None:
        cuando = desde.astimezone()
        texto += f"\n<i>Solo tengo precios desde el {cuando:%d/%m a las %H:%M}.</i>"
    return texto


def formatear_backtest(
    coin_id: str,
    b: Backtest,
    horas: float,
    currency: str,
    desde: datetime | None = None,
) -> str:
    """Respuesta de /backtest. desde va si no hay precios de todo el tramo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = _nombre(coin_id)
    pct = _pct(b.porcentaje)
    operaciones = (
        f"{_veces(b.ventas, 'venta', 'ventas')} y "
        f"{_veces(b.compras, 'compra', 'compras')}"
    )
    lineas = [
        f"🧪 <b>{nombre}: vender al +{pct}% y recomprar al -{pct}%</b>",
        f"<i>{nombre_periodo(horas).capitalize()}, empezando con "
        f"{simbolo}{_num(INICIAL_BACKTEST)} el {b.desde.astimezone():%d/%m/%Y}</i>",
        "",
        f"Con la regla: <b>{simbolo}{_num(b.final)}</b> ({_signo(b.regla)}), "
        f"{operaciones}",
        f"Sin tocar nada: {simbolo}{_num(b.hodl)} ({_signo(b.sin_tocar)})",
        "",
    ]
    if not b.ventas:
        lineas.append(f"🤝 Nunca subió un {pct}%: no habrías hecho nada.")
    elif abs(b.diferencia) < 0.01:
        lineas.append("🤝 Te quedas igual que sin tocar nada.")
    elif b.diferencia > 0:
        lineas.append(f"🏆 La regla gana por <b>{simbolo}{_num(b.diferencia)}</b>")
    else:
        lineas.append(
            f"🐢 No tocar nada gana por <b>{simbolo}{_num(-b.diferencia)}</b>"
        )

    if b.dentro:
        lineas.append(
            f"Ahora tendrías {nombre}: venderías si sube a {simbolo}{_num(b.siguiente)}"
        )
    else:
        lineas.append(
            f"Ahora estarías fuera: recomprarías si baja a {simbolo}{_num(b.siguiente)}"
        )

    if desde is not None:
        lineas.append(
            f"\n<i>Solo tengo precios desde el {desde.astimezone():%d/%m/%Y}. "
            "/rellenar baja los que faltan.</i>"
        )
    lineas.append(
        "\n<i>Con los precios que tengo guardados, sin comisiones ni impuestos: "
        "cada venta con ganancia paga a Hacienda. Que haya salido bien antes no "
        "quiere decir que vaya a salir bien después.</i>"
    )
    return "\n".join(lineas)


# Con más, el mensaje no cabe en la pantalla del móvil.
MAX_CAIDAS = 8


def formatear_normal(coin_id: str, n: Normal) -> str:
    """Respuesta de /normal."""
    parte = min(99, round(n.parte))
    lectura = {
        "quieto": "😴 <b>Hoy está más quieta que de costumbre</b>",
        "normal": "😌 <b>Es un día normal</b>, de los de siempre",
        "movido": "👀 <b>Está más movida que de costumbre</b>, pero días así los hay",
        "raro": "🚨 <b>Hoy no es un día normal</b>",
    }[n.nivel]
    if n.menos == n.contados:
        contra = "Más que cualquier otro día"
    else:
        contra = f"Más que <b>{parte} de cada 100 días</b>"
    if n.ultimo is None:
        ultimo = "No se había movido tanto en todo ese tiempo"
    else:
        ultimo = (
            f"La última vez que se movió así o más fue el {n.ultimo[0]:%d/%m}: "
            f"{_signo(n.ultimo[1])}"
        )
    return "\n".join(
        [
            f"📏 <b>{_nombre(coin_id)}</b>: {_signo(n.hoy)} en 24 h",
            "",
            lectura,
            f"{contra}, de los últimos {n.contados}",
            f"La mitad de los días se mueve menos de un {_decimal(n.tipico)}%",
            ultimo,
            "",
            "<i>Da igual si sube o si baja: cuenta cuánto. No dice lo que hará "
            "mañana y no es un consejo</i>",
        ]
    )


def formatear_asimetria(coin_id: str, a: Asimetria) -> str:
    """Respuesta de /asimetria."""
    mas = "" if a.diferencia is None else f", un {_pct(round(a.diferencia))}% más"
    lectura = {
        "sustos": f"😱 <b>Sus sustos son más grandes que sus alegrías</b>{mas}: sube "
        "poco a poco y baja de golpe",
        "alegrias": f"🎉 <b>Sus alegrías son más grandes que sus sustos</b>{mas}: "
        "cuando sube fuerte, sube más de lo que cae",
        "igual": "⚖️ <b>Van a la par</b>: sube de golpe tanto como baja",
    }[a.lado]
    return "\n".join(
        [
            f"🎭 <b>{_nombre(coin_id)}</b>: sus {a.cuantos} días más fuertes a cada "
            "lado",
            f"<i>De los últimos {a.contados} días, sin contar hoy</i>",
            "",
            f"🔻 Los que más bajó, de media: <b>{_signo(a.susto)}</b> · el peor, "
            f"{_signo(a.peor[1])} el {a.peor[0]:%d/%m}",
            f"🔺 Los que más subió, de media: <b>{_signo(a.alegria)}</b> · el mejor, "
            f"{_signo(a.mejor[1])} el {a.mejor[0]:%d/%m}",
            "",
            lectura,
            "<i>Es uno de cada diez días por cada lado. No dice si va a subir o a "
            "bajar, solo de qué lado vienen los golpes. Sale de lo guardado y no es un "
            "consejo</i>",
        ]
    )


def formatear_caidas(coin_id: str, c: Caidas) -> str:
    """Respuesta de /caidas."""
    nombre = "Tu cartera" if coin_id == CARTERA else _nombre(coin_id)
    minimo = f"{_pct(c.minimo)}%"
    if not c.lista:
        return (
            f"🕳️ <b>{nombre}</b> no ha caído un {minimo} desde un máximo en todo lo "
            f"que tengo, desde el {c.desde:%d/%m/%Y}. Prueba con un porcentaje más bajo"
        )
    veces = "Una caída" if len(c.lista) == 1 else f"{len(c.lista)} caídas"
    texto = [
        f"🕳️ <b>{nombre}</b>, cada vez que ha caído un {minimo} o más",
        f"<i>{veces} desde el {c.desde:%d/%m/%Y}</i>",
        "",
    ]
    for b in reversed(c.lista[-MAX_CAIDAS:]):
        vuelta = (
            "aún no ha vuelto"
            if b.tardo is None
            else f"volvió en {_veces(b.tardo, 'día', 'días')}"
        )
        texto.append(
            f"{'🔴' if b.tardo is None else '🟢'} <b>{_signo(b.hondo)}</b> · del "
            f"{b.pico:%d/%m/%y} al {b.valle:%d/%m/%y} · {vuelta}"
        )
    if len(c.lista) > MAX_CAIDAS:
        texto.append(f"<i>… y {len(c.lista) - MAX_CAIDAS} más viejas</i>")
    texto.append("")
    if c.tipico is not None:
        dias = _pct(c.tipico)
        texto.append(
            f"⏱️ Lo típico, volver en <b>{dias} {'día' if dias == '1' else 'días'}</b>"
        )
    if c.abierta:
        texto.append(f"📍 Ahora está un {_decimal(-c.ahora)}% por debajo de ese pico")
    texto.append(
        "<i>De un máximo hasta que lo vuelve a tocar, con el precio del final de cada "
        "día. Que se recuperara de las otras no dice que se recupere de esta</i>"
    )
    return "\n".join(texto)


def formatear_caida(
    coin_id: str,
    c: Caida,
    horas: float,
    currency: str,
    desde: datetime | None = None,
    ahora: datetime | None = None,
) -> str:
    """Respuesta de /caida. desde va si no hay precios de todo el tramo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = "Tu cartera" if coin_id == CARTERA else _nombre(coin_id)
    momento = c.cuando_maximo.astimezone()
    cuanto = hace(c.cuando_maximo, ahora or datetime.now(momento.tzinfo))

    texto = f"📉 <b>{nombre}</b>, {nombre_periodo(horas)}\n\n"
    if c.desde_maximo == 0:
        texto += f"Ahora <b>{simbolo}{_num(c.ahora)}</b>, está en su máximo del tramo\n"
    else:
        texto += (
            f"Ahora <b>{simbolo}{_num(c.ahora)}</b>, "
            f"<b>{c.desde_maximo:+.2f}%</b> desde el máximo\n"
            f"<i>Máximo {simbolo}{_num(c.maximo)} el {momento:%d/%m}"
            f"{'' if cuanto == 'hoy' else ', ' + cuanto}</i>\n"
            f"Para volver al máximo tiene que subir un "
            f"<b>{c.para_recuperar:+.2f}%</b>\n"
        )
    if c.peor == 0:
        texto += "\nNo ha tenido ninguna caída en este tramo"
    else:
        texto += (
            f"\nPeor caída <b>{c.peor:+.2f}%</b>: de {simbolo}{_num(c.pico)} el "
            f"{c.cuando_pico.astimezone():%d/%m} a {simbolo}{_num(c.valle)} el "
            f"{c.cuando_valle.astimezone():%d/%m}"
        )
        texto += "\n" + _recuperacion(c, simbolo)
    if desde is not None:
        cuando = desde.astimezone()
        texto += f"\n<i>Solo tengo precios desde el {cuando:%d/%m a las %H:%M}.</i>"
    return texto


def _recuperacion(c: Caida, simbolo: str) -> str:
    if c.recuperado is None:
        return f"Aún no ha vuelto a {simbolo}{_num(c.pico)}"
    tardo = c.recuperado - c.cuando_pico
    if tardo.days == 0:
        cuanto = "en menos de un día"
    else:
        cuanto = f"en {tardo.days} {'día' if tardo.days == 1 else 'días'}"
    return f"Volvió a ese precio {cuanto}, el {c.recuperado.astimezone():%d/%m}"


def formatear_sube(
    coin_id: str,
    s: Subida,
    horas: float,
    currency: str,
    desde: datetime | None = None,
    ahora: datetime | None = None,
) -> str:
    """Respuesta de /sube. desde va si no hay precios de todo el tramo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    momento = s.cuando_minimo.astimezone()
    cuanto = hace(s.cuando_minimo, ahora or datetime.now(momento.tzinfo))

    texto = f"🚀 <b>{nombre}</b>, {nombre_periodo(horas)}\n\n"
    if s.desde_minimo == 0:
        texto += f"Ahora <b>{simbolo}{_num(s.ahora)}</b>, está en su mínimo del tramo\n"
    else:
        texto += (
            f"Ahora <b>{simbolo}{_num(s.ahora)}</b>, "
            f"<b>{s.desde_minimo:+.2f}%</b> desde el mínimo\n"
            f"<i>Mínimo {simbolo}{_num(s.minimo)} el {momento:%d/%m}"
            f"{'' if cuanto == 'hoy' else ', ' + cuanto}</i>\n"
            f"Para volver al mínimo tendría que bajar un "
            f"<b>{s.para_volver:+.2f}%</b>\n"
        )
    if s.mejor == 0:
        texto += "\nNo ha tenido ninguna subida en este tramo"
    else:
        texto += (
            f"\nMejor subida <b>{s.mejor:+.2f}%</b>: de {simbolo}{_num(s.valle)} el "
            f"{s.cuando_valle.astimezone():%d/%m} a {simbolo}{_num(s.pico)} el "
            f"{s.cuando_pico.astimezone():%d/%m}"
        )
    if desde is not None:
        cuando = desde.astimezone()
        texto += f"\n<i>Solo tengo precios desde el {cuando:%d/%m a las %H:%M}.</i>"
    return texto


def formatear_extremo(
    coin_id: str,
    e: Extremo,
    horas: float,
    currency: str,
    desde: date | None = None,
    hoy: date | None = None,
) -> str:
    """Respuesta de /extremo. desde va si no hay precios de todo el tramo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    texto = f"🎢 <b>{nombre}</b>, {nombre_periodo(horas)}\n"

    # Si todos los días bajaron, el "mejor" sería una bajada: queda raro.
    for titulo, d, vale, nada in (
        ("Mejor día", e.mejor, e.mejor.cambio > 0, "No ha subido ningún día"),
        ("Peor día", e.peor, e.peor.cambio < 0, "No ha bajado ningún día"),
    ):
        if vale:
            cuanto = hace(d.dia, hoy or date.today())
            texto += (
                f"\n{_flecha(d.cambio)} {titulo}: <b>{d.cambio:+.2f}%</b> "
                f"el {d.dia:%d/%m}{'' if cuanto == 'hoy' else ', ' + cuanto}\n"
                f"<i>{simbolo}{_num(d.antes)} → {simbolo}{_num(d.precio)}</i>\n"
            )
        else:
            texto += f"\n{nada}\n"

    texto += "\n<i>Con el precio del final de cada día</i>"
    if desde is not None:
        texto += f"\n<i>Solo tengo precios desde el {desde:%d/%m}.</i>"
    return texto


def formatear_mejores_dias(
    coin_id: str,
    m: MejoresDias,
    horas: float,
    currency: str,
    desde: date | None = None,
) -> str:
    """Respuesta de /mejoresdias. desde va si no hay precios de todo el tramo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())

    def linea(titulo: str, pct: float) -> str:
        queda = _es(f"{1000 * (1 + pct / 100):,.0f}")
        return (
            f"{titulo}: {_flecha(pct)} <b>{_es(f'{pct:+.1f}')}%</b> · "
            f"{simbolo}1.000 → {simbolo}{queda}\n"
        )

    texto = f"🎯 <b>{nombre}</b>, {nombre_periodo(horas)}\n\n"
    texto += linea("Aguantando", m.total)
    if not m.mejores:
        texto += "\nNo ha subido ningún día, no hay mejores días que perderse\n"
    else:
        n = len(m.mejores)
        cuales = f"{n} mejores días" if n > 1 else "mejor día"
        texto += linea(f"Sin {'sus' if n > 1 else 'su'} {cuales}", m.sin_mejores)
        texto += linea("Sin los peores", m.sin_peores)
        texto += "\n<b>Esos días</b>\n"
        for d in m.mejores:
            texto += f"{d.dia:%d/%m/%Y}  {_es(f'{d.cambio:+.1f}')}%\n"
        texto += (
            f"\n<i>Son {n} de {m.dias}, y nadie avisa de cuáles van a ser. Con el "
            "precio del final de cada día y sin comisiones</i>"
        )
    if desde is not None:
        texto += f"\n<i>Solo tengo precios desde el {desde:%d/%m/%Y}.</i>"
    return texto


def _movida(cambio: float) -> str:
    que = "caer" if cambio < 0 else "subir"
    return f"{que} un {_pct(abs(cambio))}% o más en un día"


def formatear_sin_despues(coin_id: str, cambio: float, desde: date) -> str:
    """Respuesta de /despues si no se ha movido así ni una vez."""
    return (
        f"Desde el {desde:%d/%m/%Y} no he visto a <b>{_nombre(coin_id)}</b> "
        f"{_movida(cambio)}. Prueba con un porcentaje más bajo"
    )


def formatear_despues(coin_id: str, d: Despues) -> str:
    """Respuesta de /despues."""
    dia, movido = d.ultima
    veces = "Una vez" if d.veces == 1 else f"{d.veces} veces"
    texto = [
        f"⏭️ <b>{_nombre(coin_id)}</b>, después de {_movida(d.cambio)}",
        f"<i>{veces} desde el {d.desde:%d/%m/%Y} · la última, el {dia:%d/%m} "
        f"({_signo(movido)})</i>",
        "",
    ]
    if not d.plazos:
        texto.append("Es de ahora mismo: todavía no hay un después que mirar")
        return "\n".join(texto)
    for p in d.plazos:
        cuando = "Al día siguiente" if p.dias == 1 else f"A los {p.dias} días"
        texto.append(
            f"{_flecha(p.tipico)} {cuando}: <b>{_signo(p.tipico)}</b> · subió "
            f"{p.suben} de {p.veces} · un día cualquiera, {_signo(p.normal)}"
        )
    texto.append("")
    if d.veces < POCAS_DESPUES:
        texto.append("⚠️ Son muy pocas veces: puede ser casualidad")
    texto.append(
        "<i>Lo típico (la mediana) de cada plazo, con el precio del final de cada "
        "día. Lo que hizo otras veces no dice lo que hará esta</i>"
    )
    return "\n".join(texto)


def formatear_verdes(
    coin_id: str, v: Verdes, horas: float, incompleto: bool = False
) -> str:
    """Respuesta de /verdes. incompleto si no hay precios de todo el tramo."""
    nombre = escape(coin_id.replace("-", " ").title())
    pct = v.porcentaje
    icono = "🟢" if pct > 50 else "🔴" if pct < 50 else "⚪"
    verdes = round(pct / 10)

    texto = (
        f"{icono} <b>{nombre}</b>, {nombre_periodo(horas)}\n\n"
        f"<b>{v.suben}</b> en verde y <b>{v.bajan}</b> en rojo"
    )
    if v.iguales:
        texto += f" ({v.iguales} sin cambios)"
    texto += (
        f"\n{'🟩' * verdes}{'🟥' * (10 - verdes)} sube el <b>{pct:.0f}%</b> "
        "de los días\n"
    )
    if len(v.ultimos) > 1:
        cuadros = "".join(
            {True: "🟩", False: "🟥", None: "⬜"}[sube] for sube in v.ultimos
        )
        texto += f"Últimos {len(v.ultimos)} días: {cuadros}\n"
    texto += "<i>Con el precio del final de cada día</i>"
    if incompleto:
        texto += f"\n<i>Solo tengo precios desde el {v.desde:%d/%m}.</i>"
    return texto


LECTURAS_FINDE = {
    "más": "🎢 En fin de semana se mueve <b>más</b>",
    "menos": "😴 En fin de semana se mueve <b>menos</b>",
    "igual": "😐 Se mueve <b>más o menos igual</b> en fin de semana",
}


def formatear_finde(coin_id: str, f: Finde) -> str:
    """Respuesta de /finde."""
    lectura = LECTURAS_FINDE[f.cuanto]
    if f.cuanto != "igual" and f.diferencia is not None:
        lectura += f" ({_signo(f.diferencia)})"
    sabado, ultimo = f.ultimo
    return "\n".join(
        [
            f"🏖️ <b>{_nombre(coin_id)}</b>, {f.findes} fines de semana",
            "",
            lectura,
            f"Sábados y domingos: {_pct(round(f.mueve_finde, 1))}% al día",
            f"De lunes a viernes: {_pct(round(f.mueve_semana, 1))}% al día",
            "",
            f"{_flecha(f.tipico)} Del viernes al domingo: <b>{_signo(f.tipico)}</b> · "
            f"subió {f.suben} de {f.findes}",
            f"El último, el del {sabado:%d/%m}: {_signo(ultimo)}",
            "",
            "<i>Lo que se mueve va de media y sin mirar hacia dónde; lo del viernes al "
            "domingo es lo típico (la mediana). Con el precio del final de cada día, "
            f"desde el {f.desde:%d/%m/%Y}</i>",
        ]
    )


def formatear_diasemana(
    coin_id: str,
    s: DiasSemana,
    horas: float,
    incompleto: bool = False,
    hoy: date | None = None,
) -> str:
    """Respuesta de /diasemana. incompleto si no hay precios de todo el tramo."""
    nombre = escape(coin_id.replace("-", " ").title())
    texto = f"📅 <b>{nombre}</b> por días de la semana, {nombre_periodo(horas)}\n\n"
    for d in s.dias:
        texto += f"{_flecha(d.media)} {d.nombre}: <b>{d.media:+.2f}%</b> · {d.veces}\n"

    # Con un solo día no hay nada que comparar.
    if len(s.dias) > 1:
        texto += (
            f"\nMejor: <b>{s.mejor.nombre.lower()}</b> · "
            f"Peor: <b>{s.peor.nombre.lower()}</b>\n"
        )
    de_hoy = s.de(hoy or date.today())
    if de_hoy:
        texto += f"Hoy es {de_hoy.nombre.lower()}: suele ir {de_hoy.media:+.2f}%"
        if len(s.dias) > 1 and de_hoy == s.mejor:
            texto += ", su mejor día"
        elif len(s.dias) > 1 and de_hoy == s.peor:
            texto += ", su peor día"
        texto += "\n"
    texto += "<i>Lo que cambia de media ese día y cuántas veces lo he visto</i>"
    if incompleto:
        texto += f"\n<i>Solo tengo precios desde el {s.desde:%d/%m}.</i>"
    return texto


def _saldo(
    direccion: str, unidades: int, precios: dict[str, float], currency: str
) -> str:
    """'0,05 BTC (€3.200,00)' o '1,5 ETH (...)'. Sin precio, solo la cantidad."""
    cantidad = a_moneda(direccion, abs(unidades))
    sigla = "ETH" if es_eth(direccion) else "BTC"
    texto = f"{cantidad:.8f}".rstrip("0").rstrip(".").replace(".", ",")
    precio = precios.get(coin_id(direccion))
    if not precio:
        return f"{texto} {sigla}"
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    return f"{texto} {sigla} ({simbolo}{_num(cantidad * precio)})"


def _corta(direccion: str) -> str:
    return f"{direccion[:6]}…{direccion[-4:]}"


def formatear_direcciones(
    lista: list[Vigilada], precios: dict[str, float], currency: str
) -> str:
    """/direccion a secas."""
    if not lista:
        return (
            "No vigilo ninguna dirección. Añade una así: "
            f"<code>{escape(EJEMPLO_DIRECCION)}</code>"
        )
    texto = ["👀 <b>Las direcciones que vigilo</b>", ""]
    for v in lista:
        saldo = _saldo(v.direccion, v.sats, precios, currency)
        texto.append(
            f"• <b>{escape(v.nombre)}</b>: {saldo} · "
            f'<a href="{ver(v.direccion)[0]}">{_corta(v.direccion)}</a>'
        )
    # BTC y ETH no se suman: cada red con su total.
    for red in (False, True):
        de_esta = [v for v in lista if es_eth(v.direccion) is red]
        if len(de_esta) > 1:
            total = sum(v.sats for v in de_esta)
            una = de_esta[0].direccion
            texto += [
                "",
                f"Entre todas: <b>{_saldo(una, total, precios, currency)}</b>",
            ]
    # En ethereum el nodo da el saldo ya confirmado; tarda unos 12 segundos más.
    sin_confirmar = (
        " En bitcoin, sin esperar a que se confirme."
        if any(not es_eth(v.direccion) for v in lista)
        else ""
    )
    texto += [
        "",
        f"<i>Te aviso en cuanto entre o salga algo.{sin_confirmar} "
        "Para dejar de vigilar una: /direccion quitar nombre</i>",
    ]
    return "\n".join(texto)


def formatear_direccion_nueva(
    v: Vigilada, precios: dict[str, float], currency: str
) -> str:
    return (
        f"👀 Vigilo <b>{escape(v.nombre)}</b>: ahora tiene "
        f"{_saldo(v.direccion, v.sats, precios, currency)}. Te aviso en cuanto se mueva"
    )


def formatear_movimiento_direccion(
    v: Vigilada, cambio: int, ahora: Saldo, precios: dict[str, float], currency: str
) -> str:
    """El aviso de cuando una de /direccion se mueve. v es como estaba antes."""
    texto = [f"🔔 <b>Se ha movido {escape(v.nombre)}</b>"]
    if cambio > 0:
        cuanto = _saldo(v.direccion, cambio, precios, currency)
        texto.append(f"📥 Han entrado <b>{cuanto}</b>")
    elif cambio < 0:
        cuanto = _saldo(v.direccion, cambio, precios, currency)
        texto.append(f"📤 Han salido <b>{cuanto}</b>")
    else:
        texto.append("Ha tenido movimiento, pero el saldo sigue igual")
    enlace, web = ver(v.direccion)
    texto += [
        f"Ahora tiene {_saldo(v.direccion, ahora.sats, precios, currency)}",
        "",
        f'<a href="{enlace}">Verlo en {web}</a>',
    ]
    return "\n".join(texto)


def formatear_estacional(coin_id: str, e: Estacional, hoy: date | None = None) -> str:
    """Respuesta de /estacional."""
    nombre = escape(coin_id.replace("-", " ").title())
    este = (hoy or date.today()).month

    def pct(valor: float) -> str:
        return f"{valor:+.1f}%".replace(".", ",")

    texto = [f"📅 <b>{nombre}</b> mes a mes, desde {e.desde}", ""]
    for m in e.meses:
        marca = " ← este mes" if m.mes == este else ""
        texto.append(
            f"{_flecha(m.suele)} {MESES_ESTACIONAL[m.mes - 1][:3].title()}: "
            f"<b>{pct(m.suele)}</b> · subió {m.subio} de {m.veces}{marca}"
        )

    mejor, peor = e.mejor, e.peor
    if len(e.meses) > 1:
        texto += [
            "",
            f"🏆 El mejor, <b>{MESES_ESTACIONAL[mejor.mes - 1]}</b> "
            f"({pct(mejor.suele)})",
            f"💀 El peor, <b>{MESES_ESTACIONAL[peor.mes - 1]}</b> ({pct(peor.suele)})",
        ]
    texto += [
        "",
        "<i>Lo que suele hacer cada mes del primer día al último (la mediana, "
        "para que un año loco no lo tape todo), en dólares. Datos de Binance. Lo "
        "que pasó no tiene por qué repetirse</i>",
    ]
    if e.años < POCOS_AÑOS:
        texto.append(f"<i>Con menos de {POCOS_AÑOS} años es casi azar</i>")
    return "\n".join(texto)


def formatear_diames(
    coin_id: str,
    d: DiasMes,
    incompleto: bool = False,
    hoy: date | None = None,
) -> str:
    """Respuesta de /diames. incompleto si no hay precios de todo el tramo."""
    nombre = escape(coin_id.replace("-", " ").title())
    meses = "1 mes" if d.meses == 1 else f"{d.meses} meses"
    barato, caro = d.barato, d.caro
    texto = [
        f"📆 <b>{nombre}</b> por días del mes, con {meses}",
        "",
        f"🟢 Más barata, el día <b>{barato.dia}</b> ({_pct2(barato.media)})",
        f"🔴 Más cara, el día <b>{caro.dia}</b> ({_pct2(caro.media)})",
        "",
    ]
    tercios = d.tercios()
    mejor = min(tercios, key=lambda t: t[1])[0]
    for tramo, media in tercios:
        marca = " ← el mejor para comprar" if tramo == mejor else ""
        texto.append(f"{tramo}: <b>{_pct2(media)}</b>{marca}")

    dia = (hoy or date.today()).day
    de_hoy = d.de(dia)
    if de_hoy:
        if de_hoy == barato:
            texto.append(f"\nHoy es día {dia}: suele ser su día más barato")
        elif de_hoy == caro:
            texto.append(f"\nHoy es día {dia}: suele ser su día más caro")
        else:
            texto.append(f"\nHoy es día {dia}: suele estar {_pct2(de_hoy.media)}")

    texto.append(
        "<i>Cada día contra la media de las dos semanas de antes y de después. "
        "Sirve para elegir el día de una compra mensual, no para adivinar</i>"
    )
    if d.meses < POCOS_MESES_DIAMES:
        texto.append(
            f"<i>Con menos de {POCOS_MESES_DIAMES} meses es casi azar. Con "
            "HISTORY_DAYS=366 y /rellenar tienes el año entero</i>"
        )
    if incompleto:
        texto.append(f"<i>Solo tengo precios desde el {d.desde:%d/%m/%Y}.</i>")
    return "\n".join(texto)


def formatear_soporte(coin_id: str, s: Soportes, horas: float, currency: str) -> str:
    """Respuesta de /soporte."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    texto = [
        f"🧱 <b>{nombre}</b>: soportes y resistencias, {nombre_periodo(horas)}",
        f"Está a <b>{simbolo}{_num(s.precio)}</b>",
    ]
    if not s.soportes and not s.resistencias:
        texto.append(
            "\nNo ha girado dos veces en el mismo sitio. Prueba con un tramo más "
            f"largo: /soporte {escape(coin_id)} 180d"
        )
        return "\n".join(texto)

    def linea(emoji: str, n: Nivel) -> str:
        toques = f"{n.toques} toques, el último el {n.ultimo:%d/%m}"
        distancia = f"{s.distancia(n):+.1f}%".replace(".", ",")
        return f"{emoji} {simbolo}{_num(n.precio)} · {toques} · <b>{distancia}</b>"

    texto += ["", "<b>Resistencias</b>, por arriba"]
    if s.resistencias:
        texto += [linea("🔴", n) for n in s.resistencias]
    else:
        texto.append("Ninguna por arriba: está por encima de donde ha girado")
    texto += ["", "<b>Soportes</b>, por abajo"]
    if s.soportes:
        texto += [linea("🟢", n) for n in s.soportes]
    else:
        texto.append("Ninguno por abajo: está por debajo de donde ha girado")

    cerca = (s.soportes or s.resistencias)[0]
    texto.append(
        "\n<i>Precios donde ha girado al menos dos veces. Para poner una alerta "
        f"con sentido: /alerta {escape(coin_id)} {_redondo_alerta(cerca.precio)}</i>"
    )
    return "\n".join(texto)


def _redondo_alerta(precio: float) -> str:
    # Tres cifras: 62.345,70 se escribe 62300, que es como lo pondría uno.
    redondo = round(precio, 2 - math.floor(math.log10(precio)))
    return f"{redondo:f}".rstrip("0").rstrip(".")


def formatear_macd(coin_id: str, m: Macd, currency: str) -> str:
    """Respuesta de /macd."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())

    def dinero(valor: float) -> str:
        signo = "-" if valor < 0 else ""
        return f"{signo}{simbolo}{_num(abs(valor))}"

    texto = [f"📶 <b>{nombre}</b>: MACD de {RAPIDA} y {LENTA} días", ""]
    if m.arriba:
        texto.append("🐂 <b>Empuje al alza</b>: el MACD va por encima de su señal")
    else:
        texto.append("🐻 <b>Empuje a la baja</b>: el MACD va por debajo de su señal")

    if m.cruce_hace == 0:
        texto.append("✂️ La ha cruzado hoy")
    elif m.cruce_hace == 1:
        texto.append("✂️ La cruzó ayer")
    elif m.cruce_hace is not None:
        texto.append(f"Desde hace {m.cruce_hace} días")
    else:
        texto.append(f"Así en todos los {m.dias} días que tengo")

    if m.cogiendo_fuerza:
        texto.append("💪 Y cogiendo fuerza")
    else:
        texto.append("🫠 Pero perdiendo fuerza: si sigue así, puede girar pronto")

    fondo = "sube" if m.macd > 0 else "baja"
    texto += [
        f"De fondo {fondo}: la media de {RAPIDA} días va "
        f"{'por encima' if m.macd > 0 else 'por debajo'} de la de {LENTA}",
        "",
        f"MACD {dinero(m.macd)} · Señal {dinero(m.señal)} · "
        f"Diferencia {'+' if m.histograma > 0 else ''}{dinero(m.histograma)}",
        f"<i>La media de {RAPIDA} días menos la de {LENTA}, contra su propia media "
        f"de {SEÑAL_MACD}. Cruzarla hacia arriba suele leerse como compra y hacia "
        "abajo como venta, pero llega con retraso. Sale de lo guardado</i>",
    ]
    return "\n".join(texto)


def _x_atr(v: float) -> str:
    return f"{v:g}".replace(".", ",")


def formatear_atr(coin_id: str, a: Atr, currency: str) -> str:
    """Respuesta de /atr."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    pct = f"{a.porcentaje:.1f}".replace(".", ",")
    texto = [
        f"📏 <b>{_nombre(coin_id)}</b>: se mueve unos <b>{simbolo}{_num(a.atr)}</b>"
        f" al día ({pct}%)",
        f"<i>El ATR de {PERIODO_ATR} días · ahora {simbolo}{_num(a.ahora)}</i>",
    ]
    if a.cambio is not None and abs(a.cambio) >= 10:
        mas = "más" if a.cambio > 0 else "menos"
        texto.append(
            f"Hace dos semanas se movía un {abs(a.cambio):.0f}% {mas}".replace(".", ",")
        )
    elif a.cambio is not None:
        texto.append("Más o menos como hace dos semanas")

    texto += ["", "🛑 <b>Dónde poner un stop</b> si la tienes"]
    for v in VECES_ATR:
        stop = a.stop(v)
        if stop <= 0:
            continue
        caida = f"{v * a.porcentaje:.1f}".replace(".", ",")
        texto.append(f"{_x_atr(v)} ATR: {simbolo}{_num(stop)}  <i>(-{caida}%)</i>")
    texto.append(
        f"<i>Lo que se mueve de media en un día, contando también el salto desde el "
        f"cierre de ayer. Un stop a menos de {_x_atr(VECES_ATR[0])} ATR suele saltar "
        "con el meneo de un día normal. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def _rumbo(sube: bool) -> str:
    return "🟢 al alza" if sube else "🔴 a la baja"


def formatear_supertrend_puesto(a: AvisoSupertrend) -> str:
    """Respuesta al poner /supertrend btc avisa."""
    return (
        f"🔔 Te aviso cuando el Supertrend de <b>{_nombre(a.coin_id)}</b> se dé la "
        f"vuelta. Ahora va {_rumbo(a.sube)}.\n"
        "<i>Lo miro una vez al día, con el día ya cerrado, así que puede no "
        "coincidir con /supertrend.</i>\n"
        f"Para quitarlo: /supertrend {escape(a.coin_id)} avisa no"
    )


def formatear_supertrends_puestos(lista: list[AvisoSupertrend]) -> str:
    """/supertrend avisa a secas: las que tienes puestas."""
    if not lista:
        return f"No tienes ningún aviso del Supertrend. Ponlo así: {EJEMPLO_SUPERTREND}"
    return "\n".join(
        [
            "🧵 <b>Avisos del Supertrend</b>",
            "",
            *(f"{_nombre(a.coin_id)}: {_rumbo(a.sube)}" for a in lista),
            "",
            "<i>Para quitar uno: /supertrend btc avisa no</i>",
        ]
    )


def formatear_supertrend_cambia(coin_id: str, s: Supertrend, currency: str) -> str:
    """El aviso de que una se ha dado la vuelta."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    # Con el bot callado o apagado pudo ser hace días: mejor decir cuándo.
    cuando = f" el {s.giro:%d/%m}" if s.giro else ""
    lado = "por debajo" if s.sube else "por encima"
    distancia = f"{abs(s.distancia):.1f}".replace(".", ",")
    return (
        f"🧵 El Supertrend de <b>{_nombre(coin_id)}</b> se dio la vuelta{cuando}: "
        f"ahora va {_rumbo(s.sube)}\n"
        f"Cerró a {simbolo}{_num(s.ahora)} y la línea está en "
        f"{simbolo}{_num(s.linea)}, un {distancia}% {lado}. Si cierra un día {lado} "
        "de ella, vuelve a cambiar.\n"
        "<i>Con el precio de lado da muchas vueltas en falso, y no es un consejo. "
        f"Para quitarlo: /supertrend {escape(coin_id)} avisa no</i>"
    )


def formatear_supertrend(coin_id: str, s: Supertrend, currency: str, hoy: date) -> str:
    """Respuesta de /supertrend."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if s.sube:
        titulo = "🟢 <b>Al alza</b>"
        cruce = "si cierra un día por debajo, se da la vuelta"
    else:
        titulo = "🔴 <b>A la baja</b>"
        cruce = "si cierra un día por encima, se da la vuelta"
    lado = "por debajo" if s.sube else "por encima"
    distancia = f"{abs(s.distancia):.1f}".replace(".", ",")
    texto = [
        f"🧵 <b>{_nombre(coin_id)}</b>: Supertrend",
        "",
        titulo,
        f"La línea está en <b>{simbolo}{_num(s.linea)}</b>, un {distancia}% "
        f"{lado} del precio: {cruce}",
    ]
    if s.giro is None:
        dias = (hoy - s.desde).days
        texto.append(f"No ha cambiado en lo que tengo guardado ({dias} días)")
    else:
        dias = (hoy - s.giro).days
        cuando = "hoy" if dias == 0 else "ayer" if dias == 1 else f"hace {dias} días"
        texto.append(f"Se dio la vuelta el {s.giro:%d/%m}, {cuando}")
    veces = f"{VECES_SUPERTREND:g}".replace(".", ",")
    texto.append(
        f"<i>Sigue al precio a {veces} veces lo que se mueve al día (el ATR de "
        f"{PERIODO_SUPERTREND} días) y solo se mueve a su favor, así que hace de "
        "stop que se va subiendo. Con el precio de lado da muchas vueltas en "
        "falso. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_OBV = {
    "acompaña": "✅ <b>El volumen acompaña</b>: el dinero va en la misma dirección",
    "sin_fuerza": "⚠️ <b>Sube sin fuerza</b>: se mueve más volumen en los días que baja",
    "aguanta": "🛟 <b>Baja, pero se compra</b>: hay más volumen en los días que sube",
    "igual": "🤷 <b>El volumen no se inclina</b> a ningún lado",
}


def formatear_obv(coin_id: str, o: Obv) -> str:
    """Respuesta de /obv."""
    cambio = f"{o.cambio:+.1f}".replace(".", ",")
    compra = f"{o.compra:.0f}"
    texto = [
        f"📦 <b>{_nombre(coin_id)}</b>: el volumen en {DIAS_OBV} días",
        "",
        f"Precio {_flecha(o.cambio)} {cambio}% · {o.sube} días arriba, {o.baja} abajo",
        f"El {compra}% del volumen fue en días de subida",
        f"<code>{sparkline(o.obv)}</code>  OBV",
        "",
        LECTURAS_OBV[o.lectura],
        "<i>El OBV suma el volumen de los días que sube y resta el de los que baja. "
        "Cuando el precio va por un lado y el volumen por otro, el movimiento suele "
        "durar poco. El volumen es el de 24 h de CoinGecko al acabar cada día. Sale "
        "de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_VWAP = {
    "encima": (
        "🟢 <b>Por encima</b>: de media, los que han comprado en el tramo van ganando"
    ),
    "debajo": (
        "🔴 <b>Por debajo</b>: de media, los que han comprado en el tramo van perdiendo"
    ),
    "en_ella": "⚖️ <b>Justo en su VWAP</b>: ni caro ni barato para lo que se ha pagado",
}


def formatear_vwap(coin_id: str, v: Vwap, horas: float, currency: str) -> str:
    """Respuesta de /vwap."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    diferencia = f"{v.diferencia:+.1f}".replace(".", ",")
    texto = [
        f"⚖️ <b>{_nombre(coin_id)}</b>: VWAP, {nombre_periodo(horas)}",
        "",
        f"VWAP <b>{simbolo}{_num(v.vwap)}</b>",
        f"Ahora {simbolo}{_num(v.ahora)} · {diferencia}%",
        f"El {v.caro:.0f}% de lo negociado se pagó más caro que hoy",
        "",
        LECTURAS_VWAP[v.lado],
        f"<i>Es la media de los cierres de {v.dias} días, pesando más los días "
        "que más se negoció: lo que ha pagado de verdad el mercado. Sale de lo "
        "guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_ULCER = {
    "tranquila": "😌 <b>Apenas duele</b>: las caídas han sido pocas, cortas "
    "o poco hondas",
    "normal": "😬 <b>Se sufre</b>: ha habido caídas de las que se notan",
    "dura": "🤕 <b>Duele mucho</b>: caídas hondas o que han durado",
}


def formatear_ulcer(coin_id: str, u: Ulcer, horas: float) -> str:
    """Respuesta de /ulcer."""
    nombre = "Tu cartera" if coin_id == "cartera" else _nombre(coin_id)
    indice = f"{u.indice:.1f}".replace(".", ",")
    peor = f"{u.peor:.1f}".replace(".", ",")
    pedidos = round(horas / 24)
    tramo = nombre_periodo(horas).capitalize()
    # El tramo pilla un trozo de día en cada punta: 91 cierres en 90 días no es raro.
    if u.dias < pedidos:
        tramo += f", pero solo tengo {u.dias} días"
    texto = [
        f"🩹 <b>{nombre}</b>: índice de úlcera <b>{indice}</b>",
        f"<i>{tramo}</i>",
        "",
        f"La peor caída desde su máximo, {peor}%",
        f"{_barra_progreso(u.abajo)} de los días, por debajo de su máximo",
        "",
        LECTURAS_ULCER[u.nivel],
        "<i>Mide lo que ha dolido aguantar: cuenta lo honda que fue cada caída y "
        "lo que tardó en volver, no solo la peor. Por debajo de "
        f"{TRANQUILA_ULCER} apenas se nota y por encima de {DURA_ULCER} es para no "
        "mirar. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_ROC = {
    ("sube", "acelera"): "🚀 <b>Sube y cada vez más rápido</b>",
    ("sube", "frena"): "🐢 <b>Sube, pero frenando</b>: menos que en los días de antes",
    ("sube", "igual"): "➡️ <b>Sube al mismo ritmo</b> que en los días de antes",
    ("baja", "acelera"): "🧨 <b>Baja y cada vez más rápido</b>",
    ("baja", "frena"): "🪂 <b>Baja, pero frenando</b>: menos que en los días de antes",
    ("baja", "igual"): "➡️ <b>Baja al mismo ritmo</b> que en los días de antes",
    ("sube", "gira"): "🔄 <b>Se ha dado la vuelta</b>: antes bajaba y ahora sube",
    ("baja", "gira"): "🔄 <b>Se ha dado la vuelta</b>: antes subía y ahora baja",
}


def formatear_roc(coin_id: str, r: Roc) -> str:
    """Respuesta de /roc."""

    def pct(v: float) -> str:
        return f"{v:+.1f}".replace(".", ",")

    lado = "sube" if r.ahora >= 0 else "baja"
    texto = [
        f"🏎️ <b>{_nombre(coin_id)}</b>: {pct(r.ahora)}% en {r.dias} días",
        f"En los {r.dias} de antes, {pct(r.antes)}%",
        f"<code>{sparkline(r.linea)}</code>  cada día, lo de sus {r.dias} anteriores",
        "",
        LECTURAS_ROC[lado, r.ritmo],
        "<i>Es la velocidad del precio: si lo de ahora va más rápido o más lento que "
        "lo de antes. Cuando una subida frena, a veces se acaba y a veces solo "
        "descansa. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_VORTEX = {
    "sube": "📈 <b>Tendencia al alza</b>: empuja más el lado de arriba",
    "baja": "📉 <b>Tendencia a la baja</b>: empuja más el lado de abajo",
    "ninguno": "😐 <b>Sin tendencia</b>: los dos lados empujan parecido",
}
CRUCES_VORTEX = {
    "sube": "🔀 Hoy ha pasado a mandar el de arriba: puede empezar una subida",
    "baja": "🔀 Hoy ha pasado a mandar el de abajo: puede empezar una bajada",
}


def formatear_vortex(coin_id: str, v: Vortex) -> str:
    """Respuesta de /vortex."""

    def dos(x: float) -> str:
        return f"{x:.2f}".replace(".", ",")

    texto = [
        f"🌪️ <b>{_nombre(coin_id)}</b>: Vortex de {PERIODO_VORTEX} días",
        "",
        f"⬆️ VI+ <b>{dos(v.mas)}</b>  ·  ⬇️ VI- <b>{dos(v.menos)}</b>",
        f"<i>Ayer {dos(v.ayer_mas)} y {dos(v.ayer_menos)}</i>",
        "",
        LECTURAS_VORTEX[v.lado],
    ]
    if v.cruce:
        texto.append(CRUCES_VORTEX[v.cruce])
    texto.append(
        "<i>Compara lo que sube cada máximo sobre el mínimo de antes con lo que baja "
        "cada mínimo bajo el máximo de antes. La que va por encima manda, y cuanto "
        "más separadas, más fuerte. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_HURST = {
    "sigue": (
        "📈 <b>Suele seguir la tendencia</b>: tras subir, es más fácil que siga "
        "subiendo, y al revés. Aquí funcionan mejor las medias y las rupturas"
    ),
    "vuelve": (
        "🪃 <b>Suele volver a donde estaba</b>: tras un tirón, tiende a deshacerlo. "
        "Aquí funciona mejor comprar abajo y vender arriba dentro del rango"
    ),
    "azar": (
        "🎲 <b>Va al azar</b>: lo de los últimos días no dice nada de lo que vendrá"
    ),
}


def formatear_hurst(coin_id: str, h: Hurst) -> str:
    """Respuesta de /hurst."""
    valor = f"{h.h:.2f}".replace(".", ",")
    hasta = RETARDOS_HURST[-1]
    texto = [
        f"🌀 <b>{_nombre(coin_id)}</b>: exponente de Hurst <b>{valor}</b>",
        "",
        LECTURAS_HURST[h.tipo],
        "",
        f"<i>De 0 a 1: 0,5 es azar puro, por encima sigue la tendencia y por debajo "
        f"vuelve. Mide cuánto se separa el precio de 1 a {hasta} días, con los "
        f"últimos {h.dias} días. Cambia con el tiempo, sale de lo guardado y no es un "
        "consejo</i>",
    ]
    return "\n".join(texto)


def formatear_donchian(coin_id: str, d: Donchian, currency: str) -> str:
    """Respuesta de /donchian."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    ancho = f"{d.ancho:.1f}".replace(".", ",")
    texto = [
        f"🛤️ <b>{_nombre(coin_id)}</b>: canal de {DIAS_DONCHIAN} días",
        "",
        f"Techo {simbolo}{_num(d.techo)} · suelo {simbolo}{_num(d.suelo)}",
        f"Del uno al otro, un {ancho}%",
        "",
    ]
    if d.rompe == "arriba":
        texto.append(
            f"🚀 <b>Rompe por arriba</b>: a {simbolo}{_num(d.ahora)}, por encima de "
            f"lo más alto de {DIAS_DONCHIAN} días"
        )
    elif d.rompe == "abajo":
        texto.append(
            f"🧨 <b>Rompe por abajo</b>: a {simbolo}{_num(d.ahora)}, por debajo de "
            f"lo más bajo de {DIAS_DONCHIAN} días"
        )
    else:
        texto += [
            f"Ahora {simbolo}{_num(d.ahora)}, dentro del canal",
            f"{_barra_progreso(d.posicion)} del suelo al techo",
        ]
    texto.append(
        f"<i>El techo es lo más alto de los {DIAS_DONCHIAN} días de antes de hoy y "
        "el suelo, lo más bajo. Salirse por arriba era la señal de compra de las "
        "«tortugas» y por abajo, la de venta. Sale de lo guardado y no es un "
        "consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_AROON = {
    "sube": "📈 <b>Manda la subida</b>: máximos recientes y el mínimo ya queda lejos",
    "baja": "📉 <b>Manda la bajada</b>: mínimos recientes y el máximo ya queda lejos",
    "quieta": "😴 <b>Sin tendencia</b>: hace tiempo que no marca ni máximo ni mínimo",
    "mixta": "🤔 <b>Sin una dirección clara</b>: ni lo uno ni lo otro manda",
}


def _hace_dias(dias: int) -> str:
    return "hoy" if dias == 0 else "ayer" if dias == 1 else f"hace {dias} días"


def formatear_aroon(coin_id: str, a: Aroon, currency: str) -> str:
    """Respuesta de /aroon."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"⏳ <b>{_nombre(coin_id)}</b>: Aroon de {PERIODO_AROON} días",
        "",
        f"🔺 Máximo de {simbolo}{_num(a.maximo)} {_hace_dias(a.desde_maximo)} · "
        f"Aroon arriba <b>{a.arriba:.0f}</b>",
        f"🔻 Mínimo de {simbolo}{_num(a.minimo)} {_hace_dias(a.desde_minimo)} · "
        f"Aroon abajo <b>{a.abajo:.0f}</b>",
        "",
        LECTURAS_AROON[a.lectura],
        f"<i>De 0 a 100: 100 si el máximo (o el mínimo) de {PERIODO_AROON} días es "
        f"de hoy y 0 si es de hace {PERIODO_AROON}. Sale de lo guardado y no es un "
        "consejo</i>",
    ]
    return "\n".join(texto)


LADOS_ICHIMOKU = {
    "encima": "🟢 <b>Por encima de la nube</b>",
    "debajo": "🔴 <b>Por debajo de la nube</b>",
    "dentro": "🌫️ <b>Dentro de la nube</b>: sin dirección clara",
}


def _voto(v: bool | None) -> str:
    return "➖" if v is None else "✅" if v else "❌"


def formatear_keltner(coin_id: str, k: Keltner, currency: str) -> str:
    """Respuesta de /keltner."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"🎚️ <b>{_nombre(coin_id)}</b>: canal de Keltner",
        "",
        f"Arriba {simbolo}{_num(k.alta)} · media {simbolo}{_num(k.media)} · "
        f"abajo {simbolo}{_num(k.baja)}",
    ]
    if k.zona == "encima":
        texto.append(
            f"🚀 <b>Por encima del canal</b>: a {simbolo}{_num(k.ahora)}, empuja "
            "con más fuerza de lo que se suele mover"
        )
    elif k.zona == "debajo":
        texto.append(
            f"🧨 <b>Por debajo del canal</b>: a {simbolo}{_num(k.ahora)}, cae con "
            "más fuerza de lo que se suele mover"
        )
    else:
        texto += [
            f"Ahora {simbolo}{_num(k.ahora)}, dentro del canal",
            f"{_barra_progreso(k.posicion)} de abajo arriba",
        ]
    texto.append("")
    if k.suelta:
        texto.append(
            "💥 <b>Se acaba de soltar</b>: ayer las bandas de Bollinger estaban "
            "dentro del canal y hoy ya no. Suele venir un movimiento fuerte, sin "
            "decir hacia dónde"
        )
    elif k.apretada:
        dias = "hoy" if k.dias_apretada == 1 else f"{k.dias_apretada} días"
        texto.append(
            f"🗜️ <b>Apretada</b> ({dias}): las bandas de Bollinger caben dentro del "
            "canal. Está cogiendo carrerilla"
        )
    else:
        texto.append("Las bandas de Bollinger se salen del canal: nada apretado")
    texto.append(
        f"<i>La media exponencial de {PERIODO_KELTNER} días y {_x_atr(VECES_KELTNER)}"
        f" veces el ATR de {PERIODO_ATR_KELTNER} a cada lado. Lo de apretada es el "
        f"«squeeze»: las de Bollinger dentro de {_x_atr(VECES_SQUEEZE)} ATR. Sale "
        "de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_sar(coin_id: str, s: Sar, currency: str) -> str:
    """Respuesta de /sar."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    distancia = f"{s.distancia:.1f}".replace(".", ",")
    lado, punta = ("arriba", "alto") if s.sube else ("abajo", "bajo")
    if s.giro:
        desde = (
            f"Se dio la vuelta hacia {lado} {_hace_dias(s.dias_giro)} "
            f"({s.desde:%d/%m}) y lo más {punta} desde entonces es "
            f"{simbolo}{_num(s.extremo)}"
        )
    else:
        # Sin un giro en lo guardado, no sé cuándo empezó: como en /racha.
        desde = (
            f"Va hacia {lado} desde el primer día que tengo, hace al menos "
            f"{s.dias_giro} días, y lo más {punta} es {simbolo}{_num(s.extremo)}"
        )
    if s.sube:
        cabeza = "subiendo"
        donde = f"el stop, en <b>{simbolo}{_num(s.sar)}</b> ({distancia}% por debajo)"
        si = "Si mañana baja de ese precio, el SAR pasa a decir que baja"
    else:
        cabeza = "bajando"
        donde = f"la vuelta, en <b>{simbolo}{_num(s.sar)}</b> ({distancia}% por encima)"
        si = "Si mañana sube de ese precio, el SAR pasa a decir que sube"
    paso, tope = (f"{x:g}".replace(".", ",") for x in (PASO_SAR, TOPE_SAR))
    texto = [
        f"🪂 <b>{_nombre(coin_id)}</b>: Parabolic SAR, <b>{cabeza}</b>",
        "",
        f"Ahora {simbolo}{_num(s.ahora)} · {donde}",
        desde,
        si,
        "",
        f"<i>El de Wilder: cada día se acerca al precio, y más deprisa cuanto más "
        f"dura la tendencia ({paso} más con cada máximo o mínimo nuevo, hasta "
        f"{tope}). Por eso sirve de stop que se va subiendo solo. Sale de lo "
        "guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_WILLIAMS = {
    "alta": "🔥 <b>Sobrecompra</b>: cierra pegada a lo más alto de dos semanas",
    "baja": "🧊 <b>Sobreventa</b>: cierra pegada a lo más bajo de dos semanas",
    "media": "😐 <b>En medio</b>: ni cerca del techo ni del suelo",
}
SALIDAS_WILLIAMS = {
    "de_baja": "↗️ Ayer estaba en sobreventa y hoy ya no: es la señal de compra "
    "de los que lo usan, si viene acompañada",
    "de_alta": "↘️ Ayer estaba en sobrecompra y hoy ya no: es la señal de venta "
    "de los que lo usan, si viene acompañada",
}


def formatear_williams(coin_id: str, w: Williams, currency: str) -> str:
    """Respuesta de /williams."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        # Con round y no con :.0f, que en el techo justo saldría "-0".
        f"〽️ <b>{_nombre(coin_id)}</b>: %R de Williams <b>{round(w.valor)}</b>",
        "",
        f"Techo de {PERIODO_WILLIAMS} días {simbolo}{_num(w.techo)} · suelo "
        f"{simbolo}{_num(w.suelo)} · ahora {simbolo}{_num(w.ahora)}",
        f"{_barra_progreso(w.valor + 100)} del suelo al techo",
        "",
        LECTURAS_WILLIAMS[w.zona],
    ]
    if w.sale:
        texto.append(SALIDAS_WILLIAMS[w.sale])
    texto.append(
        f"<i>Va de 0 (cierra en lo más alto de {PERIODO_WILLIAMS} días) a -100 (en "
        f"lo más bajo). Por encima de {SOBRECOMPRA_WILLIAMS} es sobrecompra y por "
        f"debajo de {SOBREVENTA_WILLIAMS}, sobreventa; en una tendencia fuerte se "
        "puede quedar ahí semanas. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_MFI = {
    "alta": "🔥 <b>Sobrecompra</b>: casi todo el dinero de dos semanas "
    "ha ido a comprar",
    "baja": "🧊 <b>Sobreventa</b>: casi todo el dinero de dos semanas ha ido a vender",
    "media": "😐 <b>En medio</b>: el dinero no se inclina de más a ningún lado",
}
SALIDAS_MFI = {
    "de_baja": "↗️ Ayer estaba en sobreventa y hoy ya no: vuelve a entrar dinero",
    "de_alta": "↘️ Ayer estaba en sobrecompra y hoy ya no: deja de entrar tanto",
}


def formatear_mfi(coin_id: str, m: Mfi) -> str:
    """Respuesta de /mfi."""
    texto = [
        f"💧 <b>{_nombre(coin_id)}</b>: MFI <b>{round(m.valor)}</b>",
        "",
        f"{_barra_progreso(m.valor)} del dinero, en días de subida",
        f"Ayer {round(m.ayer)}",
        "",
        LECTURAS_MFI[m.zona],
    ]
    if m.sale:
        texto.append(SALIDAS_MFI[m.sale])
    texto.append(
        f"<i>Es como el RSI, pero pesando cada día por lo negociado: qué parte del "
        f"dinero de {PERIODO_MFI} días se movió en días de subida. Por encima de "
        f"{SOBRECOMPRA_MFI} es sobrecompra y por debajo de {SOBREVENTA_MFI}, "
        "sobreventa. El volumen es el de 24 h de CoinGecko al acabar cada día. "
        "Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_CHAIKIN = {
    "entra": "💵 <b>Entra dinero</b>: suele cerrar arriba, sobre todo los días "
    "de más volumen",
    "sale": "💸 <b>Sale dinero</b>: suele cerrar abajo, sobre todo los días "
    "de más volumen",
    "igual": "😐 <b>Ni entra ni sale</b>: cierra por el medio de lo que se mueve",
}


LECTURAS_ACUMULACION = {
    "acompaña": "✅ <b>El dinero acompaña</b>: va en la misma dirección que el precio",
    "reparten": "⚠️ <b>Sube, pero están vendiendo</b>: muchos días acaba lejos de su "
    "máximo. La subida puede estar cansada",
    "acumulan": "🛒 <b>Baja, pero están comprando</b>: muchos días acaba cerca de su "
    "máximo. A veces va antes de un suelo",
    "igual": "🤷 <b>No se inclina</b> a ningún lado",
}


def formatear_acumulacion(coin_id: str, a: Acumulacion) -> str:
    """Respuesta de /acumulacion."""

    def dos(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    texto = [
        f"🧺 <b>{_nombre(coin_id)}</b>: acumulación en {DIAS_ACUMULACION} días "
        f"<b>{dos(a.total)}</b>  <i>(de -1 a +1)</i>",
        "",
        f"Precio {_flecha(a.cambio)} {_signo(a.cambio)}",
        f"<code>{sparkline(a.serie)}</code>  acumulación/distribución",
        f"Los últimos {SEMANA_ACUMULACION} días: {dos(a.semana)}",
        "",
        LECTURAS_ACUMULACION[a.lectura],
    ]
    if a.gira:
        que = "comprar" if a.gira == "compra" else "vender"
        texto.append(f"🔄 Esta semana ha cambiado: han empezado a {que}")
    texto.append(
        "<i>Suma lo negociado cada día según dónde cierra: cerca del máximo cuenta "
        "como compra y cerca del mínimo, como venta. Es la cuenta de /chaikin "
        "acumulada, para verla contra el precio. Sale de lo guardado y no es un "
        "consejo</i>"
    )
    return "\n".join(texto)


def formatear_chaikin(coin_id: str, c: Chaikin) -> str:
    """Respuesta de /chaikin."""
    valor = f"{c.valor:+.2f}".replace(".", ",")
    texto = [
        f"🧲 <b>{_nombre(coin_id)}</b>: Chaikin <b>{valor}</b>  <i>(de -1 a +1)</i>",
        "",
        f"{c.entra} días cerró en la mitad de arriba y {c.sale} en la de abajo",
        "",
        LECTURAS_CHAIKIN[c.lado],
        f"<i>Mira dónde cierra cada uno de {PERIODO_CHAIKIN} días dentro de lo que "
        "se movió, pesando por lo negociado: cerca del máximo cuenta como compra y "
        "cerca del mínimo, como venta. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_LATERAL = {
    "lado": "↔️ <b>Va de lado</b>: mucho ir y venir sin llegar a ningún sitio. "
    "Aquí fallan las medias y las rupturas; mejor el RSI o los soportes",
    "medio": "🤷 <b>Ni una cosa ni otra</b>: algo de tendencia, pero con mucho vaivén",
    "tendencia": "🎯 <b>Tiene tendencia</b>: casi todo lo que se mueve va hacia el "
    "mismo lado. Aquí sí valen las medias y las rupturas",
}


def formatear_lateral(coin_id: str, c: Lateral) -> str:
    """Respuesta de /lateral."""
    # Con un decimal, que los cortes también lo llevan y un 38 en medio confunde.
    valor = f"{c.valor:.1f}".replace(".", ",")
    flecha = "📈 sube" if c.hacia == "sube" else "📉 baja"
    cambio = f"{abs(c.cambio):.1f}".replace(".", ",")
    lado, tendencia = (
        f"{x:.1f}".replace(".", ",") for x in (LADO_LATERAL, TENDENCIA_LATERAL)
    )
    texto = [
        f"🧭 <b>{_nombre(coin_id)}</b>: choppiness <b>{valor}</b>  <i>(de 0 a 100)</i>",
        "",
        f"En {PERIODO_LATERAL} días {flecha} un {cambio} %",
        "",
        LECTURAS_LATERAL[c.zona],
        f"<i>Compara lo que anda cada día con lo que llega en total: si todo va "
        f"hacia el mismo lado, baja. Por encima de {lado} va de lado y por "
        f"debajo de {tendencia}, con tendencia. Sale de lo guardado y no "
        "es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_ELDER = {
    "compra": "🟢 <b>Sube y los vendedores aflojan</b>: es lo que Elder esperaba "
    "para comprar",
    "venta": "🔴 <b>Baja y los compradores aflojan</b>: es lo que Elder esperaba "
    "para vender",
    "sube": "📈 <b>La media sube</b>. Para comprar, Elder esperaba un mínimo bajo "
    "la media y cada vez menos",
    "baja": "📉 <b>La media baja</b>. Para vender, Elder esperaba un máximo sobre "
    "la media y cada vez menos",
}


def formatear_elder(coin_id: str, e: Elder) -> str:
    """Respuesta de /elder."""

    def pct(x: float) -> str:
        return f"{x:+.1f} %".replace(".", ",")

    texto = [
        f"🐂🐻 <b>{_nombre(coin_id)}</b>: Elder Ray, contra la media de "
        f"{PERIODO_ELDER} días",
        "",
        f"🐂 Compradores <b>{pct(e.toros)}</b>  <i>(ayer {pct(e.ayer_toros)})</i>",
        f"🐻 Vendedores <b>{pct(e.osos)}</b>  <i>(ayer {pct(e.ayer_osos)})</i>",
        "",
        LECTURAS_ELDER[e.lectura],
        "<i>Los compradores son lo que sube el máximo del día sobre la media y los "
        "vendedores, lo que baja el mínimo. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_TRIX = {
    "sube": "📈 <b>Va hacia arriba</b>: la media suavizada sube",
    "baja": "📉 <b>Va hacia abajo</b>: la media suavizada baja",
}
CRUCES_TRIX = {
    "sube": "🔀 Hoy ha cruzado su señal hacia arriba: coge fuerza",
    "baja": "🔀 Hoy ha cruzado su señal hacia abajo: pierde fuerza",
}


def formatear_trix(coin_id: str, t: Trix) -> str:
    """Respuesta de /trix."""

    def pct(x: float) -> str:
        return f"{x:+.3f} %".replace(".", ",")

    texto = [
        f"〰️ <b>{_nombre(coin_id)}</b>: TRIX de {PERIODO_TRIX} días "
        f"<b>{pct(t.valor)}</b>",
        f"<i>Señal {pct(t.señal)} · ayer {pct(t.ayer)}</i>",
        "",
        LECTURAS_TRIX[t.lado],
    ]
    if t.cruce:
        texto.append(CRUCES_TRIX[t.cruce])
    texto.append(
        "<i>Es lo que cambia al día una media de 15 días suavizada tres veces, así "
        "que los tirones sueltos casi no cuentan. Por encima de su señal coge "
        "fuerza. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_TSI = {
    "alta": "🔥 <b>Mucha fuerza al alza</b>: casi todo lo que se mueve es al alza",
    "baja": "🧊 <b>Mucha fuerza a la baja</b>: casi todo lo que se mueve es a la baja",
    "media": "😐 <b>Sin un lado claro</b>: sube y baja parecido",
}


def formatear_tsi(coin_id: str, t: Tsi) -> str:
    """Respuesta de /tsi."""

    def n(x: float) -> str:
        return f"{x:+.1f}".replace(".", ",")

    flecha = "↗️" if t.valor > t.ayer else "↘️" if t.valor < t.ayer else "➡️"
    texto = [
        f"💪 <b>{_nombre(coin_id)}</b>: TSI <b>{n(t.valor)}</b> {flecha}",
        f"<i>Señal {n(t.señal)} · ayer {n(t.ayer)} (de -100 a +100)</i>",
        "",
        LECTURAS_TSI[t.zona],
    ]
    if t.cruce:
        texto.append(CRUCES_TRIX[t.cruce])
    texto.append(
        f"<i>Coge lo que se mueve cada día, lo suaviza con medias de {LARGO_TSI} y "
        f"{CORTO_TSI} días y lo compara con lo que se mueve sin mirar hacia dónde. "
        f"Por encima de +{SOBRECOMPRA_TSI} manda la subida y por debajo de "
        f"-{SOBRECOMPRA_TSI}, la bajada. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def _pct_ppo(x: float) -> str:
    return f"{x:+.2f} %".replace(".", ",")


def formatear_ppo(coin_id: str, p: Ppo) -> str:
    """Respuesta de /ppo con una."""
    lado = "por encima" if p.valor > 0 else "por debajo"
    texto = [
        f"📐 <b>{_nombre(coin_id)}</b>: PPO <b>{_pct_ppo(p.valor)}</b>",
        f"<i>Señal {_pct_ppo(p.señal)} · ayer {_pct_ppo(p.ayer)}</i>",
        "",
        f"La media de {RAPIDA} días va un {abs(p.valor):.2f} % {lado} de la "
        f"de {LENTA}".replace(".", ","),
    ]
    if p.cruce:
        texto.append(CRUCES_TRIX[p.cruce])
    elif p.histograma > 0:
        texto.append("💪 Por encima de su señal: coge fuerza")
    else:
        texto.append("🫠 Por debajo de su señal: pierde fuerza")
    texto.append(
        "<i>Es el MACD en %: así se puede comparar una cripto de 0,1 con una de "
        "90.000. Prueba con varias: /ppo btc eth sol. Sale de lo guardado y no es "
        "un consejo</i>"
    )
    return "\n".join(texto)


def formatear_ppos(lista: list[tuple[str, Ppo]], faltan: list[str]) -> str:
    """Respuesta de /ppo con varias: de la que más empuja a la que menos."""
    texto = [f"📐 <b>PPO de {RAPIDA} y {LENTA} días</b>", ""]
    for cual, p in lista:
        bola = "🟢" if p.valor > 0 else "🔴"
        cruce = {"sube": " ✂️↗️", "baja": " ✂️↘️"}.get(p.cruce or "", "")
        texto.append(f"{bola} <b>{_nombre(cual)}</b> {_pct_ppo(p.valor)}{cruce}")
    if faltan:
        nombres = ", ".join(_nombre(c) for c in faltan)
        texto += ["", f"<i>De {nombres} no tengo días bastantes.</i>"]
    texto += [
        "",
        "<i>Lo que la media de 12 días se separa de la de 26, en %. Cuanto más "
        "arriba, más empuja hacia arriba. ✂️ si hoy ha cruzado su señal. No es un "
        "consejo</i>",
    ]
    return "\n".join(texto)


def formatear_awesome(coin_id: str, a: Awesome, currency: str) -> str:
    """Respuesta de /awesome."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    signo = "-" if a.valor < 0 else "+"
    pct = f"{a.pct:+.2f} %".replace(".", ",")
    barras = "".join("🟩" if v else "🟥" for v in a.verdes)
    lado = "por encima" if a.valor > 0 else "por debajo"
    texto = [
        f"🌊 <b>{_nombre(coin_id)}</b>: Awesome <b>{signo}{simbolo}"
        f"{_num(abs(a.valor))}</b> <i>({pct} del precio)</i>",
        barras,
        "",
        f"Va {lado} de cero: la media de {RAPIDA_AWESOME} días está "
        f"{'más alta' if a.valor > 0 else 'más baja'} que la de {LENTA_AWESOME}",
    ]
    if a.cruce == "sube":
        texto.append("🔀 Hoy ha cruzado el cero hacia arriba: cambia a subida")
    elif a.cruce == "baja":
        texto.append("🔀 Hoy ha cruzado el cero hacia abajo: cambia a bajada")
    color = "verde" if a.verdes[-1] else "roja"
    texto.append(
        f"La barra de hoy es {color}, y lleva {_veces(a.seguidas, 'día', 'días')} así"
    )
    texto.append(
        "<i>Con el centro de cada vela, entre el máximo y el mínimo del día. Verde si "
        "la barra crece, roja si mengua: tres verdes seguidas por debajo de cero "
        "suelen anunciar el giro. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_REGRESION = {
    "encima": "🚀 <b>Por encima del canal</b>: se ha escapado de su tendencia hacia "
    "arriba, cosa que pasa pocas veces",
    "debajo": "🕳️ <b>Por debajo del canal</b>: se ha caído de su tendencia, cosa que "
    "pasa pocas veces",
    "alta": "⬆️ <b>Por la parte alta del canal</b>: algo por encima de su recta",
    "baja": "⬇️ <b>Por la parte baja del canal</b>: algo por debajo de su recta",
    "recta": "🎯 <b>Pegada a su recta</b>: va donde marca su tendencia",
}


def formatear_regresion(
    coin_id: str, r: Regresion, horas: float, currency: str, incompleto: bool = False
) -> str:
    """Respuesta de /regresion."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    rumbo = "sube" if r.al_dia > 0 else "baja"
    texto = [
        f"📏 <b>{_nombre(coin_id)}</b>: su recta de los {nombre_periodo(horas)}",
        "",
        f"La recta {rumbo} un {pct(abs(r.al_dia))[1:]} al día "
        f"(un {pct(abs(r.al_mes))[1:]} al mes)",
        f"Hoy marca {simbolo}{_num(r.recta)} y está a {simbolo}{_num(r.ahora)}",
        f"Canal: de {simbolo}{_num(r.suelo)} a {simbolo}{_num(r.techo)}",
        "",
        LECTURAS_REGRESION[r.zona],
        f"Lo bien que sigue la recta: {round(r.r2 * 100)} de 100",
    ]
    if incompleto:
        texto.append(
            f"<i>Solo tengo desde el {r.desde:%d/%m}: va con {r.dias} días</i>"
        )
    texto.append(
        "<i>La recta que mejor sigue el precio en el tramo, y el canal a "
        f"{ANCHO_REGRESION} desviaciones a cada lado, donde caen casi todos los días. "
        "Por debajo de 50 la recta dice poco: el precio va a tirones. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_dpo(coin_id: str, d: Dpo) -> str:
    """Respuesta de /dpo."""
    lado = "por encima" if d.valor > 0 else "por debajo"
    cuanto = f"{abs(d.valor):.2f}".replace(".", ",")
    texto = [
        f"🎢 <b>{_nombre(coin_id)}</b>: DPO de {PERIODO_DPO} días",
        "",
        f"El {d.dia:%d/%m} estaba un {cuanto} % {lado} de la media de su alrededor",
    ]
    if d.ciclo is None:
        texto.append(
            "🤷 No le veo ciclos: en lo que tengo no ha subido y bajado de su media "
            "las veces bastantes para medirlos"
        )
    else:
        texto.append(
            f"🔁 Sus ciclos cortos duran unos <b>{round(d.ciclo)} días</b> "
            f"<i>({d.ciclos} arranques)</i>"
        )
        if d.proximo is not None and d.proximo > 0:
            texto.append(
                f"El último arrancó hace {_veces(d.desde_arranque, 'día', 'días')}: "
                "si se repite, el siguiente sería en unos "
                f"{_veces(round(d.proximo), 'día', 'días')}"
            )
        else:
            texto.append(
                f"El último arrancó hace {_veces(d.desde_arranque, 'día', 'días')}, "
                "más de lo que suele: este ciclo se está alargando"
            )
    texto.append(
        "<i>Compara cada día con la media de los diez de antes y los diez de "
        f"después, así que llega con {RETRASO_DPO} días de retraso: no dice hacia "
        "dónde va, sino cada cuánto suele subir y bajar. Sale de lo guardado y no "
        "es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_STOCHRSI = {
    "alta": "🔥 <b>Arriba del todo</b>: el RSI roza lo más alto de dos semanas",
    "baja": "🧊 <b>Abajo del todo</b>: el RSI roza lo más bajo de dos semanas",
    "media": "😐 <b>En medio</b>: el RSI no está en ningún extremo de dos semanas",
}


def formatear_stochrsi(coin_id: str, s: StochRsi) -> str:
    """Respuesta de /stochrsi."""
    flecha = "↗️" if s.k > s.ayer_k else "↘️" if s.k < s.ayer_k else "➡️"
    texto = [
        f"🎚️ <b>{_nombre(coin_id)}</b>: RSI estocástico <b>{s.k:.0f}</b> {flecha}",
        f"<i>%D {s.d:.0f} · ayer {s.ayer_k:.0f} · RSI {s.rsi:.0f}</i>",
        "",
        LECTURAS_STOCHRSI[s.zona],
    ]
    if s.cruce == "sube":
        texto.append("🔀 Hoy %K ha cruzado %D hacia arriba: gira al alza")
    elif s.cruce == "baja":
        texto.append("🔀 Hoy %K ha cruzado %D hacia abajo: gira a la baja")
    texto.append(
        "<i>Es el estocástico aplicado al RSI de 14 días, suavizado a 3: va de 0 a "
        f"100 y por encima de {ALTO_STOCHRSI} o por debajo de {BAJO_STOCHRSI} está en "
        "un extremo. Gira antes que el RSI, pero también da más falsas alarmas. "
        "Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


RUMBOS_KAMA = {
    "sube": "↗️ La media sube",
    "baja": "↘️ La media baja",
    "quieta": "➡️ La media está quieta",
}


def formatear_kama(coin_id: str, k: Kama, currency: str) -> str:
    """Respuesta de /kama."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lado = "por encima" if k.separado > 0 else "por debajo"
    cuanto = f"{abs(k.separado):.2f}".replace(".", ",")
    eficiencia = round(k.eficiencia * 100)
    texto = [
        f"🦎 <b>{_nombre(coin_id)}</b>: media de Kaufman "
        f"<b>{simbolo}{_num(k.valor)}</b>",
        "",
        f"{RUMBOS_KAMA[k.rumbo]} y el precio va un {cuanto} % {lado}",
        f"Eficiencia de 10 días: <b>{eficiencia} de 100</b>",
    ]
    if k.eficiencia < RUIDO_KAMA:
        texto.append(
            "🌀 Va a tirones: la media apenas se mueve para no hacer caso del ruido"
        )
    else:
        texto.append("🎯 Va bastante limpio hacia un lado: la media lo sigue de cerca")
    texto.append(
        "<i>Mira cuánto ha avanzado el precio en 10 días contra todo lo que ha "
        "subido y bajado por el camino. Cuanto más recto va, más deprisa le sigue la "
        "media; a tirones, se queda quieta. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_zigzag(
    coin_id: str, z: ZigZag, horas: float, currency: str, incompleto: bool = False
) -> str:
    """Respuesta de /zigzag."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    umbral = f"{z.umbral:g}".replace(".", ",")
    texto = [
        f"〰️ <b>{_nombre(coin_id)}</b>: sus giros de más del {umbral} % en los "
        f"{nombre_periodo(horas)}",
        "",
    ]
    for sube, icono, nombre in ((True, "📈", "Subidas"), (False, "📉", "Bajadas")):
        media = z.media(sube)
        if media is None:
            texto.append(f"{icono} {nombre}: ninguna")
            continue
        cuantas = sum(1 for t in z.tramos if (t.pct > 0) == sube)
        texto.append(
            f"{icono} {nombre}: {cuantas}, de media <b>{pct(media[0])}</b> "
            f"en {round(media[1])} días"
        )
    texto += ["", "Últimos giros:"]
    for g in z.giros[-4:]:
        icono = "🔺 Techo" if g.tipo == "techo" else "🔻 Suelo"
        texto.append(f"{icono} el {g.dia:%d/%m} a {simbolo}{_num(g.precio)}")

    e = z.extremo
    girar = f"{simbolo}{_num(z.para_girar)}"
    texto.append("")
    if e.tipo == "techo":
        if e.dia == z.hoy:
            texto.append(
                f"🔺 Hoy marca lo más alto de la subida. Si cae a {girar}, "
                "ahí habrá un techo"
            )
        else:
            texto.append(
                f"🔺 Lo más alto de esta subida, {simbolo}{_num(e.precio)} el "
                f"{e.dia:%d/%m}; va un {pct(z.desde_extremo)}. Si cae a {girar}, "
                "será un techo y empezará una bajada"
            )
    elif e.dia == z.hoy:
        texto.append(
            f"🔻 Hoy marca lo más bajo de la bajada. Si sube a {girar}, "
            "ahí habrá un suelo"
        )
    else:
        texto.append(
            f"🔻 Lo más bajo de esta bajada, {simbolo}{_num(e.precio)} el "
            f"{e.dia:%d/%m}; va un {pct(z.desde_extremo)}. Si sube a {girar}, "
            "será un suelo y empezará una subida"
        )
    if incompleto:
        texto.append(f"<i>Solo tengo desde el {z.desde:%d/%m}</i>")
    texto.append(
        "<i>Une los techos y los suelos de verdad: un giro cuenta cuando el precio "
        f"se da la vuelta más de un {umbral} %. El último tramo aún puede alargarse. "
        "Cambia el % al final, como /zigzag btc 90d 10%. Sale de lo guardado y no "
        "es un consejo</i>"
    )
    return "\n".join(texto)


SEÑALES_COPPOCK = {
    "compra": "🟢 <b>Hoy gira hacia arriba por debajo de cero</b>: es la señal de "
    "Coppock, la de que una bajada larga puede estar acabando",
    "cuidado": "🟠 <b>Hoy gira hacia abajo por encima de cero</b>: la subida pierde "
    "fuerza. Coppock no la usaba para vender, pero es para estar atento",
}


def formatear_coppock(coin_id: str, c: Coppock) -> str:
    """Respuesta de /coppock."""

    def uno(x: float) -> str:
        return f"{x:+.1f}".replace(".", ",")

    flecha = "↗️" if c.valor > c.ayer else "↘️" if c.valor < c.ayer else "➡️"
    lado = "por encima de cero" if c.valor > 0 else "por debajo de cero"
    texto = [
        f"📐 <b>{_nombre(coin_id)}</b>: curva de Coppock "
        f"<b>{uno(c.valor)}</b> {flecha}",
        f"<i>Ayer {uno(c.ayer)} · anteayer {uno(c.anteayer)}</i>",
        "",
    ]
    if c.señal:
        texto.append(SEÑALES_COPPOCK[c.señal])
    elif c.valor < 0:
        sube = c.valor > c.ayer
        texto.append(
            f"🔻 Va {lado} y "
            + ("ya está subiendo" if sube else "sigue bajando: aún no hay señal")
        )
    elif c.valor >= c.ayer:
        texto.append(f"🔺 Va {lado} y subiendo: la subida de fondo sigue")
    else:
        texto.append(f"🔺 Va {lado}, pero bajando: la subida pierde empuje")
    texto.append(
        "<i>Suma lo que ha cambiado el precio en 14 y en 11 días y lo suaviza en 10, "
        "pesando más los últimos. La señal es el giro hacia arriba cuando aún está "
        "por debajo de cero. Coppock la hizo con meses; aquí va con días. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_FISHER = {
    "alta": "🔥 <b>Estirada por arriba</b>: ha subido mucho para lo que suele en diez "
    "días y suele darse la vuelta pronto",
    "baja": "🧊 <b>Estirada por abajo</b>: ha bajado mucho para lo que suele en diez "
    "días y suele rebotar pronto",
    "media": "😐 <b>En la zona normal</b>",
}


def formatear_fisher(coin_id: str, f: Fisher) -> str:
    """Respuesta de /fisher."""

    def dos(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    flecha = "↗️" if f.valor > f.ayer else "↘️" if f.valor < f.ayer else "➡️"
    texto = [
        f"🎣 <b>{_nombre(coin_id)}</b>: Fisher <b>{dos(f.valor)}</b> {flecha}",
        f"<i>Ayer {dos(f.ayer)} · anteayer {dos(f.anteayer)}</i>",
        "",
        LECTURAS_FISHER[f.zona],
    ]
    if f.giro == "sube":
        fuerte = (
            " desde muy abajo: es el giro que más cuenta"
            if f.ayer <= -EXTREMO_FISHER
            else ""
        )
        texto.append(f"↩️ Hoy se ha dado la vuelta hacia arriba{fuerte}")
    elif f.giro == "baja":
        fuerte = (
            " desde muy arriba: es el giro que más cuenta"
            if f.ayer >= EXTREMO_FISHER
            else ""
        )
        texto.append(f"↪️ Hoy se ha dado la vuelta hacia abajo{fuerte}")
    extremo = f"{EXTREMO_FISHER:g}".replace(".", ",")
    texto.append(
        "<i>Mira dónde cae el precio entre lo más alto y lo más bajo de 10 días y lo "
        f"estira para que los extremos se vean claros: más allá de ±{extremo} está "
        "estirado. La señal es darse la vuelta (cruzar la de ayer), mejor cuanto más "
        "lejos de cero. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_KLINGER = {
    "sube": "📈 <b>Por encima de cero</b>: lo negociado va más en los días de subida",
    "baja": "📉 <b>Por debajo de cero</b>: lo negociado va más en los días de bajada",
}
CRUCES_KLINGER = {
    "sube": "🔀 Hoy ha cruzado su señal hacia arriba: entra volumen comprando",
    "baja": "🔀 Hoy ha cruzado su señal hacia abajo: entra volumen vendiendo",
}


def formatear_klinger(coin_id: str, k: Klinger) -> str:
    """Respuesta de /klinger."""

    def dos(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    flecha = "↗️" if k.valor > k.ayer else "↘️" if k.valor < k.ayer else "➡️"
    texto = [
        f"🌊 <b>{_nombre(coin_id)}</b>: Klinger <b>{dos(k.valor)}</b> {flecha}",
        f"<i>Señal {dos(k.señal)} · ayer {dos(k.ayer)}</i>",
        "",
        LECTURAS_KLINGER[k.lado],
    ]
    if k.cruce:
        texto.append(CRUCES_KLINGER[k.cruce])
    elif (k.valor > k.señal) != (k.lado == "sube"):
        texto.append("⚠️ Pero va por el otro lado de su señal: el empuje se acaba")
    texto.append(
        "<i>Pesa lo negociado cada día por lo que se mueve el precio y hacia dónde, y "
        "compara la media de 34 días con la de 55. La señal es su media de 13. Va "
        "dividido por el volumen normal, para que se lea igual en todas. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


CRUCES_MCGINLEY = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_mcginley(coin_id: str, m: McGinley, currency: str) -> str:
    """Respuesta de /mcginley."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lado = "por encima" if m.separado > 0 else "por debajo"
    cuanto = f"{abs(m.separado):.2f}".replace(".", ",")
    texto = [
        f"🧭 <b>{_nombre(coin_id)}</b>: media de McGinley "
        f"<b>{simbolo}{_num(m.valor)}</b>",
        f"<i>La normal de {PERIODO_MCGINLEY} días, {simbolo}{_num(m.media)}</i>",
        "",
        f"{RUMBOS_KAMA[m.rumbo]} y el precio va un {cuanto} % {lado}",
    ]
    if m.cruce:
        texto.append(CRUCES_MCGINLEY[m.cruce])
    texto.append(
        f"<i>Una media de {PERIODO_MCGINLEY} días que cambia de velocidad sola: con el "
        "precio por encima frena, para no salirse con cada tirón, y con el precio por "
        "debajo corre, para no quedarse atrás en las caídas. Sale de lo guardado y no "
        "es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_QSTICK = {
    "verdes": "🟩 <b>Mandan las verdes</b>: de media cierra por encima de como abre",
    "rojas": "🟥 <b>Mandan las rojas</b>: de media cierra por debajo de como abre",
    "nadie": "⬜ <b>Empate</b>: ni las verdes ni las rojas se imponen",
}
CRUCES_QSTICK = {
    "sube": "🔀 Hoy ha pasado de rojo a verde",
    "baja": "🔀 Hoy ha pasado de verde a rojo",
}


def formatear_qstick(coin_id: str, q: Qstick) -> str:
    """Respuesta de /qstick."""

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    flecha = "↗️" if q.valor > q.ayer else "↘️" if q.valor < q.ayer else "➡️"
    texto = [
        f"🕯️ <b>{_nombre(coin_id)}</b>: Qstick <b>{pct(q.valor)}</b> al día {flecha}",
        f"<i>Ayer {pct(q.ayer)}</i>",
        "",
        LECTURAS_QSTICK[q.manda],
        f"En {PERIODO_QSTICK} días: {q.verdes} 🟩 y {q.rojas} 🟥",
    ]
    if q.cruce:
        texto.append(CRUCES_QSTICK[q.cruce])
    texto.append(
        f"<i>La media de {PERIODO_QSTICK} días de lo que va de la apertura al cierre "
        "de cada día: no cuenta cuántas verdes hay, sino cuánto pesan. La de hoy va "
        "hasta ahora. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_STC = {
    "alta": "🔥 <b>Arriba del todo</b>: el ciclo va de subida",
    "baja": "🧊 <b>Abajo del todo</b>: el ciclo va de bajada",
    "media": "🔄 <b>Cambiando de lado</b>: va de un extremo al otro",
}
SEÑALES_STC = {
    "compra": f"🟢 Hoy ha salido de abajo (pasa de {BAJO_STC}): el ciclo gira a subir",
    "venta": f"🔴 Hoy ha salido de arriba (baja de {ALTO_STC}): el ciclo gira a bajar",
}


def formatear_stc(coin_id: str, s: Stc) -> str:
    """Respuesta de /stc."""
    # Con los redondeados: «100 ↗️, ayer 100» parece un fallo.
    hoy, ayer = round(s.valor), round(s.ayer)
    flecha = "↗️" if hoy > ayer else "↘️" if hoy < ayer else "➡️"
    texto = [
        f"🌀 <b>{_nombre(coin_id)}</b>: ciclo de Schaff <b>{s.valor:.0f}</b> {flecha}  "
        f"<i>(de 0 a 100; ayer {s.ayer:.0f})</i>",
        "",
        LECTURAS_STC[s.zona],
    ]
    if s.señal:
        texto.append(SEÑALES_STC[s.señal])
    texto.append(
        "<i>El MACD de 23 y 50 días pasado dos veces por un estocástico de 10: va de "
        "0 a 100 y gira antes que el MACD. Por encima de "
        f"{ALTO_STC} va de subida y por debajo de {BAJO_STC}, de bajada; la señal es "
        "salir de ahí. Pasa mucho tiempo en los extremos, eso es normal. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_pvt(coin_id: str, p: Pvt) -> str:
    """Respuesta de /pvt."""

    def uno(x: float) -> str:
        return f"{x:+.1f}".replace(".", ",")

    texto = [
        f"📊 <b>{_nombre(coin_id)}</b>: precio por volumen en {DIAS_PVT} días",
        "",
        f"Precio {_flecha(p.cambio)} {uno(p.cambio)} %",
        f"Sumando cada día: {uno(p.suma)} % · pesando el volumen: "
        f"<b>{uno(p.pesado)} %</b>",
        f"<code>{sparkline(p.serie)}</code>  PVT",
        "",
        LECTURAS_OBV[p.lectura],
        "<i>Suma lo que cambia el precio cada día, pesando más los días de más "
        "volumen. Si pesando da más que sin pesar, las subidas llevan más dinero que "
        "las bajadas. Como /obv, pero cuenta cuánto se mueve cada día y no solo hacia "
        "dónde. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


def formatear_eom(coin_id: str, e: Eom) -> str:
    """Respuesta de /eom."""

    def dos(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    flecha = "↗️" if e.valor > e.ayer else "↘️" if e.valor < e.ayer else "➡️"
    hacia = "subir" if e.lado == "sube" else "bajar"
    lectura = {
        "facil": f"🪶 <b>Le cuesta poco {hacia}</b>: se mueve mucho con poco volumen",
        "cuesta": f"🧱 <b>Le cuesta {hacia}</b>: necesita mucho volumen para moverse",
        "normal": f"🚶 <b>Tira a {hacia}</b>, con la soltura de siempre",
    }[e.soltura]
    texto = [
        f"🛝 <b>{_nombre(coin_id)}</b>: facilidad de movimiento <b>{dos(e.valor)}</b> "
        f"{flecha}",
        f"<i>Ayer {dos(e.ayer)} · lo normal estos días, ±{dos(e.normal)[1:]}</i>",
        "",
        lectura,
    ]
    if e.cruce:
        texto.append(
            "🔀 Hoy ha pasado a positivo: ahora le cuesta menos subir"
            if e.cruce == "sube"
            else "🔀 Hoy ha pasado a negativo: ahora le cuesta menos bajar"
        )
    texto.append(
        f"<i>La media de {PERIODO_EOM} días de lo que se mueve el centro de cada día, "
        "por lo ancho que fue y entre lo que se negoció. Mucho movimiento con poco "
        "volumen es que nadie le pone freno. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_RVI = {
    "sube": "💪 <b>Con vigor hacia arriba</b>: suele cerrar más alto de como abre",
    "baja": "🥀 <b>Sin vigor</b>: suele cerrar más bajo de como abre",
}
CRUCES_RVI = {
    "sube": "🔀 Hoy ha cruzado su señal hacia arriba: coge fuerza",
    "baja": "🔀 Hoy ha cruzado su señal hacia abajo: pierde fuerza",
}


def formatear_rvi(coin_id: str, r: Rvi) -> str:
    """Respuesta de /rvi."""

    def dos(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    flecha = "↗️" if r.valor > r.ayer else "↘️" if r.valor < r.ayer else "➡️"
    parte = round(abs(r.valor) * 100)
    hacia = "subida" if r.lado == "sube" else "bajada"
    texto = [
        f"⚡ <b>{_nombre(coin_id)}</b>: vigor <b>{dos(r.valor)}</b> {flecha}",
        f"<i>Señal {dos(r.señal)} · ayer {dos(r.ayer)}</i>",
        "",
        LECTURAS_RVI[r.lado],
        f"De lo que recorre cada día, el {parte} % acaba en {hacia}",
    ]
    if r.cruce:
        texto.append(CRUCES_RVI[r.cruce])
    texto.append(
        f"<i>Compara lo que va de la apertura al cierre con lo que va de lo más bajo a "
        f"lo más alto, en {PERIODO_RVI} días. En las subidas sanas cierra arriba; si "
        "deja de hacerlo, se cansa. La señal es su media de cuatro días. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


CRUCES_TEMA = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_tema(coin_id: str, t: Tema, currency: str) -> str:
    """Respuesta de /tema."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    texto = [
        f"🎯 <b>{_nombre(coin_id)}</b>: media triple de {PERIODO_TEMA} días "
        f"<b>{simbolo}{_num(t.valor)}</b>",
        f"<i>La exponencial normal, {simbolo}{_num(t.normal)}</i>",
        "",
        ("📈 Sube" if t.lado == "sube" else "📉 Baja")
        + f" y el precio va un {pct(t.separado)} de ella (de la normal, "
        f"{pct(t.separado_normal)})",
    ]
    if t.cruce:
        texto.append(CRUCES_TEMA[t.cruce])
    texto.append(
        "<i>Tres medias exponenciales una encima de otra, combinadas para quitarles "
        "el retraso: en línea recta va justo en el precio, y la normal, unos días "
        "detrás. Gira antes, pero se deja engañar más por un tirón. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


COLORES_IMPULSO = {"verde": "🟩", "rojo": "🟥", "azul": "🟦"}
LECTURAS_IMPULSO = {
    "verde": "Suben la media y el empuje a la vez: para Elder, no es día de vender",
    "rojo": "Bajan la media y el empuje a la vez: para Elder, no es día de comprar",
    "azul": "La media y el empuje no van juntos: ni una cosa ni otra",
}


def formatear_impulso(coin_id: str, i: Impulso) -> str:
    """Respuesta de /impulso."""
    tira = "".join(COLORES_IMPULSO[c] for c in i.colores[-TIRA_IMPULSO:])
    dias = "1 día" if i.racha == 1 else f"{i.racha} días"
    texto = [
        f"{COLORES_IMPULSO[i.hoy]} <b>{_nombre(coin_id)}</b>: impulso <b>{i.hoy}</b>",
        f"<code>{tira}</code> <i>(hoy, a la derecha)</i>",
        "",
        LECTURAS_IMPULSO[i.hoy],
    ]
    if len(i.colores) > 1 and i.ayer != i.hoy:
        texto.append(f"🔀 Hoy ha cambiado: ayer era {i.ayer}")
    else:
        texto.append(f"Lleva {dias} así")
    texto.append(
        f"<i>El sistema de Elder: verde si suben la media de {MEDIA_IMPULSO} días y "
        "el histograma del MACD, rojo si bajan las dos y azul si no se ponen de "
        "acuerdo. No dice cuándo entrar, sino cuándo no ir contra corriente. Sale "
        "de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


SALTOS_CHANDELIER = {
    "baja": "🚨 Hoy ha perdido el stop: para LeBeau, toca salir",
    "sube": "🔀 Hoy ha pasado el stop de quien apostaba a la baja",
}


def formatear_chandelier(coin_id: str, c: Chandelier, currency: str) -> str:
    """Respuesta de /chandelier."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"🕯️ <b>{_nombre(coin_id)}</b>: stop en <b>{simbolo}{_num(c.largo)}</b>",
        f"<i>Ahora {simbolo}{_num(c.ahora)} · se mueve unos {simbolo}{_num(c.atr)} "
        "al día</i>",
        "",
    ]
    if c.lado == "sube":
        caida = f"{c.distancia:.1f}".replace(".", ",")
        texto.append(f"🛡️ Le queda un {caida} % de caída para tocarlo")
        if c.largo > c.ayer_largo:
            texto.append(f"Ha subido desde ayer ({simbolo}{_num(c.ayer_largo)})")
    else:
        texto.append(
            f"📉 Va por debajo. El de quien apuesta a la baja está en "
            f"{simbolo}{_num(c.corto)}"
        )
    if c.salto:
        texto.append(SALTOS_CHANDELIER[c.salto])
    texto.append(
        f"<i>La salida de LeBeau: lo más alto de {PERIODO_CHANDELIER} días menos "
        f"{VECES_CHANDELIER} veces lo que se mueve en un día normal (el ATR). Sube "
        "cuando el precio marca máximos y así no te saca el meneo de cada día. Si "
        "baja, quédate con el que tenías. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_ALLIGATOR = {
    "arriba": "📈 <b>Come hacia arriba</b>: los labios encima de los dientes y "
    "estos de la mandíbula",
    "abajo": "📉 <b>Come hacia abajo</b>: los labios debajo de los dientes y "
    "estos de la mandíbula",
    "duerme": "😴 <b>Duerme</b>: las tres líneas enredadas, sin tendencia",
}


def formatear_alligator(coin_id: str, a: Alligator, currency: str) -> str:
    """Respuesta de /alligator."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    dias = "1 día" if a.dias == 1 else f"{a.dias} días"
    texto = [
        f"🐊 <b>{_nombre(coin_id)}</b>: {LECTURAS_ALLIGATOR[a.estado]}",
        "",
        f"Labios {simbolo}{_num(a.labios)} · dientes {simbolo}{_num(a.dientes)} · "
        f"mandíbula {simbolo}{_num(a.mandibula)}",
        f"<i>Ahora {simbolo}{_num(a.ahora)}</i>",
    ]
    if a.despierta:
        texto.append("⏰ Hoy se ha despertado")
    else:
        texto.append(f"Lleva {dias} así")
    if a.estado != "duerme":
        abierta = f"{a.abierta:.1f}".replace(".", ",")
        texto.append(f"Con la boca abierta un {abierta} % del precio")
    texto.append(
        "<i>Tres medias de Bill Williams del centro de cada día: la mandíbula (13 "
        "días, adelantada 8), los dientes (8, adelantada 5) y los labios (5, "
        "adelantada 3). Enredadas, el mercado duerme y es mejor no hacer nada; "
        "cuando se abren en orden, come. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_CONNORS = {
    "alto": "🔥 <b>Sobrecompra</b>: ha corrido mucho en pocos días, suele aflojar",
    "bajo": "🧊 <b>Sobreventa</b>: ha caído mucho en pocos días, suele rebotar",
    "medio": "😐 En medio: nada fuera de lo normal",
}


def formatear_connors(coin_id: str, c: Connors) -> str:
    """Respuesta de /connors."""

    def num(x: float) -> str:
        return f"{x:.0f}"

    if c.racha > 0:
        racha = f"{c.racha} {'día' if c.racha == 1 else 'días'} subiendo"
    elif c.racha < 0:
        racha = f"{-c.racha} {'día' if c.racha == -1 else 'días'} bajando"
    else:
        racha = "hoy igual que ayer"
    texto = [
        f"🎯 <b>{_nombre(coin_id)}</b>: RSI de Connors <b>{num(c.valor)}</b> "
        f"<i>(ayer {num(c.ayer)})</i>",
        LECTURAS_CONNORS[c.zona],
        "",
        f"• RSI de 3 días: {num(c.rsi)}",
        f"• La racha ({racha}): {num(c.rsi_racha)}",
        f"• Hoy le ha ido mejor que al {num(c.puesto)} % de los últimos "
        f"{RANGO_CONNORS} días",
        f"<i>La media de las tres, de 0 a 100. Por encima de {ALTO_CONNORS} suele "
        f"aflojar y por debajo de {BAJO_CONNORS} rebotar, en cuestión de días: es "
        "para movimientos cortos, no para la tendencia. Connors compara con 100 "
        "días; aquí van 60, para que salga con los 90 que guarda el bot. Sale de lo "
        "guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


ROTURAS_FRACTALES = {
    "sube": "🚀 <b>Ha roto el último techo</b>: para Williams, señal de compra",
    "baja": "🕳️ <b>Ha perdido el último suelo</b>: para Williams, señal de venta",
}


def formatear_fractales(coin_id: str, f: Fractales, currency: str) -> str:
    """Respuesta de /fractales."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def lejos(precio: float) -> str:
        return f"{(precio / f.ahora - 1) * 100:+.1f} %".replace(".", ",")

    texto = [f"🔱 <b>{_nombre(coin_id)}</b>: fractales de Williams", ""]
    if f.techo:
        texto.append(
            f"🔺 Último techo {simbolo}{_num(f.techo.precio)}, "
            f"{_hace_dias((f.hoy - f.techo.dia).days)} <i>({lejos(f.techo.precio)})</i>"
        )
    else:
        texto.append("🔺 Sin techos en lo guardado")
    if f.suelo:
        texto.append(
            f"🔻 Último suelo {simbolo}{_num(f.suelo.precio)}, "
            f"{_hace_dias((f.hoy - f.suelo.dia).days)} <i>({lejos(f.suelo.precio)})</i>"
        )
    else:
        texto.append("🔻 Sin suelos en lo guardado")
    texto += [f"<i>Ahora {simbolo}{_num(f.ahora)}</i>", ""]
    if f.rotura:
        texto.append(ROTURAS_FRACTALES[f.rotura])
    elif f.techo and f.suelo:
        texto.append("↔️ Sigue entre los dos")
    texto.append(
        "<i>Un techo es el día más alto entre los dos de antes y los dos de "
        "después, y un suelo, el más bajo. Por eso no se sabe hasta dos días "
        "después. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


CRUCES_PMO = {
    "sube": "🔀 Hoy ha cruzado su señal hacia arriba",
    "baja": "🔀 Hoy ha cruzado su señal hacia abajo",
}


def formatear_pmo(coin_id: str, p: Pmo) -> str:
    """Respuesta de /pmo."""

    def num(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    if p.lado == "sube":
        lado = "📈 Por encima de cero: el empuje es de subida"
    elif p.lado == "baja":
        lado = "📉 Por debajo de cero: el empuje es de bajada"
    else:
        lado = "😐 En cero: ni sube ni baja"
    gira = {
        "sube": "y va a más",
        "baja": "y va a menos",
        "igual": "y no se mueve",
    }[p.gira]
    texto = [
        f"🧲 <b>{_nombre(coin_id)}</b>: PMO <b>{num(p.valor)}</b> "
        f"<i>(señal {num(p.señal)})</i>",
        "",
        f"{lado}, {gira} <i>(ayer {num(p.ayer)})</i>",
    ]
    if p.cruce:
        texto.append(CRUCES_PMO[p.cruce])
    texto.append(
        "<i>El oscilador de DecisionPoint: lo que cambia el precio cada día, en %, "
        "suavizado dos veces y por 10. Subiendo un 1 % al día se queda en 10. "
        "Cuenta más el cruce con su señal que el número, y cada cripto tiene sus "
        "propios extremos. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_nvi(coin_id: str, n: Nvi) -> str:
    """Respuesta de /nvi."""

    def pct(x: float) -> str:
        return f"{x:+.1f} %".replace(".", ",")

    if n.encima:
        lectura = (
            f"🟢 <b>Por encima de su media de {MEDIA_NVI} días</b>: los días "
            "tranquilos van a más, que para Fosback es buena señal"
        )
    else:
        lectura = (
            f"🔴 <b>Por debajo de su media de {MEDIA_NVI} días</b>: los días "
            "tranquilos van a menos"
        )
    texto = [
        f"🤫 <b>{_nombre(coin_id)}</b>: volumen negativo en {DIAS_NVI} días",
        "",
        f"🌙 Los {n.dias_tranquilos} días de menos volumen que el anterior: "
        f"{pct(n.tranquilos)}",
        f"📣 Los de más volumen: {pct(n.movidos)}",
        f"<i>Todo el tramo, {pct(n.cambio)}</i>",
        "",
        lectura,
        "<i>Se dice que los días tranquilos los mueve quien sabe lo que hace y los "
        "movidos, la gente que entra en tropel. El índice solo suma los primeros. "
        "Fosback lo compara con la media de un año; aquí, con la de 30 días, que es "
        "lo que da lo guardado. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_LAGUERRE = {
    "alto": "🔥 <b>Sobrecompra</b>: lleva días empujando arriba",
    "bajo": "🧊 <b>Sobreventa</b>: lleva días empujando abajo",
    "medio": "😐 En medio",
}
CRUCES_LAGUERRE = {
    "sube": "🔀 Hoy ha salido de la sobreventa: para Ehlers, señal de compra",
    "baja": "🔀 Hoy ha salido de la sobrecompra: para Ehlers, señal de venta",
}


def formatear_laguerre(coin_id: str, r: Laguerre) -> str:
    """Respuesta de /laguerre."""
    # Con el 0 y el 100 al final y quitados después: así la altura es la de
    # verdad y no la de esos días, que un 10 saldría como barra llena.
    rayita = sparkline([*r.dias, 0, 100])[:-2]
    texto = [
        f"🌀 <b>{_nombre(coin_id)}</b>: RSI de Laguerre <b>{r.valor:.0f}</b> "
        f"<i>(ayer {r.ayer:.0f})</i>",
        LECTURAS_LAGUERRE[r.zona],
        f"<code>{rayita}</code> <i>(dos semanas)</i>",
    ]
    if r.cruce:
        texto.append(CRUCES_LAGUERRE[r.cruce])
    gamma = f"{GAMMA_LAGUERRE:g}".replace(".", ",")
    texto.append(
        f"<i>El de John Ehlers, con un filtro de Laguerre (gamma {gamma}) en vez de "
        f"medias: reacciona casi tan rápido como el precio y apenas tiembla. Por "
        f"encima de {ALTO_LAGUERRE} está en sobrecompra y por debajo de "
        f"{BAJO_LAGUERRE} en sobreventa, y se pega a 100 o a 0 en cuanto hay "
        "tendencia: lo que cuenta es cuando sale. Sale de lo guardado y no es un "
        "consejo</i>"
    )
    return "\n".join(texto)


CRUCES_ZLEMA = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_zlema(coin_id: str, z: Zlema, currency: str) -> str:
    """Respuesta de /zlema."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    texto = [
        f"⚡ <b>{_nombre(coin_id)}</b>: media sin retraso de {PERIODO_ZLEMA} días "
        f"<b>{simbolo}{_num(z.valor)}</b>",
        f"<i>La exponencial normal, {simbolo}{_num(z.normal)}</i>",
        "",
        ("📈 Sube" if z.lado == "sube" else "📉 Baja")
        + f" y el precio va un {pct(z.separado)} de ella (de la normal, "
        f"{pct(z.separado_normal)})",
    ]
    if z.cruce:
        texto.append(CRUCES_ZLEMA[z.cruce])
    texto.append(
        f"<i>La de Ehlers y Way: antes de hacer la media, a cada precio le suma lo "
        f"que ha cambiado en {RETRASO_ZLEMA} días, que es lo que se queda atrás una "
        "exponencial normal. Gira casi a la vez que el precio, pero con un tirón "
        "se pasa de largo. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LADOS_GUPPY = {
    "sube": "📈 <b>Al alza</b>: todas las rápidas van por encima de las lentas",
    "baja": "📉 <b>A la baja</b>: todas las rápidas van por debajo de las lentas",
    "cruzadas": "🔀 <b>Sin tendencia</b>: las rápidas se enredan con las lentas",
}
CRUCES_GUPPY = {
    "sube": "🚀 Hoy las rápidas han pasado por encima de todas las lentas",
    "baja": "🪂 Hoy las rápidas han caído por debajo de todas las lentas",
}


def formatear_guppy(coin_id: str, g: Guppy, currency: str) -> str:
    """Respuesta de /guppy."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def entre(medias: list[float], dias: tuple[int, ...]) -> str:
        return (
            f"de {dias[0]} a {dias[-1]} días: {simbolo}{_num(min(medias))} a "
            f"{simbolo}{_num(max(medias))}"
        )

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    texto = [
        f"🐟 <b>{_nombre(coin_id)}</b>: las medias de Guppy",
        f"Las rápidas, {entre(g.rapidas, RAPIDAS_GUPPY)}",
        f"Las lentas, {entre(g.lentas, LENTAS_GUPPY)}",
        "",
        LADOS_GUPPY[g.lado],
    ]
    if g.cruce:
        texto.append(CRUCES_GUPPY[g.cruce])
    # A dos decimales, lo que no se ve no es separarse ni acercarse.
    cambio = round(abs(g.hueco), 2) - round(abs(g.hueco_ayer), 2)
    if g.lado != "cruzadas" and cambio:
        van = "se separan" if cambio > 0 else "se acercan"
        texto.append(
            f"↔ Entre unas y otras, un {pct(g.hueco)}, y {van} "
            f"(ayer, {pct(g.hueco_ayer)})"
        )
    abiertas = round(g.ancho_lentas, 2) - round(g.ancho_lentas_ayer, 2)
    if abiertas:
        ancho = f"{g.ancho_lentas:.2f} %".replace(".", ",")
        texto.append(
            f"Las lentas ocupan un {ancho} y están más abiertas que ayer: quien "
            "aguanta lo tiene claro"
            if abiertas > 0
            else f"Las lentas ocupan un {ancho} y están más juntas que ayer: quien "
            "aguanta empieza a dudar"
        )
    texto.append(
        "<i>Las de Daryl Guppy: seis medias exponenciales rápidas, las de quien "
        "entra y sale, y seis lentas, las de quien aguanta. Si las rápidas se "
        "despegan de las lentas hay tendencia; si se enredan, no. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


SENALES_ACELERADOR = {
    "sube": "🟢 Lo que buscaba Williams para entrar al alza",
    "baja": "🔴 Lo que buscaba Williams para entrar a la baja",
}


def formatear_acelerador(coin_id: str, a: Acelerador, currency: str) -> str:
    """Respuesta de /acelerador."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    signo = "-" if a.valor < 0 else "+"
    pct = f"{a.pct:+.2f} %".replace(".", ",")
    verde = a.verdes[-1]
    texto = [
        f"🏎️ <b>{_nombre(coin_id)}</b>: acelerador <b>{signo}{simbolo}"
        f"{_num(abs(a.valor))}</b> <i>({pct} del precio)</i>",
        "".join("🟩" if v else "🟥" for v in a.verdes),
        "",
        ("📈 El impulso coge fuerza" if verde else "📉 El impulso pierde fuerza")
        + (
            ", desde hoy"
            if a.seguidas == 1
            else f": {a.seguidas} {'verdes' if verde else 'rojas'} seguidas"
        ),
    ]
    if a.cruce == "sube":
        texto.append("🔀 Hoy ha cruzado el cero hacia arriba")
    elif a.cruce == "baja":
        texto.append("🔀 Hoy ha cruzado el cero hacia abajo")
    if a.senal:
        cuantas = "dos" if (a.valor > 0) == verde else "tres"
        lado = "por encima" if a.valor > 0 else "por debajo"
        texto.append(
            f"{SENALES_ACELERADOR[a.senal]}: al menos {cuantas} "
            f"{'verdes' if verde else 'rojas'} {lado} de cero"
        )
    texto.append(
        f"<i>El de Bill Williams: el oscilador de /awesome menos su media de "
        f"{SUAVE_ACELERADOR} días. Cambia antes que el impulso, y el impulso antes "
        "que el precio. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LADOS_BOP = {
    "compradores": "🐂 <b>Mandan los compradores</b>: de media, cada día cierra por "
    "encima de donde abre",
    "vendedores": "🐻 <b>Mandan los vendedores</b>: de media, cada día cierra por "
    "debajo de donde abre",
    "empate": "🤝 <b>Igualados</b>: lo que ganan unos días lo pierden otros",
}
CRUCES_BOP = {
    "compradores": "🔀 Hoy pasan a mandar los compradores",
    "vendedores": "🔀 Hoy pasan a mandar los vendedores",
}


def formatear_bop(coin_id: str, b: Bop) -> str:
    """Respuesta de /bop."""

    def dos(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    flecha = "↗️" if b.media > b.ayer else "↘️" if b.media < b.ayer else "➡️"
    if b.hoy > 0:
        hoy = "va cerrando por encima de donde abrió"
    elif b.hoy < 0:
        hoy = "va cerrando por debajo de donde abrió"
    else:
        hoy = "va donde abrió"
    texto = [
        f"⚖️ <b>{_nombre(coin_id)}</b>: balance de poder <b>{dos(b.media)}</b> {flecha}",
        f"<i>Media de {PERIODO_BOP} días · ayer {dos(b.ayer)}</i>",
        "",
        LADOS_BOP[b.lado],
        f"Hoy, {dos(b.hoy)}: {hoy}",
        f"En {PERIODO_BOP} días, {_veces(b.compradores, 'día', 'días')} para los "
        f"compradores y {b.vendedores} para los vendedores",
    ]
    if b.cruce:
        texto.append(CRUCES_BOP[b.cruce])
    texto.append(
        "<i>El de Igor Livshin: lo que va de la apertura al cierre de cada día entre "
        "lo que va de lo más bajo a lo más alto, de -1 a +1. Con los días de aquí, de "
        "medianoche a medianoche. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LADOS_VIDYA = {"sube": "📈 Sube", "baja": "📉 Baja", "quieta": "⏸️ Quieta"}
CRUCES_VIDYA = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_vidya(coin_id: str, v: Vidya, currency: str) -> str:
    """Respuesta de /vidya."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    # Los cortes son míos, Chande no da ninguno: por debajo de 20 apenas avanza.
    if v.impulso >= 60:
        ritmo = "va con decisión y la media le sigue de cerca"
    elif v.impulso <= 20:
        ritmo = "va a tirones, así que la media casi no se mueve"
    else:
        ritmo = "va a medias"
    texto = [
        f"🦎 <b>{_nombre(coin_id)}</b>: media de Chande de {PERIODO_VIDYA} días "
        f"<b>{simbolo}{_num(v.valor)}</b>",
        f"<i>La exponencial normal, {simbolo}{_num(v.normal)}</i>",
        "",
        f"{LADOS_VIDYA[v.lado]} y el precio va un {pct(v.separado)} de ella (de la "
        f"normal, {pct(v.separado_normal)})",
        f"🏃 Hoy corre al {v.impulso:.0f} % de la normal: el precio {ritmo}",
    ]
    if v.cruce:
        texto.append(CRUCES_VIDYA[v.cruce])
    texto.append(
        f"<i>La de Tushar Chande: una exponencial que cada día da más o menos paso al "
        f"precio según su oscilador de {IMPULSO_VIDYA} días. Con tendencia corre; "
        "de lado se queda quieta y no te hace caso de cada tirón. Sale de lo guardado "
        "y no es un consejo</i>"
    )
    return "\n".join(texto)


LADOS_T3 = {"sube": "📈 Sube", "baja": "📉 Baja", "quieta": "⏸️ Quieta"}
GIROS_T3 = {
    "sube": "🔄 Hoy ha girado hacia arriba",
    "baja": "🔄 Hoy ha girado hacia abajo",
}
CRUCES_T3 = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_t3(coin_id: str, m: T3, currency: str) -> str:
    """Respuesta de /t3."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    texto = [
        f"🧵 <b>{_nombre(coin_id)}</b>: media T3 <b>{simbolo}{_num(m.valor)}</b>",
        f"<i>La exponencial de {PERIODO_T3} días, {simbolo}{_num(m.normal)}</i>",
        "",
        f"{LADOS_T3[m.lado]} y el precio va un {pct(m.separado)} de ella (de la "
        f"exponencial, {pct(m.separado_normal)})",
    ]
    if m.giro:
        texto.append(GIROS_T3[m.giro])
    if m.cruce:
        texto.append(CRUCES_T3[m.cruce])
    factor = f"{FACTOR_T3:.1f}".replace(".", ",")
    texto.append(
        f"<i>La de Tim Tillson: seis exponenciales de {PERIODO_T3} días encadenadas "
        f"y mezcladas con un factor de {factor}, para que salga suave sin quedarse "
        "atrás. Se mira sobre todo cuándo gira. Sale de lo guardado y no es un "
        "consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_RWI = {
    "sube": "📈 <b>Subida de verdad</b>: ha subido más de lo que daría el azar",
    "baja": "📉 <b>Bajada de verdad</b>: ha bajado más de lo que daría el azar",
    "azar": "🎲 <b>Al azar</b>: lo que se mueve no pasa de lo que daría tirar "
    "una moneda",
}
CAMBIOS_RWI = {
    "sube": "🔀 Desde hoy: ayer no lo era",
    "baja": "🔀 Desde hoy: ayer no lo era",
    "azar": "🔀 Desde hoy: ayer había tendencia",
}


def formatear_rwi(coin_id: str, r: Rwi) -> str:
    """Respuesta de /rwi."""

    def dos(x: float) -> str:
        return f"{x:.2f}".replace(".", ",")

    texto = [
        f"🎲 <b>{_nombre(coin_id)}</b>: paseo aleatorio",
        f"⬆️ Subida <b>{dos(r.arriba)}</b> <i>(ayer {dos(r.arriba_ayer)})</i>",
        f"⬇️ Bajada <b>{dos(r.abajo)}</b> <i>(ayer {dos(r.abajo_ayer)})</i>",
        "",
        LECTURAS_RWI[r.lectura],
    ]
    if r.lectura != "azar":
        veces = max(r.arriba, r.abajo)
        texto.append(
            f"Mirando {r.dias} días atrás, {dos(veces)} veces lo que se alejaría "
            "al azar"
        )
    if r.cambio:
        texto.append(CAMBIOS_RWI[r.cambio])
    texto.append(
        f"<i>El de Michael Poulos: lo que se ha alejado en 2 a {PERIODO_RWI} días "
        "contra lo que se mueve al día por la raíz de esos días, que es lo que se "
        "alejaría al azar. Por encima de 1, hay tendencia. Sale de lo guardado y no "
        "es un consejo</i>"
    )
    return "\n".join(texto)


ZONAS_SOBRES = {
    "arriba": "🔺 <b>Por encima</b>: se ha escapado de la raya de arriba",
    "abajo": "🔻 <b>Por debajo</b>: se ha caído de la raya de abajo",
    "dentro": "✉️ <b>Dentro</b>: va entre las dos rayas",
}
CAMBIOS_SOBRES = {
    "sale_arriba": "🔀 Hoy se ha salido por arriba",
    "sale_abajo": "🔀 Hoy se ha salido por abajo",
    "vuelve": "🔀 Hoy ha vuelto a entrar",
}


def formatear_sobres(coin_id: str, s: Sobres, currency: str) -> str:
    """Respuesta de /sobres."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    ancho = _decimal(s.pct)
    texto = [
        f"✉️ <b>{_nombre(coin_id)}</b>: sobres a un {ancho} %",
        f"Arriba {simbolo}{_num(s.arriba)}",
        f"Media de {PERIODO_SOBRES} días {simbolo}{_num(s.media)}",
        f"Abajo {simbolo}{_num(s.abajo)}",
        "",
        ZONAS_SOBRES[s.zona] + f", a un {pct(s.separado)} de la media",
    ]
    if s.zona == "dentro":
        sube = (s.arriba / s.ahora - 1) * 100
        baja = (s.abajo / s.ahora - 1) * 100
        texto.append(
            f"Para salirse: {pct(sube)} hacia arriba o {pct(baja)} hacia abajo"
        )
    if s.cambio:
        texto.append(CAMBIOS_SOBRES[s.cambio])
    fuera = s.fuera_arriba + s.fuera_abajo
    texto.append(
        f"En los últimos {s.contados} días cerró fuera {_veces(fuera, 'vez', 'veces')}"
        + (f" ({s.fuera_arriba} arriba y {s.fuera_abajo} abajo)" if fuera else "")
    )
    # Un tercio de los días fuera ya es salirse por costumbre, no por algo raro.
    if fuera * 3 > s.contados and s.pct * 2 <= MAXIMO_SOBRES:
        texto.append(
            "💡 Se sale mucho: para lo que se mueve, el % se queda corto. Prueba con "
            f"/sobres {coin_id} {_decimal(s.pct * 2)}"
        )
    elif not fuera:
        texto.append(
            f"💡 No se ha salido ni una vez: sobra. Prueba con /sobres {coin_id} "
            f"{_decimal(s.pct / 2)}"
        )
    texto.append(
        "<i>Fuera de las rayas, el precio se ha ido más lejos de su media de lo que "
        "suele. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_VHF = {
    "mas": "📈 <b>La tendencia va a más</b>: cada vez se mueve más en una dirección",
    "menos": "📉 <b>La tendencia se apaga</b>: cada vez es más ir y volver",
    "igual": "➡️ <b>Igual que hace una semana</b>",
}


def formatear_vhf(coin_id: str, v: Vhf) -> str:
    """Respuesta de /vhf."""

    def dos(x: float) -> str:
        return f"{x:.2f}".replace(".", ",")

    flecha = {"mas": "↗️", "menos": "↘️", "igual": "➡️"}[v.va]
    movido = f"{abs(v.cambio):.2f} %".replace(".", ",")
    texto = [
        f"📐 <b>{_nombre(coin_id)}</b>: filtro vertical horizontal "
        f"<b>{dos(v.valor)}</b> {flecha}",
        f"<i>Hace {ANTES_VHF} días, {dos(v.antes)}</i>",
        "",
        LECTURAS_VHF[v.va],
        f"El {v.valor * 100:.0f} % de lo que ha ido y venido en {PERIODO_VHF} días le "
        f"ha servido para alejarse, y ha {'subido' if v.hacia == 'sube' else 'bajado'}"
        f" un {movido}",
        "<i>El de Adam White: lo que va del cierre más bajo al más alto entre todo lo "
        "que ha subido y bajado cada día. 1 es en línea recta; cerca de 0, ida y "
        "vuelta. Para ver si va de lado ahora mismo, /lateral. Sale de lo guardado y "
        "no es un consejo</i>",
    ]
    return "\n".join(texto)


LADOS_COG = {
    "sube": "📈 Va por encima de su señal: hacia arriba",
    "baja": "📉 Va por debajo de su señal: hacia abajo",
    "quieto": "➡️ Pegado a su señal",
}
GIROS_COG = {
    "sube": "🔄 Hoy ha girado hacia arriba",
    "baja": "🔄 Hoy ha girado hacia abajo",
}


def formatear_cog(coin_id: str, c: Cog) -> str:
    """Respuesta de /cog."""

    def dos(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    texto = [
        f"🎯 <b>{_nombre(coin_id)}</b>: centro de gravedad <b>{dos(c.valor)}</b>",
        f"<i>Señal (el de ayer) {dos(c.señal)}</i>",
        "",
        LADOS_COG[c.lado],
    ]
    if c.giro:
        texto.append(GIROS_COG[c.giro])
    elif c.lado != "quieto":
        texto.append(f"Lleva {_veces(c.dias, 'día', 'días')} así")
    texto.append(
        f"<i>El de John Ehlers: dónde cae el peso de los últimos {PERIODO_COG} "
        "cierres, centrado en cero. Cruzar su señal es girar, casi sin retraso, pero "
        "también gira con cada tirón: mejor junto a una media. Sale de lo guardado y "
        "no es un consejo</i>"
    )
    return "\n".join(texto)


HACIA_TD = {"baja": "a la baja", "sube": "al alza"}
# Nueve cierres a la baja agotan a los que venden, y al revés.
NUEVE_TD_DICE = {
    "baja": "🎯 <b>Hoy ha completado el nueve a la baja</b>: el tramo de bajada puede "
    "estar agotándose (posible suelo)",
    "sube": "🎯 <b>Hoy ha completado el nueve al alza</b>: el tramo de subida puede "
    "estar agotándose (posible techo)",
}


def formatear_td(coin_id: str, t: Td, currency: str) -> str:
    """Respuesta de /td."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if t.lado is None:
        texto = [
            f"🔢 <b>{_nombre(coin_id)}</b>: sin cuenta TD",
            "",
            "➖ Hoy cierra igual que hace cuatro días, así que la cuenta vuelve a cero",
        ]
    else:
        hacia = HACIA_TD[t.lado]
        debajo = "por debajo" if t.lado == "baja" else "por encima"
        seguidos = _veces(t.dias, "cierre", "cierres")
        texto = [
            f"🔢 <b>{_nombre(coin_id)}</b>: cuenta TD <b>{t.cuenta} de {NUEVE_TD}</b> "
            f"{hacia}",
            "",
            f"Lleva {'' if t.entera else 'al menos '}{seguidos} seguidos {debajo} "
            "del de cuatro días antes",
        ]
        if t.cuenta == NUEVE_TD:
            texto.append(NUEVE_TD_DICE[t.lado])
        elif t.cuenta >= NUEVE_TD - 2:
            falta = _veces(NUEVE_TD - t.cuenta, "cierre", "cierres")
            texto.append(f"⏳ A {falta} del nueve")
        if t.dias > NUEVE_TD:
            texto.append("<i>Pasado el nueve, la cuenta vuelve a empezar</i>")
    if t.ultimo is not None:
        u = t.ultimo
        texto.append(
            f"Último nueve: {HACIA_TD[u.lado]} el {u.dia:%d/%m}, a {simbolo}"
            f"{_num(u.precio)}; desde entonces, "
            + f"{t.desde_ultimo:+.2f} %".replace(".", ",")
        )
    else:
        texto.append("En lo guardado no ha llegado a ningún nueve")
    texto.append(
        "<i>El TD Sequential de Tom DeMark, solo la primera parte: cuenta los cierres "
        "seguidos por debajo (o por encima) del de cuatro días antes. Al nueve, el "
        "tramo suele pararse un poco, no siempre darse la vuelta. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_SMI = {
    "alta": "🔥 <b>Sobrecompra</b>: cierra muy cerca de lo más alto de estos días",
    "baja": "🧊 <b>Sobreventa</b>: cierra muy cerca de lo más bajo de estos días",
    "media": "➡️ Ni arriba ni abajo del todo",
}
CRUCES_SMI = {
    "sube": "🔄 Hoy ha cruzado su señal hacia arriba",
    "baja": "🔄 Hoy ha cruzado su señal hacia abajo",
}


def formatear_smi(coin_id: str, s: Smi, currency: str) -> str:
    """Respuesta de /smi."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def n(x: float) -> str:
        return f"{x:+.1f}".replace(".", ",")

    flecha = "↗️" if s.valor > s.ayer else "↘️" if s.valor < s.ayer else "➡️"
    lado = "por encima" if s.valor > 0 else "por debajo"
    texto = [
        f"🎚️ <b>{_nombre(coin_id)}</b>: SMI <b>{n(s.valor)}</b> {flecha}",
        f"<i>Señal {n(s.señal)} · ayer {n(s.ayer)} (de -100 a +100)</i>",
        "",
        LECTURAS_SMI[s.zona],
        f"Entre {simbolo}{_num(s.suelo)} y {simbolo}{_num(s.techo)} en "
        f"{PERIODO_SMI} días, y cierra {lado} de la mitad",
    ]
    if s.cruce:
        texto.append(CRUCES_SMI[s.cruce])
    texto.append(
        "<i>El índice de momento estocástico de William Blau: como /estocastico, "
        "pero mide desde el centro del rango y no desde abajo, y lo suaviza dos "
        f"veces, así que tiene menos ruido. Por encima de +{SOBRECOMPRA_SMI} está "
        f"caro para estos días y por debajo de -{SOBRECOMPRA_SMI}, barato. Sale de "
        "lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


CRUCES_ALMA = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_alma(coin_id: str, a: Alma, currency: str) -> str:
    """Respuesta de /alma."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    texto = [
        f"🔔 <b>{_nombre(coin_id)}</b>: media de Arnaud Legoux de {PERIODO_ALMA} días "
        f"<b>{simbolo}{_num(a.valor)}</b>",
        f"<i>La simple de los mismos días, {simbolo}{_num(a.normal)}</i>",
        "",
        ("📈 Sube" if a.lado == "sube" else "📉 Baja")
        + f" y el precio va un {pct(a.separado)} de ella (de la simple, "
        f"{pct(a.separado_normal)})",
    ]
    if a.cruce:
        texto.append(CRUCES_ALMA[a.cruce])
    texto.append(
        "<i>Pesa cada día con una campana corrida hacia los últimos: casi no cuenta "
        "lo de hace una semana y lo de hoy no lo es todo, así que va suave y se queda "
        "poco atrás, día y medio frente a los cuatro de la simple. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


CRUCES_FRAMA = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_frama(coin_id: str, f: Frama, currency: str) -> str:
    """Respuesta de /frama."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    separado = f"{f.separado:+.2f} %".replace(".", ",")
    # Los cortes, a un tercio de cada punta: 1 es recto del todo y 2, de lado.
    if f.dimension < 1.3:
        forma = "📏 <b>Va casi en línea recta</b>: la media corre detrás del precio"
    elif f.dimension > 1.7:
        forma = "↔️ <b>Va de lado</b>: la media casi no se mueve"
    else:
        forma = "〰️ Ni recto ni de lado: la media va a medio gas"
    texto = [
        f"🌀 <b>{_nombre(coin_id)}</b>: media fractal de {PERIODO_FRAMA} días "
        f"<b>{simbolo}{_num(f.valor)}</b>",
        f"<i>Dimensión {f.dimension:.2f} (de 1, recto, a 2, de lado)</i>".replace(
            ".", ","
        ),
        "",
        forma,
        f"Del precio de hoy cuenta un {_decimal(f.peso * 100)} %",
        ("📈 Sube" if f.lado == "sube" else "📉 Baja")
        + f" y el precio va un {separado} de ella",
    ]
    if f.cruce:
        texto.append(CRUCES_FRAMA[f.cruce])
    texto.append(
        "<i>La FRAMA de John Ehlers: mide si los últimos días van en línea recta o "
        "llenan todo el hueco, y según eso corre o se para. Así no se queda atrás en "
        "las tendencias ni da tantas señales falsas cuando va de lado. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


ZONAS_PGO = {
    "arriba": "🚀 <b>Se ha escapado por arriba</b>: más lejos de su media de lo que "
    "explica el meneo de cada día",
    "abajo": "🪂 <b>Se ha escapado por abajo</b>: más lejos de su media de lo que "
    "explica el meneo de cada día",
    "dentro": "➡️ Dentro de lo normal para lo que se mueve",
}
CRUCES_PGO = {
    "sale_arriba": "🔔 Hoy ha pasado de +3: arranque hacia arriba",
    "sale_abajo": "🔔 Hoy ha pasado de -3: arranque hacia abajo",
    "cero": "🔄 Hoy ha pasado al otro lado de su media: si venía escapado, el "
    "tirón se ha acabado",
}


def formatear_pgo(coin_id: str, p: Pgo, currency: str) -> str:
    """Respuesta de /pgo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def n(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    lado = "por encima" if p.ahora >= p.media else "por debajo"
    texto = [
        f"🧭 <b>{_nombre(coin_id)}</b>: PGO <b>{n(p.valor)}</b>",
        f"<i>Ayer {n(p.ayer)}</i>",
        "",
        ZONAS_PGO[p.zona],
        f"Va {lado} de su media de {PERIODO_PGO} días ({simbolo}{_num(p.media)}), "
        f"y en un día normal se mueve {simbolo}{_num(p.atr)}",
    ]
    if p.cruce:
        texto.append(CRUCES_PGO[p.cruce])
    texto.append(
        "<i>El «Pretty Good Oscillator» de Mark Johnson: lo que se separa el precio "
        f"de su media, contado en días normales de movimiento (el ATR). Pasar de "
        f"+{_decimal(SALIDA_PGO)} o -{_decimal(SALIDA_PGO)} es arrancar; volver a "
        "cero, que se acabó. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


VOLUMEN_VWMA = {
    "subidas": "🟢 <b>El volumen va con las subidas</b>: se negocia más cuando está "
    "caro, así que la de volumen va por encima de la normal",
    "bajadas": "🔴 <b>El volumen va con las bajadas</b>: se negocia más cuando está "
    "barato, así que la de volumen va por debajo de la normal",
    "igual": "⚪ Las dos van juntas: el volumen no se inclina hacia ningún lado",
}
CRUCES_VWMA = {
    "sube": "🔀 Hoy el precio la ha pasado hacia arriba",
    "baja": "🔀 Hoy el precio ha caído por debajo",
}


def formatear_vwma(coin_id: str, v: Vwma, currency: str) -> str:
    """Respuesta de /vwma."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    texto = [
        f"📊 <b>{_nombre(coin_id)}</b>: media por volumen de {PERIODO_VWMA} días "
        f"<b>{simbolo}{_num(v.valor)}</b>",
        f"<i>La normal, {simbolo}{_num(v.normal)} ({pct(v.diferencia)})</i>",
        "",
        VOLUMEN_VWMA[v.volumen],
        f"El precio va un {pct(v.separado)} de ella",
    ]
    if v.cruce:
        texto.append(CRUCES_VWMA[v.cruce])
    texto.append(
        "<i>Cada día pesa lo que se negoció: los días de mucho volumen cuentan más. "
        "Una subida con la de volumen por encima de la normal viene con ganas; sin "
        "eso, puede ser de poca gente. El volumen es el de CoinGecko, que guardo al "
        "consultar los precios. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


ZONAS_IFT = {
    "alta": "🔥 <b>Arriba</b>: el RSI corto va claramente hacia arriba",
    "baja": "🧊 <b>Abajo</b>: el RSI corto va claramente hacia abajo",
    "media": "➡️ En medio: sin nada claro",
}
SEÑALES_IFT = {
    "compra": "🟢 Hoy ha salido de abajo: es la señal de compra de Ehlers",
    "venta": "🔴 Hoy ha caído de arriba: es la señal de venta de Ehlers",
}


def formatear_ift(coin_id: str, i: Ift) -> str:
    """Respuesta de /ift."""

    def n(x: float) -> str:
        return f"{x:+.2f}".replace(".", ",")

    corte = f"{CORTE_IFT:.1f}".replace(".", ",")
    flecha = "↗️" if i.valor > i.ayer else "↘️" if i.valor < i.ayer else "➡️"
    texto = [
        f"🎛️ <b>{_nombre(coin_id)}</b>: Fisher inversa del RSI <b>{n(i.valor)}</b> "
        f"{flecha}",
        f"<i>De -1 a +1 · ayer {n(i.ayer)} · RSI de {PERIODO_IFT} días {i.rsi:.0f}</i>",
        "",
        ZONAS_IFT[i.zona],
    ]
    if i.señal:
        texto.append(SEÑALES_IFT[i.señal])
    texto.append(
        f"<i>La de John Ehlers: coge el RSI de {PERIODO_IFT} días, lo suaviza y lo "
        "aprieta contra -1 y +1, así que pasa poco tiempo en medio y los giros se "
        f"ven claros. Volver por encima de -{corte} es comprar y caer por debajo de "
        f"+{corte}, vender. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_ravi(coin_id: str, r: Ravi, currency: str) -> str:
    """Respuesta de /ravi."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:.2f} %".replace(".", ",")

    if r.tendencia:
        hacia = "al alza" if r.lado == "sube" else "a la baja"
        lectura = f"📏 <b>Hay tendencia {hacia}</b>: las dos medias van separadas"
    else:
        lectura = "↔️ <b>Sin tendencia</b>: las dos medias van casi juntas"
    va = (
        "y se separan más que hace una semana: va a más"
        if r.va == "mas"
        else "y se juntan respecto a hace una semana: se apaga"
    )
    texto = [
        f"🛤️ <b>{_nombre(coin_id)}</b>: RAVI <b>{pct(r.valor)}</b>",
        f"<i>Hace una semana, {pct(r.hace_semana)} · tendencia desde el "
        f"{_decimal(TENDENCIA_RAVI)} %</i>",
        "",
        lectura,
        f"La de {CORTA_RAVI} días, {simbolo}{_num(r.corta)}; la de {LARGA_RAVI}, "
        f"{simbolo}{_num(r.larga)}, {va}",
        "<i>El índice de Tushar Chande: lo que se separa la media de una semana "
        "de la de dos meses. No dice si sube o baja, sino si hay tendencia de verdad. "
        "Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


CRUCES_DISPARIDAD = {
    "sube": "🔀 Hoy ha pasado por encima de su media",
    "baja": "🔀 Hoy ha caído por debajo de su media",
}


def formatear_disparidad(coin_id: str, d: Disparidad, currency: str) -> str:
    """Respuesta de /disparidad."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    mas = 100 - d.mas_lejos
    if d.zona == "arriba":
        lectura = (
            "🔥 <b>Estirado por arriba</b>: solo un "
            f"{_decimal(mas)} % de los días se ha ido más lejos"
        )
    elif d.zona == "abajo":
        lectura = (
            "🧊 <b>Estirado por abajo</b>: solo un "
            f"{_decimal(mas)} % de los días se ha ido más lejos"
        )
    elif d.dias < HISTORIA_DISPARIDAD:
        lectura = "➡️ Aún hay pocos días guardados para saber si es mucho"
    else:
        lectura = (
            f"➡️ Dentro de lo normal: un {_decimal(mas)} % de los días se ha ido "
            "más lejos"
        )
    texto = [
        f"📏 <b>{_nombre(coin_id)}</b>: disparidad <b>{pct(d.valor)}</b>",
        f"<i>Ayer {pct(d.ayer)} · media de {PERIODO_DISPARIDAD} días "
        f"{simbolo}{_num(d.media)}</i>",
        "",
        lectura,
        f"En {d.dias} días, lo más lejos: {pct(d.techo)} por arriba y "
        f"{pct(d.suelo)} por abajo",
    ]
    if d.cruce:
        texto.append(CRUCES_DISPARIDAD[d.cruce])
    texto.append(
        "<i>El índice de disparidad de Steve Nison: lo que se separa el precio de su "
        "media, en %. No hay una raya fija como en /sobres: cada cripto se estira a "
        "su manera, así que lo compara con lo lejos que se ha ido ella misma. Sale de "
        "lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_WAVETREND = {
    "alta": "🔥 <b>Muy arriba</b>: se ha separado mucho de su media por arriba",
    "baja": "🧊 <b>Muy abajo</b>: se ha separado mucho de su media por abajo",
    "media": "😐 <b>En medio</b>: no se ha ido lejos de su media",
}
CRUCES_WAVETREND = {
    "compra": "🟢 <b>Señal de compra</b>: hoy la rápida ha pasado por encima de la "
    "señal, y muy abajo",
    "venta": "🔴 <b>Señal de venta</b>: hoy la rápida ha caído por debajo de la "
    "señal, y muy arriba",
    "sube": "🔀 Hoy la rápida ha pasado por encima de la señal, pero cerca del cero: "
    "dice poco",
    "baja": "🔀 Hoy la rápida ha caído por debajo de la señal, pero cerca del cero: "
    "dice poco",
}


def formatear_wavetrend(coin_id: str, w: WaveTrend) -> str:
    """Respuesta de /wavetrend."""
    texto = [
        f"🌊 <b>{_nombre(coin_id)}</b>: WaveTrend <b>{round(w.valor)}</b> · señal "
        f"<b>{round(w.senal)}</b>",
        f"<i>Ayer {round(w.ayer)} y {round(w.ayer_senal)}</i>",
        "",
        LECTURAS_WAVETREND[w.zona],
    ]
    if w.aviso:
        texto.append(CRUCES_WAVETREND[w.aviso])
    elif w.cruce:
        texto.append(CRUCES_WAVETREND[w.cruce])
    texto.append(
        "<i>El oscilador de LazyBear: lo que se separa el precio típico del día de su "
        f"media, suavizado, con su media de 4 como señal. Más allá de "
        f"{SOBRECOMPRA_WAVETREND} o de {SOBREVENTA_WAVETREND} se ha ido lejos; el "
        f"cruce cuenta por encima de {SENAL_ARRIBA_WAVETREND} o por debajo de "
        f"{SENAL_ABAJO_WAVETREND}. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_qqe(coin_id: str, q: Qqe) -> str:
    """Respuesta de /qqe."""
    if q.giro:
        lectura = (
            "🟢 <b>Hoy se ha dado la vuelta al alza</b>: el RSI ha pasado por encima "
            "de la línea"
            if q.alza
            else "🔴 <b>Hoy se ha dado la vuelta a la baja</b>: el RSI ha caído por "
            "debajo de la línea"
        )
    else:
        cuanto = (
            "desde que hay datos"
            if q.dias == q.guardados
            else f"desde hace {q.dias} días"
        )
        lectura = (
            f"↗️ <b>Al alza</b> {cuanto}: el RSI va por encima de la línea"
            if q.alza
            else f"↘️ <b>A la baja</b> {cuanto}: el RSI va por debajo de la línea"
        )
    lados = {
        "arriba": "por encima de 50, del lado de las subidas",
        "abajo": "por debajo de 50, del lado de las bajadas",
        "medio": "justo en 50",
    }
    texto = [
        f"🎚️ <b>{_nombre(coin_id)}</b>: QQE <b>{_decimal(q.valor)}</b> · línea "
        f"<b>{_decimal(q.linea)}</b>",
        f"<i>Ayer {_decimal(q.ayer)} · RSI de 14 días sin suavizar {round(q.rsi)}</i>",
        "",
        lectura,
        f"El RSI suavizado va {lados[q.lado]}",
        "<i>El RSI de 14 días suavizado, con una línea que lo sigue de lejos y solo "
        "se da la vuelta cuando el RSI la cruza: así no gira con cada tirón. Sale de "
        "lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_DEMARKER = {
    "alta": "🔥 <b>Sobrecompra</b>: casi todo el empuje es de techos más altos",
    "baja": "🧊 <b>Sobreventa</b>: casi todo el empuje es de suelos más bajos",
    "media": "😐 <b>En medio</b>: los techos y los suelos se reparten el empuje",
}
SALIDAS_DEMARKER = {
    "de_baja": "↗️ Ayer estaba en sobreventa y hoy ya no: vuelve a hacer techos",
    "de_alta": "↘️ Ayer estaba en sobrecompra y hoy ya no: se le acaba el empuje",
}


def formatear_demarker(coin_id: str, d: DeMarker) -> str:
    """Respuesta de /demarker."""

    def dos(x: float) -> str:
        return f"{x:.2f}".replace(".", ",")

    texto = [
        f"🪜 <b>{_nombre(coin_id)}</b>: DeMarker <b>{dos(d.valor)}</b>",
        f"<i>Ayer {dos(d.ayer)}</i>",
        "",
        f"En {PERIODO_DEMARKER} días: {d.sube} con techo más alto que el de antes y "
        f"{d.baja} con suelo más bajo",
        "",
        LECTURAS_DEMARKER[d.zona],
    ]
    if d.sale:
        texto.append(SALIDAS_DEMARKER[d.sale])
    texto.append(
        f"<i>El de Tom DeMark: no mira los cierres, como el RSI, sino lo alto y lo "
        f"bajo de cada día. Por encima de {dos(SOBRECOMPRA_DEMARKER)} es sobrecompra "
        f"y por debajo de {dos(SOBREVENTA_DEMARKER)}, sobreventa. Sale de lo guardado "
        "y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_KDJ = {
    "alta": "🔥 <b>La J se ha pasado de 100</b>: se ha estirado por arriba",
    "baja": "🧊 <b>La J ha caído por debajo de 0</b>: se ha estirado por abajo",
    "media": "😐 <b>La J va entre 0 y 100</b>: nada estirado",
}


def formatear_kdj(coin_id: str, r: Kdj, currency: str) -> str:
    """Respuesta de /kdj."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"🧭 <b>{_nombre(coin_id)}</b>: K <b>{round(r.k)}</b> · D <b>{round(r.d)}</b>"
        f" · J <b>{round(r.j)}</b>",
        f"<i>Techo de {PERIODO_KDJ} días {simbolo}{_num(r.techo)} · suelo "
        f"{simbolo}{_num(r.suelo)} · ahora {simbolo}{_num(r.ahora)}</i>",
        "",
        LECTURAS_KDJ[r.zona],
    ]
    if r.cruce == "oro":
        texto.append(
            "🟢 <b>Cruce de oro</b>: hoy la K ha pasado por encima de la D, y muy abajo"
            if r.fuerte
            else "🔀 Hoy la K ha pasado por encima de la D, pero no abajo del todo"
        )
    elif r.cruce == "muerte":
        texto.append(
            "🔴 <b>Cruce de la muerte</b>: hoy la K ha caído por debajo de la D, y muy "
            "arriba"
            if r.fuerte
            else "🔀 Hoy la K ha caído por debajo de la D, pero no arriba del todo"
        )
    texto.append(
        "<i>El estocástico de 9 días suavizado dos veces (K y D) y la J, que es 3K - "
        "2D y por eso se adelanta. Cuenta más el cruce por debajo de 20 o por encima "
        "de 80. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_PFE = {
    "sube_recto": "📈 <b>Sube bastante recto</b>: casi sin vueltas",
    "baja_recto": "📉 <b>Baja bastante recto</b>: casi sin rebotes",
    "flojo": "〰️ <b>Con rumbo, pero a tirones</b>",
    "lioso": "🌀 <b>Sin rumbo</b>: da vueltas y no llega a ningún lado",
}


def formatear_pfe(coin_id: str, p: Pfe) -> str:
    """Respuesta de /pfe."""

    def pct(x: float) -> str:
        return f"{x:+.1f} %".replace(".", ",")

    hacia = {
        "mas": "cada vez más recto",
        "menos": "cada vez menos recto",
        "igual": "igual que ayer",
    }[p.rumbo]
    texto = [
        f"📐 <b>{_nombre(coin_id)}</b>: PFE <b>{round(p.valor)}</b>",
        f"<i>Ayer {round(p.ayer)} · sin suavizar {round(p.sin_suavizar)}</i>",
        "",
        LECTURAS_PFE[p.lectura],
        f"En {PERIODO_PFE} días se ha movido un {pct(p.cambio)}, {hacia}",
        "<i>La eficiencia fractal polarizada de Hannula: la recta de hace "
        f"{PERIODO_PFE} días a hoy contra el camino que ha hecho, con el signo de "
        f"hacia dónde. Más allá de {RECTO_PFE} va recto; cerca de cero, sin rumbo. "
        "No dice si seguirá, solo cómo va. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_PVO = {
    "crece": "📢 <b>El volumen crece</b>: se negocia más que de costumbre",
    "se_apaga": "🔇 <b>El volumen se apaga</b>: se negocia menos que de costumbre",
    "igual": "😐 <b>El volumen va como siempre</b>",
}


def formatear_pvo(coin_id: str, p: Pvo) -> str:
    """Respuesta de /pvo."""

    def pct(x: float) -> str:
        return f"{x:+.1f} %".replace(".", ",")

    texto = [
        f"🔊 <b>{_nombre(coin_id)}</b>: PVO <b>{pct(p.valor)}</b> · señal "
        f"<b>{pct(p.senal)}</b>",
        f"<i>Ayer {pct(p.ayer)}</i>",
        "",
        LECTURAS_PVO[p.volumen],
    ]
    sube = p.cambio > 0
    # Menos de un 1 % en dos semanas es no moverse: el volumen no acompaña a nada.
    if abs(p.cambio) < 1 and p.volumen != "igual":
        junto = "con el precio casi quieto"
    elif p.volumen == "crece":
        junto = "con gente detrás de la subida" if sube else "y hay prisa por vender"
    elif p.volumen == "se_apaga":
        junto = (
            "la subida va perdiendo gente" if sube else "la bajada va perdiendo fuerza"
        )
    else:
        junto = "sin que el volumen diga mucho"
    texto.append(f"En {DIAS_PRECIO_PVO} días el precio va {pct(p.cambio)}: {junto}")
    if p.cruce == "sube":
        texto.append("🔀 Hoy ha pasado por encima de su señal: el volumen despierta")
    elif p.cruce == "baja":
        texto.append("🔀 Hoy ha caído por debajo de su señal: el volumen se enfría")
    texto.append(
        "<i>El MACD del volumen: lo que va la media de 12 días de lo negociado por "
        "encima de la de 26, en %. No dice hacia dónde irá el precio, sino cuánta "
        "gente lo mueve. El volumen es el de CoinGecko. Sale de lo guardado y no es "
        "un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_RMI = {
    "alta": "🔥 <b>Sobrecompra</b>: casi todos los días sube respecto a hace "
    f"{MOMENTO_RMI}",
    "baja": "🧊 <b>Sobreventa</b>: casi todos los días baja respecto a hace "
    f"{MOMENTO_RMI}",
    "media": "😐 <b>En medio</b>: ni una cosa ni otra",
}
SALIDAS_RMI = {
    "de_baja": "↗️ Ayer estaba en sobreventa y hoy ya no",
    "de_alta": "↘️ Ayer estaba en sobrecompra y hoy ya no",
}


def formatear_rmi(coin_id: str, r: Rmi) -> str:
    """Respuesta de /rmi."""
    texto = [
        f"🏃 <b>{_nombre(coin_id)}</b>: RMI <b>{round(r.valor)}</b>",
        f"<i>Ayer {round(r.ayer)} · el RSI de siempre, {round(r.rsi)}</i>",
        "",
        LECTURAS_RMI[r.zona],
    ]
    if r.sale:
        texto.append(SALIDAS_RMI[r.sale])
    cambio = f"{r.cambio:+.1f} %".replace(".", ",")
    texto.append(f"En {MOMENTO_RMI} días el precio va {cambio}")
    texto.append(
        f"<i>El de Roger Altman: el RSI de 14 días comparando con hace {MOMENTO_RMI} "
        "días en vez de con ayer, así que un tropiezo suelto no le pesa y en "
        f"tendencia se separa más de 50. Por encima de {SOBRECOMPRA_RMI}, "
        f"sobrecompra, y por debajo de {SOBREVENTA_RMI}, sobreventa. Sale de lo "
        "guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_ULTIMATE = {
    "alta": "🔥 <b>Sobrecompra</b>: lleva días cerrando cerca de lo más alto",
    "baja": "🧊 <b>Sobreventa</b>: lleva días cerrando cerca de lo más bajo",
    "media": "😐 <b>En la zona normal</b>: ni muy arriba ni muy abajo",
}


def formatear_ultimate(coin_id: str, u: Ultimate) -> str:
    """Respuesta de /ultimate."""

    def pct(x: float) -> str:
        return f"{x * 100:.0f}"

    flecha = "↗️" if u.valor > u.ayer else "↘️" if u.valor < u.ayer else "➡️"
    siete, catorce, mes = u.medias
    texto = [
        f"🎚️ <b>{_nombre(coin_id)}</b>: Ultimate <b>{u.valor:.0f}</b> {flecha}  "
        f"<i>(ayer {u.ayer:.0f})</i>",
        "",
        f"7 días <b>{pct(siete)}</b> · 14 días <b>{pct(catorce)}</b> · "
        f"28 días <b>{pct(mes)}</b>",
        "",
        LECTURAS_ULTIMATE[u.zona],
        f"<i>Mira dónde cierra cada día dentro de lo que se mueve, en tres tramos a "
        f"la vez; la semana pesa cuatro veces y el mes, una. Por encima de "
        f"{SOBRECOMPRA_UO} está en sobrecompra y por debajo de {SOBREVENTA_UO}, en "
        "sobreventa. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_FUERZA = {
    "sube": "💪 <b>Empujan los que compran</b>, de fondo y estos días",
    "baja": "🪫 <b>Empujan los que venden</b>, de fondo y estos días",
    "respiro": "⏸️ <b>Un respiro en la subida</b>: de fondo compran, pero estos "
    "días venden. Es lo que Elder esperaba para comprar",
    "rebote": "⏸️ <b>Un rebote en la bajada</b>: de fondo venden, pero estos días "
    "compran. Es lo que Elder esperaba para vender",
}


def formatear_fuerza(coin_id: str, f: Fuerza) -> str:
    """Respuesta de /fuerza."""

    def pct(x: float) -> str:
        return f"{x:+.2f} %".replace(".", ",")

    texto = [
        f"🏋️ <b>{_nombre(coin_id)}</b>: índice de fuerza",
        "",
        f"De fondo ({LARGA_FUERZA} días) <b>{pct(f.larga)}</b> al día",
        f"Lo último ({CORTA_FUERZA} días) <b>{pct(f.corta)}</b> al día",
        "",
        LECTURAS_FUERZA[f.lectura],
        "<i>Es lo que cambia el precio cada día, pesando más los días en que se "
        "negocia más: un 1 % con mucho volumen empuja más que un 1 % en un día "
        "flojo. Sale de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


def formatear_masa(coin_id: str, m: Masa) -> str:
    """Respuesta de /masa."""

    def uno(x: float) -> str:
        return f"{x:.1f}".replace(".", ",")

    iba = "subida" if m.cambio >= 0 else "bajada"
    cambio = uno(abs(m.cambio))
    texto = [
        f"🎈 <b>{_nombre(coin_id)}</b>: índice de masa <b>{uno(m.valor)}</b>",
        f"<i>Lo más alto en 10 días: {uno(m.maximo)}</i>",
        "",
    ]
    if m.estado == "giro":
        cuando = (
            "hoy" if m.giro_hace == 0 else f"hace {_veces(m.giro_hace, 'día', 'días')}"
        )
        texto.append(
            f"🔄 <b>Ojo, puede girar</b>: {cuando} completó el bulto (pasó de "
            f"{ALTO_MASA} y volvió por debajo de {uno(VUELTA_MASA)}). Venía de una "
            f"{iba} del {cambio} %, y es eso lo que se daría la vuelta"
        )
    elif m.estado == "alerta":
        texto.append(
            f"⚠️ <b>El rango se ensancha</b>: ha pasado de {ALTO_MASA}. Si vuelve por "
            f"debajo de {uno(VUELTA_MASA)}, la {iba} del {cambio} % podría darse "
            "la vuelta"
        )
    else:
        texto.append("😌 <b>Nada raro</b>: se mueve cada día lo de siempre")
    texto.append(
        "<i>Compara lo que se mueve cada día con lo que se movía antes, sumando 25 "
        "días: si se ensancha mucho y luego se calma, suele cambiar la tendencia. "
        "No dice hacia dónde, solo que puede girar. Sale de lo guardado y no es un "
        "consejo</i>"
    )
    return "\n".join(texto)


def formatear_hull(coin_id: str, h: Hull, currency: str) -> str:
    """Respuesta de /hull."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"🪝 <b>{_nombre(coin_id)}</b>: media de Hull de {PERIODO_HULL} días",
        "",
        f"Hull <b>{simbolo}{_num(h.media)}</b>",
        f"La normal de {PERIODO_HULL} días, {simbolo}{_num(h.normal)}",
        f"Ahora {simbolo}{_num(h.precio)}",
        "",
    ]
    if h.giro:
        texto.append(
            "🔄 <b>Hoy ha girado</b>: "
            + ("ha empezado a subir" if h.lado == "sube" else "ha empezado a bajar")
        )
    elif h.lado == "sube":
        texto.append("📈 <b>Sigue subiendo</b>, como ayer")
    else:
        texto.append("📉 <b>Sigue bajando</b>, como ayer")
    texto.append(
        "<i>Pesa más los últimos días y corrige lo que se retrasa, así que va casi "
        "pegada al precio y gira días antes que la normal. A cambio, se deja "
        "engañar más por un tirón. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_KST = {
    "sube": "📈 <b>Por encima de cero</b>: de fondo, el precio va hacia arriba",
    "baja": "📉 <b>Por debajo de cero</b>: de fondo, el precio va hacia abajo",
}
CRUCES_KST = {
    "sube": "🔀 Hoy ha cruzado su señal hacia arriba: coge fuerza",
    "baja": "🔀 Hoy ha cruzado su señal hacia abajo: pierde fuerza",
}


def formatear_kst(coin_id: str, k: Kst) -> str:
    """Respuesta de /kst."""

    def uno(x: float) -> str:
        return f"{x:+.1f}".replace(".", ",")

    texto = [
        f"🎛️ <b>{_nombre(coin_id)}</b>: KST <b>{uno(k.valor)}</b>",
        f"<i>Señal {uno(k.señal)} · ayer {uno(k.ayer)}</i>",
        "",
        LECTURAS_KST[k.lado],
    ]
    if k.cruce:
        texto.append(CRUCES_KST[k.cruce])
    texto.append(
        "<i>Junta lo que ha subido o bajado en 10, 15, 20 y 30 días, suavizado y "
        "pesando más lo largo: así ve el giro de fondo sin hacer caso de cada "
        "tirón. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


LECTURAS_CHANDE = {
    "alta": "🔥 <b>Sobrecompra</b>: lo que sube pesa mucho más que lo que baja",
    "baja": "🧊 <b>Sobreventa</b>: lo que baja pesa mucho más que lo que sube",
    "media": "😐 <b>En la zona normal</b>: ni un lado ni el otro se lo lleva todo",
}


def formatear_chande(coin_id: str, c: Chande) -> str:
    """Respuesta de /chande."""
    flecha = "↗️" if c.valor > c.ayer else "↘️" if c.valor < c.ayer else "➡️"
    texto = [
        f"🧮 <b>{_nombre(coin_id)}</b>: Chande <b>{c.valor:+.0f}</b> {flecha}  "
        f"<i>(de -100 a +100; ayer {c.ayer:+.0f})</i>",
        "",
        f"En {PERIODO_CHANDE} días subió {_veces(c.suben, 'día', 'días')} y bajó "
        f"{c.bajan}",
        "",
        LECTURAS_CHANDE[c.zona],
        "<i>Suma lo que sube en los días de subida y lo que baja en los de bajada, y "
        "los compara. Como el RSI, pero sin suavizar, así que reacciona antes. Por "
        f"encima de +{SOBRECOMPRA_CHANDE} está en sobrecompra y por debajo de "
        f"-{SOBRECOMPRA_CHANDE}, en sobreventa. Sale de lo guardado y no es un "
        "consejo</i>",
    ]
    return "\n".join(texto)


LECTURAS_CCI = {
    "extremo_alto": "🚀 <b>Muy por encima de lo normal</b>: de las subidas que se "
    "ven pocas veces",
    "alto": "📈 <b>Por encima de lo normal</b>: empuja hacia arriba",
    "medio": "😐 <b>En lo normal</b>: cerca de su media",
    "bajo": "📉 <b>Por debajo de lo normal</b>: empuja hacia abajo",
    "extremo_bajo": "🧨 <b>Muy por debajo de lo normal</b>: de las caídas que se "
    "ven pocas veces",
}
CRUCES_CCI = {
    "entra_alto": "Hoy ha pasado de +100: para unos es el principio de una subida, "
    "para otros que se está calentando",
    "entra_bajo": "Hoy ha bajado de -100: para unos es el principio de una bajada, "
    "para otros que se está enfriando de más",
    "sale_alto": "Hoy ha vuelto por debajo de +100: la subida pierde fuerza",
    "sale_bajo": "Hoy ha vuelto por encima de -100: la bajada pierde fuerza",
}


def formatear_cci(coin_id: str, c: Cci, currency: str) -> str:
    """Respuesta de /cci."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    valor = round(c.valor)
    texto = [
        f"📐 <b>{_nombre(coin_id)}</b>: CCI de {PERIODO_CCI} días "
        f"<b>{f'{valor:+d}' if valor else '0'}</b>",
        "",
        f"Ahora {simbolo}{_num(c.ahora)} · su media de {PERIODO_CCI} días, "
        f"{simbolo}{_num(c.media)}",
        "",
        LECTURAS_CCI[c.zona],
    ]
    if c.cruza:
        texto.append(CRUCES_CCI[c.cruza])
    texto.append(
        f"<i>Cuánto se aparta el precio de su media de {PERIODO_CCI} días, contado "
        f"en lo que se suele apartar. Casi tres de cada cuatro días está entre "
        f"-{FUERTE_CCI} y +{FUERTE_CCI}; de ±{EXTREMO_CCI} para fuera es raro. Sale de "
        "lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_ichimoku(coin_id: str, i: Ichimoku, currency: str) -> str:
    """Respuesta de /ichimoku."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    s = i.señales
    abajo, arriba = sorted((i.nube_a, i.nube_b))
    rapida = "encima" if i.tenkan >= i.kijun else "debajo"
    chikou = "más alto" if i.ahora >= i.hace else "más bajo"
    futura = "verde" if i.futura_a >= i.futura_b else "roja"
    texto = [
        f"☁️ <b>{_nombre(coin_id)}</b>: Ichimoku",
        "",
        LADOS_ICHIMOKU[i.lado],
        f"A {simbolo}{_num(i.ahora)}; la nube de hoy va de {simbolo}{_num(abajo)} "
        f"a {simbolo}{_num(arriba)}",
        "",
        f"{_voto(s['nube'])} El precio contra la nube",
        f"{_voto(s['lineas'])} La línea rápida, {simbolo}{_num(i.tenkan)}, por "
        f"{rapida} de la lenta, {simbolo}{_num(i.kijun)}",
        f"{_voto(s['chikou'])} El precio, {chikou} que hace {MEDIA_ICHIMOKU} días "
        f"({simbolo}{_num(i.hace)})",
        f"{_voto(s['futura'])} La nube que viene es {futura}",
        "",
        f"<b>{i.a_favor} de 4</b> a favor de subir, {i.en_contra} en contra",
        "<i>La nube marca dónde suele frenar el precio: por encima, manda la "
        "subida; por debajo, la bajada. Son los 9, 26 y 52 días de siempre. Sale "
        "de lo guardado y no es un consejo</i>",
    ]
    return "\n".join(texto)


def formatear_adx(coin_id: str, a: Adx) -> str:
    """Respuesta de /adx."""
    valor = f"{a.adx:.0f}"
    lado = "al alza" if a.sube else "a la baja"
    titulo = {
        "lado": "😴 <b>Va de lado</b>: no hay tendencia",
        "debil": f"🌱 <b>Asoma una tendencia {lado}</b>, todavía floja",
        "tendencia": f"{'📈' if a.sube else '📉'} <b>Tendencia {lado}</b>",
        "fuerte": f"{'🚀' if a.sube else '🧨'} <b>Tendencia {lado} muy fuerte</b>",
    }[a.fuerza]
    texto = [
        f"🧭 <b>{_nombre(coin_id)}</b>: ADX de {PERIODO_ADX} días, <b>{valor}</b>",
        "",
        titulo,
    ]
    mas, menos = f"{a.mas:.0f}", f"{a.menos:.0f}"
    texto.append(f"Fuerza de las subidas {mas} · de las bajadas {menos}")
    if a.cambio is not None and abs(a.cambio) >= 2:
        verbo = "ganando" if a.cambio > 0 else "perdiendo"
        texto.append(
            f"Va {verbo} fuerza: hace {ATRAS_ADX} días estaba en {a.antes:.0f}"
        )
    if a.fuerza == "lado":
        texto.append(
            "Con el precio así, los cruces de medias y las rupturas suelen fallar"
        )
    texto.append(
        "<i>De 0 a 100, cuánta fuerza tiene el movimiento, sin decir hacia dónde: "
        "eso lo dicen las subidas contra las bajadas. Por debajo de 20 no hay "
        "tendencia y de 40 para arriba es de las fuertes. Sale de lo guardado y no "
        "es un consejo</i>"
    )
    return "\n".join(texto)


def formatear_pivotes(coin_id: str, v: Pivotes, currency: str) -> str:
    """Respuesta de /pivotes: los niveles de arriba abajo, con el precio en su sitio."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"📐 <b>{_nombre(coin_id)}</b>: puntos pivote de hoy",
        f"<i>Con el máximo, el mínimo y el cierre de ayer, {v.ayer:%d/%m}</i>",
        "",
    ]
    puesto = False
    for nombre, valor in v.niveles:
        if not puesto and v.ahora >= valor:
            texto.append(f"▶️ <b>Ahora {simbolo}{_num(v.ahora)}</b>")
            puesto = True
        lejos = _signo((valor / v.ahora - 1) * 100)
        negrita = ("<b>", "</b>") if nombre == "P" else ("", "")
        texto.append(
            f"{negrita[0]}{nombre}{negrita[1]}  {simbolo}{_num(valor)}  <i>{lejos}</i>"
        )
    if not puesto:
        texto.append(f"▶️ <b>Ahora {simbolo}{_num(v.ahora)}</b>")

    arriba, abajo = v.entre
    texto.append("")
    if arriba is None:
        texto.append("🚀 Por encima de todos: hoy está rompiendo por arriba")
    elif abajo is None:
        texto.append("🧨 Por debajo de todos: hoy está rompiendo por abajo")
    else:
        if v.ahora >= v.p:
            sesgo = "alcista, que por encima del pivote suelen mandar los que compran"
        else:
            sesgo = "bajista, que por debajo del pivote suelen mandar los que venden"
        texto.append(f"Entre {abajo} y {arriba}: va con sesgo {sesgo}")
    texto.append(
        "<i>P es el precio medio de ayer. Las R son resistencias y las S soportes: "
        "donde muchos ponen sus órdenes, y por eso el precio a veces frena ahí. "
        "Se recalculan "
        "cada día. Sale de lo guardado y no es un consejo</i>"
    )
    return "\n".join(texto)


ZONAS_CAMARILLA = {
    "rango": "↔️ Entre S3 y R3: en un día de lado, de aquí suele volver al centro",
    "borde": "⚠️ Entre la 3 y la 4: es donde suele darse la vuelta, o coger carrerilla",
    "fuera-arriba": "🚀 Por encima de R4: hoy está rompiendo por arriba",
    "fuera-abajo": "🧨 Por debajo de S4: hoy está rompiendo por abajo",
}


def formatear_camarilla(coin_id: str, c: Camarilla, currency: str) -> str:
    """Respuesta de /pivotes camarilla, como la normal pero con sus ocho niveles."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"📐 <b>{_nombre(coin_id)}</b>: pivotes Camarilla de hoy",
        f"<i>Con el rango y el cierre de ayer, {c.ayer:%d/%m}: "
        f"{simbolo}{_num(c.cierre)}</i>",
        "",
    ]
    puesto = False
    for nombre, valor in c.niveles:
        if not puesto and c.ahora >= valor:
            texto.append(f"▶️ <b>Ahora {simbolo}{_num(c.ahora)}</b>")
            puesto = True
        lejos = _signo((valor / c.ahora - 1) * 100)
        negrita = ("<b>", "</b>") if nombre[1] in "34" else ("", "")
        texto.append(
            f"{negrita[0]}{nombre}{negrita[1]}  {simbolo}{_num(valor)}  <i>{lejos}</i>"
        )
    if not puesto:
        texto.append(f"▶️ <b>Ahora {simbolo}{_num(c.ahora)}</b>")
    texto += [
        "",
        ZONAS_CAMARILLA[c.zona],
        "<i>Los de Nick Scott: salen del cierre de ayer y van mucho más juntos que "
        "los clásicos, para el día. Los que cuentan son el 3, donde se suele dar "
        "la vuelta, y el 4, que si se pasa es que va en serio. Sale de lo guardado "
        "y no es un consejo</i>",
    ]
    return "\n".join(texto)


def formatear_estocastico(coin_id: str, e: Estocastico, currency: str) -> str:
    """Respuesta de /estocastico."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    dias = PERIODO_ESTOCASTICO
    texto = [f"🎚️ <b>{_nombre(coin_id)}</b>: estocástico de {dias} días", ""]
    k = f"{e.k:.0f}"
    if e.zona == "alto":
        texto.append(
            f"🔥 <b>Sobrecompra</b> ({k}): está cerca de lo más alto de las dos "
            "últimas semanas"
        )
    elif e.zona == "bajo":
        texto.append(
            f"🧊 <b>Sobreventa</b> ({k}): está cerca de lo más bajo de las dos "
            "últimas semanas"
        )
    else:
        texto.append(f"⚖️ <b>En medio</b> ({k}): ni cerca del techo ni del suelo")

    hacia = "arriba" if e.cruce_arriba else "abajo"
    if e.cruce_hace == 0:
        texto.append(f"✂️ Hoy ha cruzado su media hacia {hacia}")
    elif e.cruce_hace == 1:
        texto.append(f"✂️ Ayer cruzó su media hacia {hacia}")
    elif e.cruce_hace is not None:
        lado = "encima" if e.cruce_arriba else "debajo"
        texto.append(f"Va por {lado} de su media desde hace {e.cruce_hace} días")

    texto += [
        "",
        f"En {dias} días, entre {simbolo}{_num(e.suelo)} y {simbolo}{_num(e.techo)}"
        f" · ahora {simbolo}{_num(e.ahora)}",
        f"%K {e.k:.0f} · %D {e.d:.0f}",
        f"<i>Dónde está el precio dentro de lo que se ha movido en {dias} días: 100 "
        f"es lo más alto y 0 lo más bajo. Por encima de {ALTO_ESTOCASTICO} suele "
        f"leerse como sobrecompra y por debajo de {BAJO_ESTOCASTICO} como "
        "sobreventa. Se parece al /rsi, pero mira el rango y no la fuerza de las "
        "subidas. Sale de lo guardado</i>",
    ]
    return "\n".join(texto)


def formatear_bollinger(coin_id: str, b: Bandas, currency: str) -> str:
    """Respuesta de /bollinger."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    ancho = f"{b.ancho:.1f}".replace(".", ",")
    texto = [
        f"📏 <b>{nombre}</b>: bandas de Bollinger de {PERIODO_BOLLINGER} días",
        "",
        f"Banda alta: {simbolo}{_num(b.alta)}",
        f"Media: {simbolo}{_num(b.media)}",
        f"Banda baja: {simbolo}{_num(b.baja)}",
        "",
    ]
    ahora = f"Está a <b>{simbolo}{_num(b.ahora)}</b>"
    if b.zona == "encima":
        texto.append(
            f"🔥 {ahora}, por encima de la banda alta: muy estirada. Suele "
            "volver hacia la media, aunque en una subida fuerte puede seguir ahí"
        )
    elif b.zona == "debajo":
        texto.append(
            f"🧊 {ahora}, por debajo de la banda baja: muy aplastada. Suele "
            "rebotar hacia la media, aunque en una caída fuerte puede seguir ahí"
        )
    else:
        punto = min(max(b.posicion, 0), 100)
        texto.append(f"{ahora}, dentro de la banda")
        texto.append(f"baja {barra(punto)} alta")

    texto.append(f"\nDe una banda a otra hay un {ancho}%")
    if b.estrecha:
        texto.append(
            "🤏 La banda está de las más estrechas de lo que tengo guardado: "
            "cuando se aprieta así, suele venir un movimiento fuerte, sin saber "
            "hacia dónde"
        )
    texto.append(
        f"<i>La media de {PERIODO_BOLLINGER} días y dos veces lo que se suele "
        "separar de ella, por arriba y por abajo. Sale de lo guardado</i>"
    )
    return "\n".join(texto)


# Con subidas y bajadas parecidas, el Sortino sale como 1,4 veces el Sharpe: solo
# si se aleja bastante de eso dice algo de cómo se mueve.
PESAN_SUBIDAS, PESAN_CAIDAS = 1.8, 1.1


def formatear_omega(o: Omega, btc: Omega | None, currency: str) -> str:
    """Respuesta de /omega. btc a None si no hay con qué comparar."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"⚖️ <b>Tu Omega de {o.contados} días: {_num(o.ratio)}</b>",
        f"Nota: {o.nota}",
        "",
        f"Por cada {simbolo}1 que pierdes en los días malos, ganas "
        f"<b>{simbolo}{_num(o.ratio)}</b> en los buenos",
        "",
        f"🟢 {_veces(o.buenos, 'día bueno', 'días buenos')}: +{simbolo}{_num(o.gana)}",
        f"🔴 {_veces(o.malos, 'día malo', 'días malos')}: -{simbolo}{_num(o.pierde)}",
    ]
    if btc:
        if abs(o.ratio - btc.ratio) < 0.05:
            que = "casi igual que tú"
        else:
            que = "mejor tú" if o.ratio > btc.ratio else "mejor él"
        texto += ["", f"₿ Bitcoin: {_num(btc.ratio)}, {que}"]
    texto += [
        "",
        "<i>Con lo que tienes hoy y el valor al final de cada día. Por encima de 1 has "
        "ganado; cuanto más alto, menos te cuesta aguantar los malos</i>",
    ]
    return "\n".join(texto)


def formatear_alfa(a: Alfa) -> str:
    """Respuesta de /alfa."""
    puntos = f"{abs(a.alfa):.1f}".replace(".", ",")
    beta = f"{a.beta:.2f}".replace(".", ",")
    lectura = {
        "mejor": f"🌟 <b>{puntos} puntos de más</b>: lo que has elegido ha sumado, "
        "no es solo que bitcoin se moviera",
        "peor": f"🪨 <b>{puntos} puntos de menos</b>: para lo que se mueve, lo que "
        "has elegido ha restado",
        "igual": "⚖️ <b>Lo que tocaba</b>: tu cartera ha hecho lo mismo que seguir a "
        "bitcoin",
    }[a.lado]
    texto = [
        f"🧭 <b>Tu alfa de {a.dias} días: {_signo(a.alfa)}</b>",
        "",
        f"{_flecha(a.gana)} Tu cartera: {_signo(a.gana)}",
        f"₿ Bitcoin: {_signo(a.bitcoin)}",
        f"🎯 Lo que te tocaba: {_signo(a.tocaba)}, que cuando bitcoin se mueve un 1% "
        f"lo tuyo se mueve un {beta}%",
        "",
        lectura,
    ]
    if a.correlacion < POCO_JUNTAS:
        texto.append("Ojo: se mueven poco juntos, así que esto dice poco")
    texto += [
        "",
        "<i>Con lo que tienes hoy. Es lo que has ganado menos tu beta por lo de "
        "bitcoin; con subidas o bajadas muy grandes es aproximado. Que haya salido "
        "bien no dice que vaya a repetirse</i>",
    ]
    return "\n".join(texto)


def formatear_calmar(c: Calmar, btc: Calmar | None) -> str:
    """Respuesta de /calmar. btc a None si no hay con qué comparar."""
    ratio = f"{c.ratio:.2f}".replace(".", ",")
    texto = [
        f"🪂 <b>Tu Calmar de {c.dias} días: {ratio}</b>",
        f"Nota: {c.nota}",
        "",
        f"{_flecha(c.gana)} En estos días: {_signo(c.gana)}",
        f"🕳️ Tu peor caída: {_signo(c.peor)}, del {c.pico:%d/%m} al {c.valle:%d/%m}",
    ]
    if btc:
        suyo = f"{btc.ratio:.2f}".replace(".", ",")
        # Perdiendo, caer más acerca el ratio a cero y parecería mejor.
        if c.gana <= 0 and btc.gana <= 0:
            que = "Perdéis los dos: así el número no dice quién va mejor"
        elif abs(c.ratio - btc.ratio) < 0.1:
            que = "Casi igual que bitcoin"
        elif c.ratio > btc.ratio:
            que = "Mejor que bitcoin: ganas más por cada punto que caes"
        else:
            que = "Peor que bitcoin: te hace pasar más miedo para lo que ganas"
        texto += [
            "",
            f"₿ Bitcoin: {suyo} ({_signo(btc.gana)}, y su peor caída, "
            f"{_signo(btc.peor)})",
            que,
        ]
    texto += [
        "",
        "<i>Lo que has ganado entre lo que has llegado a caer, con lo que tienes hoy y "
        "el valor al final de cada día. El de los libros pasa antes la ganancia a un "
        "año; aquí va tal cual, que con pocos meses sale disparada</i>",
    ]
    return "\n".join(texto)


def formatear_sharpe(s: Sharpe, btc: Sharpe | None, dias: int) -> str:
    """Respuesta de /sharpe. btc a None si no hay con qué comparar."""
    ratio = f"{s.ratio:.2f}".replace(".", ",")
    texto = [
        f"📐 <b>Tu Sharpe de los últimos {dias} días: {ratio}</b>",
        f"Nota: {s.nota}",
        "",
        # Lo de verdad y no al año: un mes malo pasado a un año daba -300%.
        f"{_flecha(s.gana)} En estos días: {_decimal(s.gana)}%",
        f"🎢 Se mueve al año: {_decimal(s.se_mueve)}%",
    ]
    if s.sortino is not None:
        sortino = f"{s.sortino:.2f}".replace(".", ",")
        linea = f"🛡 Sortino, contando solo las caídas: {sortino}"
        # Con pérdidas los dos salen negativos y compararlos no dice nada.
        if s.ratio > 0 and s.sortino >= s.ratio * PESAN_SUBIDAS:
            linea += " · buena parte de lo que se mueve es para arriba"
        elif s.ratio > 0 and s.sortino <= s.ratio * PESAN_CAIDAS:
            linea += " · las caídas pesan más que las subidas"
        texto.append(linea)
    if btc:
        suyo = f"{btc.ratio:.2f}".replace(".", ",")
        # Por debajo de 0,1 de diferencia es ruido de unos pocos días.
        if abs(s.ratio - btc.ratio) < 0.1:
            que = "Casi igual que bitcoin"
        elif s.ratio > btc.ratio:
            que = "Mejor que bitcoin"
        else:
            que = "Peor que bitcoin: te saldría más a cuenta tener solo bitcoin"
        texto += ["", f"₿ Bitcoin: {suyo} ({btc.nota})", f"{que}"]

    texto += [
        "",
        f"<i>Lo que gana por cada punto que se mueve, en {s.contados} días con lo "
        "que tienes hoy. De 1 para arriba está bien; no resta lo que daría un "
        "depósito</i>",
    ]
    return "\n".join(texto)


_LUCES = {
    VERDE: ("🟢", "luz verde", "Más señales a favor de comprar que en contra"),
    AMBAR: ("🟡", "luz ámbar", "Señales mezcladas, nada claro"),
}
_ROJA = ("🔴", "luz roja", "Más señales en contra de comprar que a favor")


def formatear_ciclo(votos: list[Voto], veredicto: str, faltan: list[str]) -> str:
    """Respuesta de /ciclo. faltan son los que no se pudieron mirar."""
    fondo = sum(v.valor > 0 for v in votos)
    techo = sum(v.valor < 0 for v in votos)
    if veredicto == FONDO:
        cabecera = "🟢 <b>Bitcoin, cerca de un fondo de ciclo</b>"
        resumen = "La mayoría de los de largo plazo dicen que está barato."
    elif veredicto == TECHO:
        cabecera = "🔴 <b>Bitcoin, cerca de un techo de ciclo</b>"
        resumen = "La mayoría de los de largo plazo dicen que está caro."
    else:
        cabecera = "🟡 <b>Bitcoin, a mitad de ciclo</b>"
        resumen = "Ni unos ni otros dicen claramente que esté barato o caro."
    texto = [
        cabecera,
        resumen,
        f"<i>{fondo} dicen barato · {techo} dicen caro · "
        f"{len(votos) - fondo - techo} en medio</i>",
        "",
    ]
    for v in votos:
        marca = "🟢" if v.valor > 0 else "🔴" if v.valor < 0 else "⚪"
        texto.append(f"{marca} <b>{escape(v.nombre)}</b>: {escape(v.motivo)}")
    texto.append("")
    if faltan:
        texto.append(f"<i>Sin datos de {escape(', '.join(faltan))}</i>")
    texto.append(
        "<i>Junta lo que dicen, no es un consejo: ninguno acierta solo. El detalle "
        "de cada uno: /mayer, /arcoiris, /suelo, /picycle, /ahr999, /mvrv y "
        "/hashribbons</i>"
    )
    return "\n".join(texto)


def formatear_semaforo(
    coin_id: str, votos: list[Voto], luz: str, faltan: list[str]
) -> str:
    """Respuesta de /semaforo. faltan son los indicadores que no se pudieron mirar."""
    nombre = escape(coin_id.replace("-", " ").title())
    emoji, color, resumen = _LUCES.get(luz, _ROJA)
    favor = sum(v.valor > 0 for v in votos)
    contra = sum(v.valor < 0 for v in votos)
    texto = [
        f"{emoji} <b>{nombre}</b>: {color}",
        resumen,
        f"<i>{favor} a favor · {contra} en contra · "
        f"{len(votos) - favor - contra} en medio</i>",
        "",
    ]
    for v in votos:
        marca = "✅" if v.valor > 0 else "❌" if v.valor < 0 else "⚪"
        texto.append(f"{marca} <b>{escape(v.nombre)}</b>: {escape(v.motivo)}")
    texto.append("")
    if faltan:
        texto.append(f"<i>Sin datos de {escape(', '.join(faltan))}</i>")
    texto.append(
        "<i>Junta lo que dicen los indicadores, no es un consejo. El detalle de "
        "cada uno: /rsi, /macd, /bollinger, /media, /miedo y /funding</i>"
    )
    return "\n".join(texto)


def _luz(luz: str | None) -> str:
    """'🟢 luz verde', o que aún no la sé."""
    if luz is None:
        return "aún sin luz"
    emoji, color, _ = _LUCES.get(luz, _ROJA)
    return f"{emoji} {color}"


def formatear_semaforo_puesto(a: AvisoSemaforo) -> str:
    """Respuesta al poner /semaforo btc avisa."""
    ahora = f" Ahora, {_luz(a.luz)}." if a.luz else ""
    return (
        f"🔔 Te aviso cuando cambie la luz de <b>{_nombre(a.coin_id)}</b>.{ahora}\n"
        "<i>La miro una vez al día, con el día ya cerrado y sin el funding, para no "
        "avisarte de cada vaivén. Por eso puede no coincidir con /semaforo.</i>\n"
        f"Para quitarlo: /semaforo {escape(a.coin_id)} avisa no"
    )


def formatear_semaforos_puestos(lista: list[AvisoSemaforo]) -> str:
    """/semaforo avisa a secas: las que tienes puestas."""
    if not lista:
        return f"No tienes ningún aviso del semáforo. Ponlo así: {EJEMPLO_SEMAFORO}"
    return "\n".join(
        [
            "🚦 <b>Avisos del semáforo</b>",
            "",
            *(f"{_nombre(a.coin_id)}: {_luz(a.luz)}" for a in lista),
            "",
            "<i>Para quitar uno: /semaforo btc avisa no</i>",
        ]
    )


def formatear_semaforo_cambia(
    coin_id: str, antes: str, luz: str, votos: list[Voto]
) -> str:
    """El aviso de que una ha cambiado de color, con quién la ha movido."""
    texto = [
        f"🚦 <b>{_nombre(coin_id)}</b> pasa de {_luz(antes)} a {_luz(luz)}",
        _LUCES.get(luz, _ROJA)[2],
    ]
    for v in votos:
        if v.valor:
            marca = "✅" if v.valor > 0 else "❌"
            texto.append(f"{marca} {escape(v.nombre)}: {escape(v.motivo)}")
    texto.append(f"<i>No es un consejo. Como va ahora, /semaforo {escape(coin_id)}</i>")
    return "\n".join(texto)


def _pct_funding(valor: float) -> str:
    return f"{valor:+.4f}%".replace(".", ",")


def formatear_aviso_funding(f: Funding) -> str:
    """El aviso de /funding btc avisa, al entrar en una de las dos puntas."""
    simbolo = escape(f.par.removesuffix("USDT"))
    tasa = f.ahora if f.semana is None else f.semana
    de_que = "Media de la semana" if f.semana is not None else "Último pago"
    texto = [
        f"{f.emoji} <b>Funding de {simbolo}: {f.nivel.lower()}</b>",
        f"{de_que}: <b>{_pct_funding(tasa)}</b> cada 8 h (lo normal es +0,01%)",
    ]
    if f.que_pasa:
        texto.append(f.que_pasa)
    texto.append(
        f"<i>El detalle, en /funding {simbolo.lower()}. No repito hasta que se "
        "calme y vuelva a pasar</i>"
    )
    return "\n".join(texto)


def formatear_oi(i: Interes, coin_id: str) -> str:
    """Respuesta de /oi."""
    simbolo = escape(i.par.removesuffix("USDT"))
    contratos = [d.contratos for d in i.dias]
    lineas = [
        f"📊 <b>Futuros de {_nombre(coin_id)}</b> · {escape(i.par)} en Binance",
        f"Apostado ahora: <b>{_num(i.hoy.contratos)} {simbolo}</b> "
        f"(unos {grande(i.hoy.valor)} de dólares)",
    ]
    if len(contratos) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(contratos, BARRAS_MOVIL))}</code>")
    tramos = [
        f"{nombre}: {_signo(c)}"
        for dias, nombre in ((1, "24 h"), (7, "7 días"), (30, "30 días"))
        if (c := i.cambio(dias)) is not None
    ]
    lineas.append(" · ".join(tramos))
    if i.maximo and len(contratos) > 7:
        lineas.append("🔝 Lo más alto del último mes")

    emoji, que_pasa = lectura(i)
    dias = min(7, len(i.dias) - 1)
    semana = "la semana" if dias == 7 else f"{_veces(dias, 'día', 'días')}"
    lineas += [
        "",
        f"{emoji} <b>{que_pasa}</b>",
        f"En {semana}, lo apostado {_signo(i.cambio(dias))} y el precio "
        f"{_signo(i.cambio_precio(dias))}.",
        "",
        "<i>Cuento contratos y no dólares, para que una subida del precio no "
        "parezca dinero nuevo. Hacia qué lado apuestan: "
        f"/funding {simbolo.lower()}</i>",
    ]
    return "\n".join(lineas)


def _millones(valor: float, corto: bool) -> str:
    """'12,3 M', '850 mil', con '+' delante si el libro no llegaba."""
    if valor >= 1e6:
        texto = f"{valor / 1e6:.1f} M".replace(".", ",")
    else:
        texto = f"{valor / 1e3:.0f} mil"
    return f"+{texto}" if corto else texto


def formatear_kimchi(k: Kimchi) -> str:
    """Respuesta de /kimchi."""

    def pct(valor: float) -> str:
        return "0,00%" if abs(valor) < 0.005 else _pct2(valor)

    def entero(valor: float) -> str:
        return f"{valor:,.0f}".replace(",", ".")

    primas = [d.prima for d in k.dias]
    cambio = f"{k.cambio:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".")
    lineas = [
        f"🇰🇷 <b>Prima kimchi: {pct(k.ahora)}</b> · {escape(k.simbolo)}",
        f"Upbit: ₩{entero(k.wones)} · Binance: ${_num(k.dolares)}",
        f"<i>A {cambio} wones el dólar</i>",
    ]
    if len(primas) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(primas, BARRAS_MOVIL))}</code>")
    if len(primas) >= 7:
        lineas.append(
            f"En {_veces(len(primas), 'día', 'días')}: media {pct(k.media)}, "
            f"entre {pct(min(primas))} y {pct(max(primas))}"
        )

    lectura = {
        "euforia": "🔥 <b>Euforia en Corea</b>: en los techos de 2018 y de 2021 "
        "llegó a pasar del 20%",
        "ganas": "🌶 <b>Pagan bastante más en Corea</b>: allí hay ganas de comprar",
        "descuento": "🧊 <b>Más barato en Corea</b>: allí venden o no hay interés",
    }.get(k.nivel, "😐 <b>Lo normal</b>: en Corea suele ir algo por encima")
    lineas += [
        "",
        lectura,
        "",
        "<i>Corea pone trabas a sacar dinero del país, así que su precio puede "
        "separarse del resto. El cambio es el del BCE, que no da fines de semana: "
        "esos días vale el del viernes.</i>",
    ]
    return "\n".join(lineas)


def formatear_premium(p: Premium) -> str:
    """Respuesta de /premium."""

    def pct(valor: float) -> str:
        # Una media de -0,001 saldría "-0,00%".
        return "0,00%" if abs(valor) < 0.005 else _pct2(valor)

    primas = [h.prima for h in p.horas]
    dias = round(len(p.horas) / 24)
    lineas = [
        f"🇺🇸 <b>Prima de Coinbase: {pct(p.ahora)}</b> · {escape(p.simbolo)}",
        f"Coinbase: ${_num(p.coinbase)} · Binance: ${_num(p.binance)}",
    ]
    if len(primas) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(primas, BARRAS_MOVIL))}</code>")
    if dias >= 1:
        lineas.append(
            f"En {_veces(dias, 'día', 'días')}: media {pct(p.media)}, "
            f"entre {pct(min(primas))} y {pct(max(primas))}"
        )

    if p.lado == "compran":
        lectura = (
            "🟢 <b>Se paga más en Coinbase</b>: compran con ganas en EE. UU., "
            "que es donde compran los fondos"
        )
    elif p.lado == "venden":
        lectura = "🔴 <b>Se paga menos en Coinbase</b>: venden más en EE. UU."
    else:
        lectura = "😐 <b>Casi igual en los dos</b>: nada que destacar"
    lineas += [
        "",
        lectura,
        "",
        "<i>Coinbase es donde compran los grandes de EE. UU. y Binance, el resto. "
        "Al de Binance le quito lo que el USDT se separa del dólar, que si no "
        "parecería prima y no lo es.</i>",
    ]
    return "\n".join(lineas)


def formatear_profundidad(p: Profundidad, coin_id: str) -> str:
    """Respuesta de /profundidad."""
    simbolo = escape(p.par.removesuffix("USDT"))
    filas = [f"{'':5} {'subir':>9} {'bajar':>9}"]
    for t in p.tramos:
        pct = f"{t.pct:g}%".replace(".", ",")
        subir = _millones(t.subir, t.subir_corto)
        bajar = _millones(t.bajar, t.bajar_corto)
        filas.append(f"{pct:5} {subir:>9} {bajar:>9}")

    lineas = [
        f"🧱 <b>Profundidad de {_nombre(coin_id)}</b> · {escape(p.par)} en Binance",
        f"Precio: ${_num(p.precio)}",
        "",
        "Dólares que habría que comprar o vender de golpe para moverlo:",
        "<code>" + "\n".join(filas) + "</code>",
    ]
    if any(t.subir_corto or t.bajar_corto for t in p.tramos):
        lineas.append("<i>Con + es que el libro se acaba antes: hace falta más.</i>")

    if p.lado == "compran":
        lectura = "🛡 <b>Hay más esperando para comprar</b>: hacia abajo aguanta más"
    elif p.lado == "venden":
        lectura = "🧱 <b>Hay más esperando para vender</b>: hacia arriba le cuesta más"
    else:
        lectura = "⚖️ <b>Parecido a los dos lados</b>"
    lineas += [
        "",
        lectura,
        "",
        "<i>Solo cuenta Binance al contado, y las órdenes se ponen y se quitan en "
        "segundos: es una foto de ahora. Cuánto hay apostado en futuros: "
        f"/oi {simbolo.lower()}</i>",
    ]
    return "\n".join(lineas)


def formatear_aviso_longshort(ls: LongShort) -> str:
    """El aviso de /longshort btc avisa, al irse más gente de lo normal a un lado."""
    simbolo = escape(ls.par.removesuffix("USDT"))
    emoji, que_pasa = lectura_longshort(ls)
    return "\n".join(
        [
            f"{emoji} <b>{simbolo}: {que_pasa.lower()}</b>",
            f"🔺 {ls.hoy.largos:.0f}% apuesta a que sube, cuando lo normal del mes "
            f"es un {ls.media:.0f}%",
            "Cuando casi todos van al mismo lado, el precio suele ir a pillarlos.",
            f"<i>El detalle, en /longshort {simbolo.lower()}. No repito hasta que "
            "se calme y vuelva a pasar</i>",
        ]
    )


def formatear_longshort(ls: LongShort, coin_id: str, avisa: bool = False) -> str:
    """Respuesta de /longshort."""
    simbolo = escape(ls.par.removesuffix("USDT"))

    def pct(valor: float) -> str:
        return f"{valor:.0f}%"

    lineas = [
        f"⚖️ <b>Largos y cortos de {_nombre(coin_id)}</b> · {escape(ls.par)} en Binance",
        f"🔺 {pct(ls.hoy.largos)} apuesta a que sube · "
        f"🔻 {pct(ls.hoy.cortos)} a que baja",
        # Redondeada antes: la barra corta hacia abajo y saldría 70% junto a un 71%.
        _barra_progreso(round(ls.hoy.largos)),
    ]
    largos = [r.largos for r in ls.todos]
    if len(largos) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(largos, BARRAS_MOVIL))}</code>")
    if len(largos) >= 7:
        lineas.append(
            f"Media de {_veces(len(largos), 'día', 'días')}: {pct(ls.media)} a que sube"
        )
    if ls.grandes is not None:
        lineas.append(
            f"Los que más mueven: {pct(ls.grandes.largos)} a que sube, "
            "contando por dinero"
        )

    emoji, que_pasa = lectura_longshort(ls)
    lineas += ["", f"{emoji} <b>{que_pasa}</b>"]
    if avisa:
        lineas += [
            "",
            "🔔 Te aviso si se va más gente de lo normal a un lado. Para quitarlo: "
            f"/longshort {simbolo.lower()} no",
        ]
    lineas += [
        "",
        "<i>Cuento cuentas, no dinero: uno con 10 € vale lo mismo que una ballena. "
        "Cuando casi todos van al mismo lado, el precio suele ir a pillarlos. "
        f"Cuánto hay apostado: /oi {simbolo.lower()}</i>",
    ]
    return "\n".join(lineas)


def formatear_arcoiris(a: Arcoiris) -> str:
    """El pie de /arcoiris, y lo que se manda si la imagen no sale."""

    def dolares(valor: float) -> str:
        return f"${valor:,.0f}".replace(",", ".")

    cuando, precio = a.hoy
    franja = a.franja
    lineas = [
        f"🌈 <b>Bitcoin en el arcoíris: {FRANJAS[franja]}</b>",
        f"Precio: {dolares(precio)} · su curva: {dolares(a.curva(cuando))} "
        f"({_signo(a.sobre_curva)})",
        f"Franja {franja + 1} de {len(FRANJAS)}, contando desde abajo.",
    ]
    if franja < len(FRANJAS) - 1:
        arriba = a.precio_borde(cuando, franja + 1)
        lineas.append(f"Sube a «{FRANJAS[franja + 1]}» desde {dolares(arriba)}")
    if franja > 0:
        abajo = a.precio_borde(cuando, franja)
        lineas.append(f"Baja a «{FRANJAS[franja - 1]}» por debajo de {dolares(abajo)}")
    lineas += [
        "",
        f"<i>La curva sale de ajustar los precios diarios de Binance desde "
        f"{a.dias[0][0].year} a una ley de potencias: el precio frente a los días "
        "desde el primer bloque. Las franjas reparten a partes iguales entre lo más "
        "bajo y lo más alto que ha estado. Es un dibujo, no una predicción.</i>",
    ]
    return "\n".join(lineas)


def formatear_mayer(m: Mayer, coin_id: str) -> str:
    """Respuesta de /mayer."""

    def multiple(valor: float) -> str:
        return f"{valor:.2f}".replace(".", ",")

    def mes(d) -> str:
        return f"{NOMBRES_MESES[d.cuando.month - 1][:3]} {d.cuando.year}"

    def dolares(valor: float) -> str:
        # En bitcoin los céntimos sobran; en una de céntimos, no.
        return (
            f"${valor:,.0f}".replace(",", ".") if valor >= 1000 else f"${_num(valor)}"
        )

    hoy = m.hoy
    emoji, zona = m.zona
    lineas = [
        f"📐 <b>Múltiplo de Mayer de {_nombre(coin_id)}: {multiple(hoy.multiple)}</b>",
        f"Precio: {dolares(hoy.precio)} · media de 200 días: {dolares(m.media)}",
    ]
    ultimo_año = [d.multiple for d in m.dias[-365:]]
    if len(ultimo_año) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(ultimo_año, BARRAS_MOVIL))}</code>")
    lineas += [
        "",
        f"{emoji} <b>{zona}</b>",
        f"Desde {m.dias[0].cuando.year}, el {m.por_debajo:.0f}% de los días "
        "estuvo más bajo que hoy.",
        f"Lo más alto: {multiple(m.maximo.multiple)} en {mes(m.maximo)} · "
        f"lo más bajo: {multiple(m.minimo.multiple)} en {mes(m.minimo)}",
    ]
    if hoy.multiple < 1:
        lineas.append(
            f"Para volver a su media tendría que subir a {dolares(m.media)} "
            f"({_signo((m.media / hoy.precio - 1) * 100)})."
        )
    if hoy.multiple < BURBUJA:
        lineas.append(
            f"Zona de burbuja (2,4): a partir de {dolares(m.media * BURBUJA)}."
        )
    lineas += [
        "",
        "<i>El precio entre su media de 200 días, en dólares. Por debajo de 1 "
        "está más barato que de media en los últimos siete meses; por encima de "
        "2,4 solía ser burbuja. Se pensó para bitcoin: en otras dice menos.</i>",
    ]
    return "\n".join(lineas)


def formatear_maxpain(m: MaxPain, coin_id: str) -> str:
    """Respuesta de /maxpain."""

    def dolares(valor: float) -> str:
        return f"${valor:,.0f}".replace(",", ".")

    def cuanto(v: Vencimiento) -> str:
        monedas = f"{v.abiertas:,.0f}".replace(",", ".")
        total = v.abiertas * v.precio
        if total < 1e6:
            return f"{monedas} {v.moneda} en opciones ({dolares(total)})"
        millones = f"{total / 1e6:,.0f}".replace(",", ".")
        return f"{monedas} {v.moneda} en opciones ({millones} millones de $)"

    def cuando(v: Vencimiento) -> str:
        local = v.vence.astimezone()
        return f"el {DIAS_SEMANA[local.weekday()]} {local:%d/%m} a las {local:%H:%M}"

    v = m.viernes
    dolor = v.max_pain
    lado = "por encima" if v.precio >= dolor else "por debajo"
    distancia = f"{abs(v.precio / dolor - 1) * 100:.1f}%".replace(".", ",")
    lineas = [
        f"🎯 <b>Max pain de {_nombre(coin_id)}: {dolares(dolor)}</b>",
        f"Vencen {cuando(v)}: {cuanto(v)}.",
        f"Ahora está a {dolares(v.precio)}, un {distancia} {lado}.",
        "",
    ]
    if v.put_call is not None:
        apuesta = (
            "más apuestas a que sube" if v.put_call < 1 else "más seguros contra caídas"
        )
        ratio = f"{v.put_call:.2f}".replace(".", ",")
        lineas.append(f"Puts entre calls: {ratio}, {apuesta}.")
    calls, puts = v.mas_abiertas(True), v.mas_abiertas(False)
    if calls is not None and puts is not None:
        lineas.append(
            f"Donde más calls hay: {dolares(calls)} · más puts: {dolares(puts)}"
        )
    if m.gordo.vence != v.vence:
        lineas += [
            "",
            f"El grande de verdad vence {cuando(m.gordo)}: {cuanto(m.gordo)}, "
            f"con el max pain en {dolares(m.gordo.max_pain)}.",
        ]
    lineas += [
        "",
        "<i>El precio de vencimiento con el que menos cobran los que compraron "
        "opciones. Se dice que el precio tiende a acercarse a él los días antes, "
        "sobre todo en los vencimientos grandes, pero no siempre pasa. Con las "
        "opciones abiertas en Deribit.</i>",
    ]
    return "\n".join(lineas)


def formatear_dvol(d: Dvol, coin_id: str) -> str:
    """Respuesta de /dvol."""

    def valor(x: float) -> str:
        return f"{x:.1f}".replace(".", ",")

    def mes(dia) -> str:
        return f"{NOMBRES_MESES[dia.cuando.month - 1][:3]} {dia.cuando.year}"

    def mas_menos(x: float) -> str:
        return f"±{x:.1f}%".replace(".", ",")

    hoy = d.hoy
    emoji, zona = d.zona
    lineas = [f"🎢 <b>DVOL de {_nombre(coin_id)}: {valor(hoy.valor)}</b>"]
    if len(d.dias) >= MINIMO_BARRAS:
        valores = [x.valor for x in d.dias]
        lineas.append(f"<code>{sparkline(muestrear(valores, BARRAS_MOVIL))}</code>")
    lineas += ["", f"{emoji} <b>{zona}</b>"]
    antes = d.hace_semana
    if antes:
        cambio = f"{hoy.valor - antes.valor:+.1f}".replace(".", ",")
        lineas.append(f"Hace una semana: {valor(antes.valor)} ({cambio})")
    lineas += [
        f"En el último año, el {d.por_debajo:.0f}% de los días estuvo más bajo.",
        f"Lo más alto: {valor(d.maximo.valor)} en {mes(d.maximo)} · "
        f"lo más bajo: {valor(d.minimo.valor)} en {mes(d.minimo)}",
        "",
        f"Las opciones cuentan con que se mueva {mas_menos(d.esperado(1))} en un "
        f"día, {mas_menos(d.esperado(7))} en una semana o "
        f"{mas_menos(d.esperado(30))} en un mes. Dos de cada tres veces se queda "
        "dentro.",
        "",
        "<i>El índice de volatilidad de Deribit, donde se negocian casi todas las "
        "opciones de cripto: lo que el mercado espera que se mueva en un año, en %. "
        "Es como el VIX de la bolsa: sube con el miedo, y suele ser cuando el "
        "precio cae.</i>",
    ]
    return "\n".join(lineas)


def formatear_cme(c: Cme) -> str:
    """Respuesta de /cme."""

    def dolares(valor: float) -> str:
        return f"${valor:,.0f}".replace(",", ".")

    def cuando(momento: datetime) -> str:
        local = momento.astimezone()
        return f"el {DIAS_SEMANA[local.weekday()]} {local:%d/%m} a las {local:%H:%M}"

    def horas(h: float) -> str:
        if h < 1:
            return "en la primera hora"
        if h < 48:
            return f"{h:.0f} h después"
        return f"{h / 24:.0f} días después"

    lineas = ["🕳️ <b>Hueco del CME de bitcoin</b>"]
    if c.parado:
        cerro, antes = c.parado
        ahora = _signo((c.precio / antes - 1) * 100)
        lineas += [
            f"🔒 El CME está parado desde {cuando(cerro)}, cuando bitcoin "
            f"estaba a {dolares(antes)}.",
            f"Si abriera ahora, el hueco sería de {ahora}.",
        ]
    h = c.ultimo
    if h:
        lado = "hacia arriba" if h.tamaño >= 0 else "hacia abajo"
        if c.parado:
            lineas.append("")
        lineas += [
            f"El último: cerró {cuando(h.viernes)} a {dolares(h.antes)} y abrió "
            f"{cuando(h.domingo)} a {dolares(h.despues)}, un hueco de "
            f"{_signo(h.tamaño)} {lado}.",
        ]
        if h.horas is not None:
            lineas.append(f"✅ Cerrado {cuando(h.cerrado)}, {horas(h.horas)}.")
        else:
            lineas.append(
                f"⏳ Sigue abierto: para cerrarlo tendría que volver a "
                f"{dolares(h.antes)} ({_signo((h.antes / c.precio - 1) * 100)} "
                "desde ahora)."
            )

    if c.pendientes:
        lineas += ["", "De antes siguen sin cerrar:"]
        for p in c.pendientes:
            lineas.append(
                f"· {dolares(p.antes)}, del {p.viernes.astimezone():%d/%m} "
                f"({_signo((p.antes / c.precio - 1) * 100)})"
            )
    if len(c.huecos) > 1:
        rapidos = sum(1 for x in c.cerrados if x.horas is not None and x.horas < 48)
        lineas += [
            "",
            f"De los {len(c.huecos)} últimos fines de semana se cerraron "
            f"{len(c.cerrados)}, {rapidos} de ellos en menos de dos días.",
        ]
    lineas += [
        "",
        "<i>Los futuros de bitcoin del CME paran el fin de semana. Si el domingo "
        "abren lejos del viernes queda un hueco, y se dice que el precio suele "
        "volver a cerrarlo. Lo miro con el bitcoin de Binance y sin festivos, "
        "así que es aproximado.</i>",
    ]
    return "\n".join(lineas)


def formatear_picycle(p: PiCycle) -> str:
    """Respuesta de /picycle."""

    def dolares(valor: float) -> str:
        return f"${valor:,.0f}".replace(",", ".")

    hoy = p.hoy
    emoji, zona = p.zona
    lineas = [
        "🥧 <b>Pi Cycle Top de bitcoin</b>",
        f"Media de 111 días: {dolares(hoy.rapida)} · "
        f"el doble de la de 350: {dolares(hoy.lenta)}",
    ]
    ultimo_año = [d.ratio for d in p.dias[-365:]]
    if len(ultimo_año) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(ultimo_año, BARRAS_MOVIL))}</code>")
    lineas += ["", f"{emoji} <b>{zona}</b>"]
    if hoy.ratio < 1:
        lineas.append(
            f"La rápida está al {hoy.ratio * 100:.0f}% de la otra: "
            f"le falta subir un {p.falta:.0f}% para cruzarse."
        )
    cruces = p.cruces
    if cruces:
        lineas.append("")
        lineas.append(
            f"Desde {p.dias[0].cuando.year} se han cruzado "
            + ("una vez:" if len(cruces) == 1 else f"{len(cruces)} veces:")
        )
        for c in cruces:
            dias = (c.maximo.cuando - c.dia.cuando).days
            maximo = dolares(c.maximo.precio)
            if dias == 0:
                tras = "y ahí fue el máximo"
            elif dias == 1:
                tras = f"y el máximo llegó al día siguiente, a {maximo}"
            else:
                tras = f"y el máximo llegó {dias} días después, a {maximo}"
            precio = dolares(c.dia.precio)
            lineas.append(f"· {c.dia.cuando:%d/%m/%Y} con bitcoin a {precio}, {tras}")
    else:
        lineas.append(f"Desde {p.dias[0].cuando.year} no se han cruzado nunca.")
    lineas += [
        "",
        "<i>Cuando la media de 111 días pasa por encima del doble de la de 350, "
        "bitcoin solía estar en su techo: acertó en 2013, 2017 y abril de 2021, "
        "pero no avisó del de noviembre de 2021. Con las velas de Binance, "
        "en dólares.</i>",
    ]
    return "\n".join(lineas)


def formatear_ahr999(a: Ahr999) -> str:
    """Respuesta de /ahr999."""

    def dolares(valor: float) -> str:
        return f"${valor:,.0f}".replace(",", ".")

    def indice(valor: float) -> str:
        return f"{valor:.2f}".replace(".", ",")

    def mes(dia) -> str:
        return f"{NOMBRES_MESES[dia.cuando.month - 1][:3]} {dia.cuando.year}"

    hoy = a.hoy
    emoji, zona = a.zona
    lineas = [f"🧮 <b>Índice ahr999 de bitcoin: {indice(hoy.indice)}</b>"]
    ultimo_año = [d.indice for d in a.dias[-365:]]
    if len(ultimo_año) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(ultimo_año, BARRAS_MOVIL))}</code>")
    lineas += [
        "",
        f"{emoji} <b>{zona}</b>",
        f"Precio: {dolares(hoy.precio)} · coste de comprar a diario 200 días: "
        f"{dolares(hoy.coste)} ({_signo((hoy.precio / hoy.coste - 1) * 100)})",
        f"Según su curva de crecimiento debería valer {dolares(hoy.crecimiento)}.",
    ]
    if hoy.indice < COMPRAR:
        lineas.append(
            f"Pasaría a la de DCA por encima de {dolares(hoy.precio_para(COMPRAR))}."
        )
    elif hoy.indice < ESPERAR:
        lineas.append(
            f"Comprar fuerte: por debajo de {dolares(hoy.precio_para(COMPRAR))} · "
            f"esperar: por encima de {dolares(hoy.precio_para(ESPERAR))}"
        )
    else:
        lineas.append(
            f"Volvería a la de DCA por debajo de {dolares(hoy.precio_para(ESPERAR))}."
        )
    desde = f"Desde {a.dias[0].cuando.year}"
    if a.por_debajo >= 1:
        historia = (
            f"{desde}, el {a.por_debajo:.0f}% de los días estuvo más bajo que hoy."
        )
    elif a.mas_bajos == 0:
        historia = f"{desde} nunca había estado tan bajo."
    else:
        if a.mas_bajos == 1:
            cuantos = "un día estuvo más bajo"
        else:
            cuantos = f"{a.mas_bajos} días estuvieron más bajos"
        historia = f"{desde} solo {cuantos} que hoy, de {len(a.dias)}."
    lineas += [
        "",
        historia,
        f"Lo más bajo: {indice(a.minimo.indice)} en {mes(a.minimo)}",
    ]
    antes = a.ultima_vez(COMPRAR)
    if antes is not None and hoy.indice >= COMPRAR:
        lineas.append(f"La última vez en zona de comprar fuerte: {mes(antes)}")
    lineas += [
        "",
        "<i>El precio entre lo que costó comprar a diario los últimos 200 días, por "
        "el precio entre lo que debería valer según una curva de crecimiento. Por "
        "debajo de 0,45, comprar fuerte; hasta 1,2, poco a poco; por encima, "
        "esperar. La curva es la que publicó su autor en 2019 y desde 2022 va "
        "bastante por encima del precio, así que ahora sale más bajo que antes. "
        "Con las velas de Binance, en dólares.</i>",
    ]
    return "\n".join(lineas)


def formatear_paciencia(p: Paciencia, coin_id: str) -> str:
    """Respuesta de /paciencia."""

    def dolares(valor: float) -> str:
        return (
            f"${valor:,.0f}".replace(",", ".") if valor >= 1000 else f"${_num(valor)}"
        )

    def veces(pct: float) -> str:
        # Que un 99,7% no salga como 100: con una sola pérdida ya no es "siempre".
        if 99.5 <= pct < 100:
            return "más del 99%"
        return f"el {pct:.0f}%"

    primero = p.plazos[0].compras[0].cuando
    lineas = [
        f"⏳ <b>Comprar {_nombre(coin_id)} un día cualquiera y aguantar</b>",
        f"Cada día desde el {primero:%d/%m/%Y} como día de compra:",
        "",
    ]
    for plazo in p.plazos:
        lineas.append(
            f"· {plazo.nombre}: ganabas {veces(plazo.ganaba)} de las veces "
            f"(lo típico: {_signo(plazo.mediana)})"
        )

    largo = p.plazos[-1]
    peor = largo.peor
    lineas.append("")
    if peor.cambio > 0:
        lineas.append(
            f"Nadie que aguantara {largo.nombre} ha perdido: lo peor fue comprar el "
            f"{peor.cuando:%d/%m/%Y} a {dolares(peor.precio)}, y aun así iba "
            f"{_signo(peor.cambio)}."
        )
    else:
        lineas.append(
            f"Aguantando {largo.nombre}, lo peor fue comprar el "
            f"{peor.cuando:%d/%m/%Y} a {dolares(peor.precio)}: {_signo(peor.cambio)}."
        )
    if p.hace:
        plazo, compra = p.hace
        lineas.append(
            f"Si compraste hace {plazo.nombre} ({compra.cuando:%d/%m/%Y}, a "
            f"{dolares(compra.precio)}), hoy vas {_signo(compra.cambio)}."
        )
    lineas += [
        "",
        "<i>Mira cuánto valía cada compra al acabar el plazo, no lo que pasó por "
        "el camino. Lo típico es la mediana: la mitad de las veces fue mejor y la "
        "otra mitad, peor. Lo de antes no asegura lo que viene. Con las velas de "
        "Binance, en dólares.</i>",
    ]
    return "\n".join(lineas)


def formatear_suelo(s: Suelo) -> str:
    """Respuesta de /suelo."""

    def dolares(valor: float) -> str:
        return f"${valor:,.0f}".replace(",", ".")

    def mes(semana) -> str:
        return f"{NOMBRES_MESES[semana.cuando.month - 1][:3]} {semana.cuando.year}"

    hoy = s.hoy
    emoji, zona = s.zona
    lineas = [
        f"🪨 <b>Bitcoin frente a su media de 200 semanas: {_signo(hoy.distancia)}</b>",
        f"Precio: {dolares(hoy.precio)} · media: {dolares(hoy.media)}",
    ]
    ultimo_año = [x.distancia for x in s.semanas[-52:]]
    if len(ultimo_año) >= MINIMO_BARRAS:
        lineas.append(f"<code>{sparkline(muestrear(ultimo_año, BARRAS_MOVIL))}</code>")
    lineas += ["", f"{emoji} <b>{zona}</b>"]
    cambio = _signo((hoy.media / hoy.precio - 1) * 100)
    if hoy.distancia >= 0:
        lineas.append(
            f"Para tocarla tendría que bajar a {dolares(hoy.media)} ({cambio})."
        )
    else:
        lineas.append(
            f"Para volver a ella tendría que subir a {dolares(hoy.media)} ({cambio})."
        )
    if s.por_debajo:
        lineas.append(
            f"Desde {s.semanas[0].cuando.year} ha cerrado por debajo "
            f"{s.por_debajo} de {len(s.semanas) - 1} semanas."
        )
    else:
        lineas.append(
            f"Desde {s.semanas[0].cuando.year} no ha cerrado nunca por debajo."
        )
    lineas.append(
        f"Lo más lejos: {_signo(s.mas_lejos.distancia)} en {mes(s.mas_lejos)} · "
        f"lo más abajo: {_signo(s.mas_abajo.distancia)} en {mes(s.mas_abajo)}"
    )
    if s.sube_al_año is not None:
        verbo = "subido" if s.sube_al_año >= 0 else "bajado"
        cuanto = f"{abs(s.sube_al_año):.0f}%"
        lineas.append(f"La media ha {verbo} un {cuanto} en un año.")
    lineas += [
        "",
        "<i>La media de los cierres de las últimas 200 semanas, unos cuatro años: "
        "un ciclo entero. Bitcoin ha ido a tocarla en el fondo de cada ciclo. "
        "Con las velas de Binance, en dólares.</i>",
    ]
    return "\n".join(lineas)


def formatear_funding(f: Funding, avisa: bool = False) -> str:
    """Respuesta de /funding. avisa, si tienes puesto el aviso de esa."""
    simbolo = escape(f.par.removesuffix("USDT"))

    def pct(valor: float) -> str:
        return f"{valor:+.4f}%".replace(".", ",")

    texto = [
        f"{f.emoji} <b>Funding de {simbolo}: {pct(f.ahora)}</b> cada 8 h",
        f"<b>{f.nivel}</b>",
    ]
    if f.que_pasa:
        texto.append(f.que_pasa)
    texto.append("")
    if f.semana is not None:
        texto.append(f"Media de la semana: {pct(f.semana)}")
    texto.append(f"Al año serían un {_decimal(f.al_año)}%")
    if avisa:
        texto += [
            "",
            f"🔔 Te aviso si se va a un extremo. Para quitarlo: /funding "
            f"{simbolo.lower()} no",
        ]
    texto += [
        "",
        "<i>Lo que pagan cada 8 h los que apuestan a que sube a los que apuestan "
        "a que baja; en negativo, al revés. Lo normal es +0,01%. Datos de los "
        "futuros de Binance</i>",
    ]
    return "\n".join(texto)


def formatear_futuro(f: Futuro, currency: str) -> str:
    """Respuesta de /futuro."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    cuando = "mañana" if f.dias == 1 else f"dentro de {f.dias} días"

    def entre(rango: tuple[float, float]) -> str:
        return f"entre {simbolo}{_num(rango[0])} y {simbolo}{_num(rango[1])}"

    al_dia = f"{f.al_dia:.1f}".replace(".", ",")
    return "\n".join(
        [
            f"🔮 <b>Tu cartera {cuando}</b>",
            f"Hoy vale <b>{simbolo}{_num(f.valor)}</b>",
            "",
            f"🎯 2 de cada 3 veces: {entre(f.probable)}",
            f"🛟 9 de cada 10: {entre(f.casi_seguro)}",
            "",
            f"<i>Según lo que se ha movido en los últimos {f.contados} días, un "
            f"{al_dia}% al día, con lo que tienes hoy. No es una predicción: no "
            "dice si sube o baja, solo cuánto suele moverse. Un desplome de los "
            "gordos se sale de aquí</i>",
        ]
    )


def formatear_dominancia(d: Dominancia) -> str:
    """Respuesta de /dominancia."""
    m = d.ahora

    def pct(valor: float) -> str:
        return f"{valor:.1f}%".replace(".", ",")

    texto = [f"👑 <b>Dominancia de Bitcoin: {pct(m.bitcoin)}</b>", ""]
    for dias, puntos in d.cambios:
        tramo = "24 h" if dias == 1 else f"{dias} días"
        cambio = f"{puntos:+.1f}".replace(".", ",")
        texto.append(f"{_flecha(puntos)} {cambio} puntos en {tramo}")
    if not d.cambios:
        texto.append(
            "Aún no tengo de días anteriores para comparar: guardo una al día "
            "mientras está en marcha con --loop"
        )

    if d.hacia == "bitcoin":
        texto.append("\n🟠 El dinero vuelve a bitcoin: las altcoins pierden peso")
    elif d.hacia == "altcoins":
        texto.append("\n🌈 El dinero se va a las altcoins: bitcoin pierde peso")
    elif d.hacia == "":
        texto.append("\n⚖️ Ni a un lado ni a otro: se reparte más o menos igual")

    texto.append("")
    if m.ethereum is not None:
        texto.append(f"Ethereum: {pct(m.ethereum)}")
    if m.estables is not None:
        texto.append(f"Estables: {pct(m.estables)}")
    if m.resto is not None:
        texto.append(f"El resto de altcoins: {pct(m.resto)}")
    texto.append(
        "<i>Qué parte de todo el mercado es bitcoin. Si sube aunque bitcoin "
        "baje, las demás bajan más</i>"
    )
    return "\n".join(texto)


def _pct2(valor: float) -> str:
    return f"{valor:+.2f}%".replace(".", ",")


def formatear_horas(
    coin_id: str, h: Horas, horas: float, ahora: datetime | None = None
) -> str:
    """Respuesta de /horas."""
    nombre = escape(coin_id.replace("-", " ").title())
    barata, cara = h.medias[h.barata], h.medias[h.cara]
    texto = (
        f"🕐 <b>{nombre}</b> por horas, {nombre_periodo(horas)}\n\n"
        f"🟢 Más barata sobre las <b>{h.barata:02d}:00</b> ({barata:+.2f}%)\n"
        f"🔴 Más cara sobre las <b>{h.cara:02d}:00</b> ({cara:+.2f}%)\n"
    )
    if h.ahorro > 0:
        texto += (
            f"Comprando a las {h.barata:02d}:00 y no a las {h.cara:02d}:00, "
            f"un <b>{h.ahorro:.2f}%</b> más barato\n"
        )
    hora = (ahora or datetime.now()).astimezone().hour
    if hora in h.medias:
        media = h.medias[hora]
        if media < 0:
            como = "más barata que la media del día"
        elif media > 0:
            como = "más cara que la media del día"
        else:
            como = "justo en la media del día"
        texto += (
            f"\nAhora son las {hora:02d}:00: a esta hora suele estar "
            f"{media:+.2f}%, {como}\n"
        )
    # Si falta alguna hora, las etiquetas de los lados mentirían.
    if len(h.medias) == 24:
        texto += f"\n<code>00h {sparkline(list(h.medias.values()))} 23h</code>\n"

    dias = "1 día completo" if h.dias == 1 else f"{h.dias} días completos"
    texto += f"\n<i>Comparado con la media de cada día, en {dias}</i>"
    if cara - barata < 0.5:
        texto += "\n<i>La diferencia es pequeña: no lo tomes como una regla.</i>"
    return texto


def formatear_vuelta(e: Equilibrio, currency: str) -> str:
    """Aviso de que una que perdía ya vale lo que te costó."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(e.coin_id.replace("-", " ").title())
    return (
        f"🟢 <b>{nombre}</b> vuelve a lo que te costó, {simbolo}{_num(e.medio)}\n"
        f"Ahora está a <b>{simbolo}{_num(e.precio)}</b>. Ya no pierdes con ella."
    )


def formatear_equilibrio(c: Cartera, currency: str) -> str:
    """Respuesta de /equilibrio."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = ["🧮 <b>Para no perder</b>", ""]
    for e in c.criptos:
        nombre = escape(e.coin_id.replace("-", " ").title())
        if e.falta > 0:
            como = f"falta <b>{e.falta:+.2f}%</b>"
        else:
            como = f"ya ganas, aguanta <b>{e.falta:+.2f}%</b>"
        texto.append(
            f"{'🔴' if e.falta > 0 else '🟢'} <b>{nombre}</b> a "
            f"{simbolo}{_num(e.medio)} · {como}"
        )
        texto.append(f"   <i>ahora {simbolo}{_num(e.precio)}</i>")

    if c.total is not None:
        if c.total > 0:
            texto.append(f"\n📦 Todo junto tendría que subir un <b>{c.total:+.2f}%</b>")
        else:
            texto.append(
                f"\n📦 Todo junto vas ganando: aguanta una bajada del "
                f"<b>{-c.total:.2f}%</b>"
            )
    if c.sin_coste:
        nombres = ", ".join(escape(x.replace("-", " ").title()) for x in c.sin_coste)
        texto.append(f"\n<i>De {nombres} no sé lo que te costó.</i>")
    return "\n".join(texto)


def formatear_doble(c: CarteraDoble, currency: str) -> str:
    """Respuesta de /doble."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = ["✌️ <b>Para doblar lo que metiste</b>", ""]
    for d in c.criptos:
        nombre = escape(d.coin_id.replace("-", " ").title())
        if d.falta > 0:
            como = f"falta <b>{d.falta:+.2f}%</b>"
        else:
            como = "ya lo has doblado"
        texto.append(
            f"{'🔴' if d.falta > 0 else '🟢'} <b>{nombre}</b> a "
            f"{simbolo}{_num(d.objetivo)} · {como}"
        )
        texto.append(
            f"   <i>ahora {simbolo}{_num(d.precio)}, te salió a "
            f"{simbolo}{_num(d.medio)}</i>"
        )

    if c.total is not None:
        if c.total > 0:
            texto.append(f"\n📦 Todo junto tendría que subir un <b>{c.total:+.2f}%</b>")
        else:
            texto.append("\n📦 Todo junto ya lo has doblado 🎉")
    if c.sin_coste:
        nombres = ", ".join(escape(x.replace("-", " ").title()) for x in c.sin_coste)
        texto.append(f"\n<i>De {nombres} no sé lo que te costó.</i>")
    return "\n".join(texto)


def formatear_mitad(c: CarteraMitad, currency: str) -> str:
    """Respuesta de /mitad."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = ["🪓 <b>Para perder la mitad de lo que metiste</b>", ""]
    for m in c.criptos:
        nombre = escape(m.coin_id.replace("-", " ").title())
        if m.aguanta > 0:
            como = f"aguanta <b>{-m.aguanta:+.2f}%</b>"
        else:
            como = "ya está por debajo"
        texto.append(
            f"{'🟢' if m.aguanta > 0 else '🔴'} <b>{nombre}</b> a "
            f"{simbolo}{_num(m.objetivo)} · {como}"
        )
        texto.append(
            f"   <i>ahora {simbolo}{_num(m.precio)}, te salió a "
            f"{simbolo}{_num(m.medio)}</i>"
        )

    if c.total is not None:
        if c.total > 0:
            texto.append(
                f"\n📦 Todo junto aguanta una bajada del <b>{c.total:.2f}%</b>"
            )
        else:
            texto.append("\n📦 Todo junto ya vale menos de la mitad de lo que metiste")
    if c.sin_coste:
        nombres = ", ".join(escape(x.replace("-", " ").title()) for x in c.sin_coste)
        texto.append(f"\n<i>De {nombres} no sé lo que te costó.</i>")
    return "\n".join(texto)
