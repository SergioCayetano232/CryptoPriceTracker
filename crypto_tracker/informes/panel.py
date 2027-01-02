"""El panel web: lo que tienes, lo que vigilas y tus alertas, en una página."""

import calendar
import gzip
import hashlib
import hmac
import json
import math
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from statistics import median
from urllib.parse import parse_qs, parse_qsl, urlsplit

from ..avisos import calma as calma_
from ..avisos import proximo, recordar
from ..avisos import stop as stop_
from ..avisos import volumen as volumen_
from ..avisos.avisados import Aviso, Ultimo, juntar
from ..avisos.puntuales import CARTERA, Puntual
from ..curiosidades import prediccion as prediccion_
from ..hacienda import compensar as compensar_
from ..hacienda import fifo as fifo_
from ..hacienda import impuestos as impuestos_
from ..hacienda import lotes as lotes_
from ..hacienda import sivendo as sivendo_
from ..indicadores import atr as atr_
from ..indicadores import bollinger as bollinger_
from ..indicadores import caida as caida_
from ..indicadores import correlacion as correlacion_
from ..indicadores import diasemana as diasemana_
from ..indicadores import divergencia as divergencia_
from ..indicadores import dominancia as dominancia_
from ..indicadores import estocastico, halving, pivotes, soporte, volatilidad
from ..indicadores import finde as finde_
from ..indicadores import horas as horas_
from ..indicadores import impulso as impulso_
from ..indicadores import lateral as lateral_
from ..indicadores import macd as macd_
from ..indicadores import media as media_
from ..indicadores import mejoresdias as mejoresdias_
from ..indicadores import patron as patron_
from ..indicadores import racha as racha_
from ..indicadores import rsi as rsi_
from ..indicadores import semaforo as semaforo_
from ..indicadores import supertrend as supertrend_
from ..indicadores import td as td_
from ..indicadores import velas as velas_
from ..indicadores.miedo import Indice
from ..indicadores.velas import Vela
from ..inversion import arrepentido as arrepentido_
from ..inversion import calmar as calmar_
from ..inversion import comisiones as comisiones_
from ..inversion import contribucion as contribucion_
from ..inversion import deposito as deposito_
from ..inversion import emocion as emocion_
from ..inversion import equilibrio as equilibrio_
from ..inversion import escenario as escenario_
from ..inversion import fantasma as fantasma_
from ..inversion import futuro as futuro_
from ..inversion import ganancias as ganancias_
from ..inversion import gratis as gratis_
from ..inversion import herencia as herencia_
from ..inversion import hodl as hodl_
from ..inversion import ideal as ideal_
from ..inversion import inflacion as inflacion_
from ..inversion import kelly as kelly_
from ..inversion import limite as limite_
from ..inversion import pelotazo as pelotazo_
from ..inversion import primera as primera_
from ..inversion import rebalanceo as rebalanceo_
from ..inversion import record as record_
from ..inversion import rentabilidad as rentabilidad_
from ..inversion import reparto as reparto_
from ..inversion import riesgo as riesgo_
from ..inversion import sesgo as sesgo_
from ..inversion import sharpe as sharpe_
from ..inversion import tesis as tesis_
from ..inversion import timing as timing_
from ..inversion import vsbtc as vsbtc_
from ..inversion.cartera import Entonces, Valor
from ..inversion.movimientos import Movimiento, en_orden, precio_medio
from ..mensajes.base import SIMBOLOS, _num
from ..nucleo.config import Posicion, Watch
from ..nucleo.simbolos import de_id
from .tarjeta_anual import TarjetaAnual

# Más puntos que esto no se ven en pantalla y solo engordan la página.
PUNTOS_GRAFICA = 160
PUNTOS_MINI = 40

# Los movimientos que salen en el panel: más ya es para /movimientos.
RECIENTES = 5

# Lo que se puede ver en la gráfica, en horas. Sin decir nada, la semana.
TRAMOS = {"24h": 24, "7d": 24 * 7, "30d": 24 * 30, "90d": 24 * 90, "365d": 24 * 365}
TRAMO = "7d"
# El año, con un precio cada 6 horas: con todos tardaría el doble en cada refresco,
# y en la pantalla no se notaría.
LARGO = "365d"
CADA = {LARGO: 6}

# Las fechas que salen como mucho, y hasta dónde se miran los cumpleaños.
FECHAS = 5
DIAS_CUMPLES = 60

# Cómo se puede ordenar lo que tienes. Sin decir nada, por lo que vale.
ORDENES = ("valor", "24h", "ganancia")
# Y lo que vigilas. Sin decir nada, como las tienes puestas.
ORDENES_VIGILO = ("tuyo", "24h", "rsi", "nombre")

# Las barras de lo que gana cada una: con más, no caben junto al anillo.
APORTES = 6

# El mosaico: más piezas serían cuadritos sin nombre. Lo que sobra va en «Otras».
PIEZAS = 10
# Ancho entre alto de la caja. En el móvil se estira, pero el área de cada una
# sigue siendo proporcional a lo que pesa.
MOSAICO_RATIO = 2.0

# Para abrir el panel a la red de casa: más corta se adivina probando.
MIN_CLAVE = 16

# Desde Telegram: lo que vale su firma y lo que dura la sesión que da.
VIDA_FIRMA = 24 * 3600
VIDA_SESION = 12 * 3600
# Lo que dura un enlace de /enlace para enseñar la cartera.
VIDA_ENLACE = 24 * 3600

# Si en tres consultas seguidas no ha guardado nada, algo le pasa al bot.
CICLOS_PARADO = 3


@dataclass(frozen=True)
class Fila:
    """Una cripto de la cartera."""

    coin_id: str
    cantidad: float
    precio: float
    valor: float
    invertido: float | None
    cambio_24h: float | None
    peso: float
    linea: list[float] = field(default_factory=list)
    # El precio en el tramo de la gráfica, para el detalle al pulsarla.
    larga: list[float] = field(default_factory=list)
    # Lo mismo en velas, para quien prefiere verlo así.
    velas: list[Vela] = field(default_factory=list)

    @property
    def medio(self) -> float | None:
        """A cuánto te salió cada una."""
        if not self.invertido or not self.cantidad:
            return None
        return self.invertido / self.cantidad

    @property
    def ganancia(self) -> float | None:
        return None if self.invertido is None else self.valor - self.invertido

    @property
    def porcentaje(self) -> float | None:
        if not self.invertido:
            return None
        return (self.valor / self.invertido - 1) * 100


@dataclass(frozen=True)
class Semaforo:
    luz: str
    votos: list[semaforo_.Voto]


@dataclass(frozen=True)
class RangoDia:
    minimo: float
    maximo: float
    donde: float  # de 0 (en el mínimo) a 1 (en el máximo)


@dataclass(frozen=True)
class Maximo:
    precio: float  # lo más alto de lo guardado
    cuando: datetime
    dias: int  # los que hay guardados, hasta 90
    lejos: float  # lo que está el precio por debajo, en % (0 si está en él)

    @property
    def en_el(self) -> bool:
        return self.lejos <= MAXIMO_CERCA


@dataclass(frozen=True)
class PicoVolumen:
    actual: float  # lo negociado en las últimas 24 h
    normal: float  # la mediana de 30 días, la de /volumen

    @property
    def veces(self) -> float:
        return self.actual / self.normal


@dataclass(frozen=True)
class Vigilada:
    coin_id: str
    watch: Watch
    precio: float | None
    cambio_24h: float | None
    linea: list[float] = field(default_factory=list)
    rsi: float | None = None  # el de 14 días; None sin días suficientes
    # Dónde salta el siguiente aviso, por arriba y por abajo.
    arriba: float | None = None
    abajo: float | None = None
    racha: racha_.Racha | None = None  # de tres días seguidos o más
    semaforo: Semaforo | None = None
    impulso: impulso_.Impulso | None = None
    supertrend: supertrend_.Supertrend | None = None
    lateral: lateral_.Lateral | None = None
    rango: RangoDia | None = None
    td: td_.Td | None = None  # solo cuando le faltan dos o menos para el nueve
    maximo: Maximo | None = None
    volumen: PicoVolumen | None = None
    macd: macd_.Macd | None = None  # solo si ha cruzado su señal hace poco
    divergencia: divergencia_.Par | None = None
    divergencia_abierta: bool = False  # el pico es de hace nada y aún puede moverse
    vela: patron_.Patron | None = None  # el de /patron en la vela de ayer
    calma: calma_.Calma | None = None  # la de /tormenta, solo si está muy quieta
    bandas: bollinger_.Bandas | None = None  # solo si el precio se ha salido


@dataclass(frozen=True)
class Alerta:
    id: int
    coin_id: str
    objetivo: float
    sube: bool
    precio: float | None
    nota: str | None = None
    repite: bool = False
    dormida: bool = False
    pausada: bool = False
    pausada_hasta: datetime | None = None

    @property
    def falta(self) -> float | None:
        """Lo que tiene que moverse el precio para que salte, en %."""
        if not self.precio:
            return None
        return (self.objetivo / self.precio - 1) * 100

    @property
    def alcanzada(self) -> bool:
        # Pasa entre que llega al precio y el siguiente ciclo del bot la manda.
        # Una dormida ya avisó: aunque esté en el precio, no va a salir otra vez.
        if not self.precio or self.dormida or self.pausada:
            return False
        return (
            self.precio >= self.objetivo if self.sube else self.precio <= self.objetivo
        )

    @property
    def a_punto(self) -> bool:
        """Para el número del icono: ya ha llegado o le falta muy poco."""
        if self.falta is None or self.dormida or self.pausada:
            return False
        # Sin redondear, un 2 % justo sale 2,0000000000000018 y no contaría.
        return self.alcanzada or round(abs(self.falta), 2) <= A_PUNTO

    @property
    def cercania(self) -> float | None:
        """De 0, lejos, a 100, a punto de saltar. None si ahora no puede saltar."""
        if self.falta is None or self.dormida or self.pausada:
            return None
        if self.alcanzada:
            return 100.0
        return max(0.0, 100 - abs(self.falta) / LEJOS_ALERTA * 100)


# Con esto o menos, en %, una alerta cuenta en el número del icono de la app.
A_PUNTO = 2

# A esta distancia, en %, la barra de una alerta sale vacía. La misma para todas:
# así se comparan de un vistazo.
LEJOS_ALERTA = 20


@dataclass(frozen=True)
class Dia:
    """Una casilla del calendario."""

    dia: date
    valor: float | None  # lo que valía tu cartera al cerrar el día
    cambio: float | None  # en % sobre el día anterior


@dataclass(frozen=True)
class Reciente:
    """Una compra o venta de las últimas, para el panel."""

    coin_id: str
    tipo: str  # "compra" o "venta"
    cantidad: float
    precio: float  # a cuánto salió cada una
    cuando: datetime
    cambio: float | None  # lo que se ha movido el precio desde entonces, en %
    nota: str | None = None  # el porqué; las de antes no la tienen


@dataclass(frozen=True)
class Apunte:
    """Cualquiera de tus movimientos, para la lista entera del panel."""

    id: int  # el de /corregir
    coin_id: str
    tipo: str  # "compra", "venta", "recompensa" o "traspaso"
    cantidad: float
    coste: float | None
    cuando: datetime
    cambio: float | None  # lo que se ha movido el precio desde entonces, en %
    nota: str | None = None


@dataclass(frozen=True)
class Aporte:
    coin_id: str
    ganancia: float
    ancho: float  # de 0 a 1, frente a la que más se mueve


@dataclass(frozen=True)
class Pieza:
    """Un trozo del mosaico. Posición y tamaño en % de la caja."""

    coin_id: str
    valor: float
    peso: float
    cambio_24h: float | None
    x: float
    y: float
    ancho: float
    alto: float
    gana: float | None = None  # sobre lo que te costó, en %; None sin el coste


@dataclass(frozen=True)
class Marca:
    """Una compra o venta encima de la gráfica del detalle."""

    tipo: str
    cantidad: float
    precio: float
    cuando: datetime
    x: float  # de 0 (el principio del tramo) a 1 (ahora)
    coin_id: str = ""


@dataclass(frozen=True)
class PasoMedio:
    """Un rato de la gráfica del detalle con el mismo precio medio."""

    desde: float  # de 0 (el principio del tramo) a 1 (ahora)
    hasta: float
    medio: float


@dataclass(frozen=True)
class Fecha:
    dia: date
    que: str
    emoji: str
    # Para que al bajar otra vez el calendario se cambie y no salga dos veces. Los
    # resúmenes no la llevan: esos ya te los manda el bot.
    clave: str = ""
    semanal: bool = False


@dataclass(frozen=True)
class Dominio:
    """Qué parte del mercado es bitcoin."""

    bitcoin: float  # en %
    cambio: float | None  # en puntos, desde la foto del día antes
    # Una foto al día, para la gráfica; vacía en lo de arriba del todo.
    serie: list[tuple[datetime, float]] = field(default_factory=list)
    # (días, puntos) del tramo más largo de /dominancia que haya, de 7 para arriba.
    largo: tuple[int, float] | None = None


@dataclass(frozen=True)
class BajoRecord:
    """Lo lejos que ha estado la cartera de su récord en cada momento."""

    puntos: list[tuple[datetime, float]]  # en %, 0 en récord y negativo debajo
    peor: float
    cuando_peor: datetime
    ultimo_record: datetime

    @property
    def ahora(self) -> float:
        return self.puntos[-1][1]


@dataclass(frozen=True)
class Volumenes:
    """Lo negociado en el tramo del detalle, en barras."""

    barras: list[float]  # de 0 a 1; 0 es un trozo sin datos
    ahora: float  # lo de las últimas 24 h
    normal: float  # la mediana del tramo
    tope: float  # lo de la barra más alta

    @property
    def veces(self) -> float:
        return self.ahora / self.normal

    def veces_barra(self, i: int) -> float:
        return self.barras[i] * self.tope / self.normal


@dataclass(frozen=True)
class Niveles:
    """Lo más cercano de /soporte por cada lado y el pivote del día de /pivotes."""

    soporte: float | None
    resistencia: float | None
    pivote: float | None


@dataclass(frozen=True)
class RiesgoPanel:
    sharpe: sharpe_.Sharpe | None  # None sin un mes de días seguidos
    sharpe_btc: sharpe_.Sharpe | None  # el de bitcoin en esos mismos días
    reparto: riesgo_.Riesgo
    calmar: calmar_.Calmar | None = None  # None sin un mes o si no ha caído


@dataclass(frozen=True)
class Abanico:
    pasado: list[tuple[date, float]]  # los últimos días, para la línea de antes
    futuro: futuro_.Futuro
    # Desde hoy hasta el último día: (abajo, arriba) de cada uno.
    probable: list[tuple[float, float]]
    casi_seguro: list[tuple[float, float]]


@dataclass(frozen=True)
class Compras:
    timing: timing_.Timing | None  # None sin compras con precios alrededor guardados
    sesgo: sesgo_.Sesgo | None  # None sin el índice de los días de tus movimientos


@dataclass(frozen=True)
class Metido:
    """Lo que compraste y vendiste en un mes."""

    mes: date  # el día 1
    comprado: float
    vendido: float


@dataclass(frozen=True)
class Juntado:
    """La cantidad que has tenido de una cripto, a saltos."""

    coin_id: str
    pasos: list[tuple[datetime, float]]  # desde cuándo tienes cada cantidad
    ahora: float
    hace_un_mes: float


@dataclass(frozen=True)
class LotesPanel:
    lotes: lotes_.Lotes  # el que sale primero, delante
    ganancia: float | None  # vendiéndola entera hoy; None sin lo que costó
    hacienda: float | None  # lo que subiría la cuenta del año; None fuera del euro


@dataclass(frozen=True)
class Banco:
    """Lo de /deposito, con lo que necesita el JS para cambiar el interés."""

    contra: deposito_.Contra
    flujos: list[tuple[float, float]]


@dataclass(frozen=True)
class Meneo:
    """Lo que se mueve en un día normal una que tienes, con el ATR de /atr."""

    coin_id: str
    pct: float
    dinero: float  # eso mismo en lo que vale lo tuyo
    cambio: float | None  # contra el de hace 14 días, en %


@dataclass(frozen=True)
class Podio:
    mejores: list[pelotazo_.Jugada]
    peores: list[pelotazo_.Jugada]  # de la peor a la menos mala


PODIO = 3


def podio(jugadas: list[pelotazo_.Jugada]) -> Podio | None:
    """Hasta tres por cada lado, sin repetir ninguna. None con menos de dos."""
    if len(jugadas) < 2:
        return None
    # Con cinco, tres arriba y dos abajo: que no salga la misma en los dos.
    arriba = min(PODIO, (len(jugadas) + 1) // 2)
    abajo = min(PODIO, len(jugadas) - arriba)
    return Podio(jugadas[:arriba], jugadas[::-1][:abajo])


def vendido(
    todos: list[Movimiento], precios: dict[str, float]
) -> arrepentido_.Arrepentido | None:
    """Lo de /arrepentido con los precios guardados. None sin ventas que contar."""
    hecho = arrepentido_.calcular([m for m in todos if m.tipo == "venta"], precios)
    return hecho if hecho.vendidas else None


@dataclass(frozen=True)
class HuecoFantasma:
    coin_id: str
    invertido: float
    vale: float | None  # None si no tengo su precio guardado


@dataclass(frozen=True)
class FantasmaPanel:
    inicio: datetime
    importe: float
    caja: float
    huecos: list[HuecoFantasma]  # de la que más vale a la que menos
    valor: float | None  # None si falta el precio de alguna
    en_bitcoin: float | None  # todo en bitcoin el primer día
    operaciones: int

    @property
    def cambio(self) -> float | None:
        return None if self.valor is None else (self.valor / self.importe - 1) * 100

    @property
    def cambio_bitcoin(self) -> float | None:
        if self.en_bitcoin is None:
            return None
        return (self.en_bitcoin / self.importe - 1) * 100

    @property
    def contra_bitcoin(self) -> str | None:
        """'gana', 'pierde' o 'igual' contra no hacer nada con bitcoin."""
        if self.valor is None or not self.en_bitcoin or not self.operaciones:
            return None
        diferencia = (self.valor / self.en_bitcoin - 1) * 100
        if abs(diferencia) < fantasma_.EMPATE:
            return "igual"
        return "gana" if diferencia > 0 else "pierde"


def fantasma(
    f: fantasma_.Fantasma | None, precios: dict[str, float]
) -> FantasmaPanel | None:
    """Lo de /fantasma a secas, con los precios guardados. None si no hay."""
    if f is None:
        return None
    huecos = [
        HuecoFantasma(
            c,
            h.invertido,
            h.cantidad * precios[c] if c in precios else None,
        )
        for c, h in f.posiciones.items()
    ]
    huecos.sort(key=lambda h: h.vale if h.vale is not None else -1, reverse=True)
    btc = precios.get(fantasma_.BITCOIN)
    return FantasmaPanel(
        f.inicio,
        f.importe,
        f.caja,
        huecos,
        f.valor(precios),
        f.en_bitcoin(btc) if btc else None,
        f.operaciones,
    )


@dataclass(frozen=True)
class Salirse:
    coin_id: str
    dias: mejoresdias_.MejoresDias
    desde: date


def salirse(coin_id: str, dias: list[tuple[date, float]]) -> Salirse | None:
    """Lo de /mejoresdias con lo guardado. None con menos de un mes."""
    hecho = mejoresdias_.calcular(dias)
    if hecho is None:
        return None
    return Salirse(coin_id, hecho, dias[0][0])


# Con menos semanas, un martes malo decide cómo son los martes.
SEMANAS_DIAS = 4


@dataclass(frozen=True)
class SemanaPanel:
    coin_id: str
    semana: diasemana_.DiasSemana
    finde: finde_.Finde | None = None


def semana(
    coin_id: str, dias: list[tuple[date, float]], hoy: date
) -> SemanaPanel | None:
    """Lo de /diasemana y /finde, con los días enteros. None sin cuatro de cada."""
    enteros = [(dia, p) for dia, p in dias if dia < hoy]
    hecho = diasemana_.calcular(enteros)
    if hecho is None or len(hecho.dias) < 7:
        return None
    if min(d.veces for d in hecho.dias) < SEMANAS_DIAS:
        return None
    return SemanaPanel(coin_id, hecho, finde_.calcular(enteros))


@dataclass(frozen=True)
class Panel:
    moneda: str
    filas: list[Fila]
    vigiladas: list[Vigilada]
    alertas: list[Alerta]
    serie: list[tuple[datetime, float]]
    actualizado: datetime | None
    faltan: list[str] = field(default_factory=list)
    total_antes: float | None = None
    # El último aviso mandado de cada cripto, para los avisos del navegador.
    avisos: dict[str, Aviso] = field(default_factory=dict)
    # El precio de bitcoin en el mismo tramo, para la línea de "todo en bitcoin".
    serie_btc: list[tuple[datetime, float]] = field(default_factory=list)
    calendario: list[Dia] = field(default_factory=list)
    # El índice de miedo y codicia de hoy, para teñir el fondo.
    miedo: Indice | None = None
    tramo: str = TRAMO
    recientes: list[Reciente] = field(default_factory=list)
    orden: str = ORDENES[0]
    fechas: list[Fecha] = field(default_factory=list)
    reparto: list[reparto_.Trozo] = field(default_factory=list)
    record: record_.Record | None = None
    # El de /limite con lo comprado este mes; None si no tienes.
    limite: limite_.Limite | None = None
    # Lo ganado con lo que ya vendiste; None si no has vendido nada que se pueda contar.
    realizada: float | None = None
    # Las de este año; None si no has apuntado ninguna.
    comisiones: comisiones_.Comisiones | None = None
    # Desde cuándo no vendes cada una, para su detalle.
    hodl: dict[str, hodl_.Hodl] = field(default_factory=dict)
    dominio: Dominio | None = None
    # El miedo y codicia de los últimos días, del más viejo al de hoy.
    indices: list[Indice] = field(default_factory=list)
    # El día de tu primera compra; None si no has apuntado ninguna.
    desde: date | None = None
    # Lo que ha marcado tu cartera, de lo más viejo a lo último.
    hitos: list["Hito"] = field(default_factory=list)
    # Lo de /ideal junto al anillo; vacío si no tienes.
    objetivos: list["Objetivo"] = field(default_factory=list)
    # La cifra de /meta; None si no tienes.
    meta: float | None = None
    # Las compras y ventas del tramo de cada una, para su detalle.
    marcas: dict[str, list[Marca]] = field(default_factory=dict)
    # Solo las que han cambiado de precio medio en el tramo.
    pasos_medio: dict[str, list[PasoMedio]] = field(default_factory=dict)
    # Las mismas, todas juntas, para la gráfica de la cartera.
    marcas_cartera: list[Marca] = field(default_factory=list)
    # Lo de /impuestos de este año; None sin ventas o en otra moneda que el euro.
    hacienda: impuestos_.Impuestos | None = None
    # El % al año de /rentabilidad; None con menos de un mes o sin compras con precio.
    al_año: float | None = None
    # Qué mover para volver a /ideal; vacío si ninguna se sale del margen.
    rebalanceo: list[rebalanceo_.Paso] = field(default_factory=list)
    # Para repartir lo próximo que metas, como /aportar; vacío sin /ideal.
    huecos: list["Hueco"] = field(default_factory=list)
    # La peor caída de la cartera en lo guardado, la de /caida cartera.
    caida: caida_.Caida | None = None
    bajo_record: BajoRecord | None = None
    # Lo que valían al llegar las /recompensa de este año; None si no hay.
    recompensas: float | None = None
    # Lo de /herencia por sitios; vacío si no has dicho dónde está ninguna.
    sitios: list[herencia_.Sitio] = field(default_factory=list)
    # Las /tesis que esperan, y (aciertos, juzgadas) de las que ya contestaste.
    tesis: list[tesis_.EnCurso] = field(default_factory=list)
    aciertos: tuple[int, int] = (0, 0)
    # Lo de /prediccion: las que esperan al domingo, la última cerrada y el marcador.
    predicciones: list[prediccion_.EnJuego] = field(default_factory=list)
    ultima_prediccion: prediccion_.Prediccion | None = None
    marcador: prediccion_.Marcador | None = None
    # Lo que valía cada una en el tramo de la gráfica, para la del reparto.
    apilada: list[tuple[datetime, dict[str, float]]] = field(default_factory=list)
    # El Sharpe de la cartera y de bitcoin, y cuánto depende de una sola.
    riesgo: RiesgoPanel | None = None
    # Cuánto se mueve cada una por cada 1 % de bitcoin, para el simulador.
    arrastre: dict[str, float] = field(default_factory=dict)
    # Entre qué cifras puede estar dentro de un mes, como /futuro.
    abanico: Abanico | None = None
    # A qué precio deja de perder cada una, como /equilibrio.
    equilibrio: equilibrio_.Cartera | None = None
    # Cuánto vender de cada una para recuperar lo metido, como /gratis.
    gratis: list[gratis_.Gratis] = field(default_factory=list)
    # La cartera de mentira de /fantasma; None si no la has empezado.
    fantasma: FantasmaPanel | None = None
    # Lo que cuesta perderse los mejores días de bitcoin, como /mejoresdias.
    salirse: Salirse | None = None
    # Lo que queda de cada compra y lo que pasaría vendiendo cada una hoy.
    lotes: list[LotesPanel] = field(default_factory=list)
    # Si compras más barato que la media y con qué humor, como /timing y /sesgo.
    compras: Compras | None = None
    # Con qué ánimo compras y vendes, como /emociones; None si no lo apuntas.
    emociones: emocion_.Emociones | None = None
    # A qué hora de cada día suele estar más barata la primera que vigilas.
    mapa_horas: horas_.Mapa | None = None
    mapa_de: str = ""
    # Lo que hace de media cada día de la semana esa misma, como /diasemana.
    semana: SemanaPanel | None = None
    # Lo vigilado y lo tuyo en base 100, de la que mejor va a la que peor.
    comparadas: list[tuple[str, list[tuple[datetime, float]]]] = field(
        default_factory=list
    )
    # El stop a dos veces lo que se mueve al día, de cada una que tienes.
    stops_atr: dict[str, float] = field(default_factory=dict)
    # Lo que se mueve en un día normal cada una que tienes, como /atr.
    meneos: list[Meneo] = field(default_factory=list)
    # Las mejores y las peores compras, como /pelotazo; None con menos de dos.
    podio: Podio | None = None
    # Lo que valdría hoy lo que vendiste, como /arrepentido; None sin ventas con precio.
    vendido: arrepentido_.Arrepentido | None = None
    niveles: dict[str, Niveles] = field(default_factory=dict)
    volumenes: dict[str, Volumenes] = field(default_factory=dict)
    # El RSI de cada día de las que tienes, para su detalle.
    rsi_cartera: dict[str, list[tuple[date, float]]] = field(default_factory=dict)
    # Las medias de 7 y 30 días de cada una, para dibujarlas en su detalle.
    medias: dict[str, list["Media"]] = field(default_factory=dict)
    correlacion: correlacion_.Matriz | None = None
    # El tramo de antes, para verlo en gris detrás de este; vacío sin datos.
    anterior: list[tuple[datetime, float]] = field(default_factory=list)
    # Lo que compras y vendes cada mes; vacío con uno solo.
    metido: list[Metido] = field(default_factory=list)
    # Cuánta cripto has ido teniendo de cada una, sin el precio de por medio.
    juntado: list[Juntado] = field(default_factory=list)
    # Las que vigilas y no tienes, para abrir también su gráfica.
    sin_tener: dict[str, Fila] = field(default_factory=dict)
    # Cuántos movimientos hay en total, para el botón que los abre todos.
    movimientos: int = 0
    orden_vigilo: str = ORDENES_VIGILO[0]
    # La cartera contra un depósito al 3 %; None sin compras con precio.
    banco: Banco | None = None
    # Y contra haberlo metido todo en bitcoin, como /vsbtc.
    contra_btc: vsbtc_.Contra | None = None
    # Y contra lo que han subido los precios en España, como /inflacion.
    inflacion: inflacion_.Inflacion | None = None
    # Cuánto meter en cada compra, como /kelly; None con menos de cinco ventas.
    kelly: kelly_.Kelly | None = None
    # Tu año, como /anual tarjeta: en diciembre el de ahora y en enero el pasado.
    anual: TarjetaAnual | None = None
    # Lo que valía lo que tenías hace un año; None sin precios o sin cartera entonces.
    hace_un_año: Entonces | None = None
    # Si alguna no tiene movimientos con fecha: entonces cuento lo que tienes hoy.
    hace_un_año_supuesto: bool = False
    # Qué vender en pérdidas para pagar menos, como /compensar; None si no hay nada.
    ahorrar: compensar_.Compensacion | None = None
    # Si hay guardado más de lo que enseña el tramo de 90 días, para ofrecer el año.
    hay_largo: bool = False
    # Lo que apuntaste cada día, para verlo al tocarlo en el calendario.
    por_dia: dict[date, list[Movimiento]] = field(default_factory=dict)

    @property
    def total(self) -> float | None:
        return sum(f.valor for f in self.filas) if self.filas else None

    @property
    def invertido(self) -> float | None:
        if not self.filas or any(f.invertido is None for f in self.filas):
            return None
        return sum(f.invertido for f in self.filas)

    @property
    def ganancia(self) -> float | None:
        if self.total is None or self.invertido is None:
            return None
        return self.total - self.invertido

    @property
    def porcentaje(self) -> float | None:
        if not self.invertido or self.ganancia is None:
            return None
        return self.ganancia / self.invertido * 100

    @property
    def cambio_24h(self) -> float | None:
        return cambio(self.total, self.total_antes)

    @property
    def dinero_24h(self) -> float | None:
        if self.total is None or self.total_antes is None:
            return None
        return self.total - self.total_antes


def cambio(ahora: float | None, antes: float | None) -> float | None:
    if ahora is None or not antes:
        return None
    return (ahora / antes - 1) * 100


# Por debajo de esto el día está quieto y el fondo se queda como siempre; a partir
# del tope ya no se tiñe más, que un -15 % no necesita más rojo que un -6 %.
DIA_QUIETO = 0.3
DIA_TOPE = 6.0


def tinte_dia(cambio_24h: float | None) -> tuple[str, int] | None:
    """Hacia dónde va hoy la cartera y con qué fuerza, de 0 a 100."""
    if cambio_24h is None or abs(cambio_24h) < DIA_QUIETO:
        return None
    fuerza = min(abs(cambio_24h), DIA_TOPE) / DIA_TOPE * 100
    return ("sube" if cambio_24h > 0 else "baja", round(fuerza))


def siguiente_aviso(
    watch: Watch, referencia: str | None, precio: float | None
) -> tuple[float | None, float | None]:
    # Con un mínimo o un máximo fijos ya lo dice la regla: repetirlo sobra.
    if precio is None or (watch.percent is None and watch.step is None):
        return None, None
    return proximo.objetivos(watch, referencia, precio)


def record(
    serie: list[tuple[datetime, float]], total: float | None, ahora: datetime
) -> record_.Record | None:
    """Lo máximo que ha valido la cartera, contando lo que vale en este momento."""
    # Lo último guardado puede ir un ciclo por detrás del total de arriba.
    if total is not None:
        serie = [*serie, (ahora, total)]
    return record_.calcular(serie)


# Menos que esto es lo que baila en un día cualquiera: no merece una línea.
CAIDA_MINIMA = -3.0


def caida(
    serie: list[tuple[datetime, float]], total: float | None, ahora: datetime
) -> caida_.Caida | None:
    """Con la misma serie que el récord, y también contando lo de este momento."""
    if total is not None:
        serie = [*serie, (ahora, total)]
    c = caida_.calcular(serie)
    return c if c is not None and c.peor <= CAIDA_MINIMA else None


def bajo_record(
    serie: list[tuple[datetime, float]],
    total: float | None,
    ahora: datetime,
    n: int = PUNTOS_GRAFICA,
) -> BajoRecord | None:
    """Con la serie del récord. None si nunca ha bajado más que CAIDA_MINIMA."""
    if total is not None:
        serie = [*serie, (ahora, total)]
    serie = [(c, v) for c, v in serie if v > 0]
    if len(serie) < 2:
        return None
    techo, ultimo, todos = 0.0, serie[0][0], []
    for cuando, valor in serie:
        if valor >= techo:
            techo, ultimo = valor, cuando
        todos.append((cuando, (valor / techo - 1) * 100))
    cuando_peor, peor = min(todos, key=lambda p: p[1])
    if peor > CAIDA_MINIMA:
        return None
    return BajoRecord(_lo_mas_hondo(todos, n), peor, cuando_peor, ultimo)


def _lo_mas_hondo(
    puntos: list[tuple[datetime, float]], n: int
) -> list[tuple[datetime, float]]:
    """Como mucho n. De cada trozo, el más hondo: muestreando a saltos se
    perdería el peor momento, que es justo lo que se mira."""
    if len(puntos) <= n:
        return puntos
    paso = len(puntos) / (n - 1)
    trozos = [puntos[round(i * paso) : round((i + 1) * paso)] for i in range(n - 1)]
    return [min(t, key=lambda p: p[1]) for t in trozos if t] + [puntos[-1]]


def fiesta(
    r: record_.Record | None, total: float | None, meta: float | None, hoy: date
) -> str | None:
    """Qué celebrar, como una clave que el navegador recuerda para no repetirlo.

    El récord, una vez al día: subiendo, batiría uno nuevo en cada refresco."""
    if meta and total is not None and total >= meta:
        return f"meta-{meta:g}"
    if r is not None and total is not None and r.en_record:
        return f"record-{hoy.isoformat()}"
    return None


# Segundos de vuelta por cada una: así va igual de rápida con tres que con diez.
SEGUNDOS_CINTA = 5
# Con menos, un tramo no llena una pantalla ancha y se ve el hueco al dar la vuelta.
HUECOS_CINTA = 8


def cinta(vigiladas: list[Vigilada]) -> list[Vigilada]:
    """Las que salen en la cinta de arriba: las que tienen precio, si hay dos."""
    con = [v for v in vigiladas if v.precio is not None]
    # Una sola dando vueltas no aporta nada que no diga ya su fila.
    return con if len(con) >= 2 else []


def vueltas_cinta(n: int) -> int:
    """Las veces que va cada una en un tramo de la cinta."""
    return max(1, math.ceil(HUECOS_CINTA / n)) if n else 0


def extremos_24h(vigiladas: list[Vigilada]) -> tuple[str | None, str | None]:
    """(la que más sube, la que más baja) en 24 h, para marcarlas en el panel."""
    con = [v for v in vigiladas if v.cambio_24h is not None]
    # Con una sola no hay nada que comparar.
    if len(con) < 2:
        return None, None
    alta = max(con, key=lambda v: v.cambio_24h)
    baja = min(con, key=lambda v: v.cambio_24h)
    # Si todas suben, la que menos sube no "baja": no la marco.
    return (
        alta.coin_id if alta.cambio_24h > 0 else None,
        baja.coin_id if baja.cambio_24h < 0 else None,
    )


# A menos de esto, como si estuviera en él: el precio de ahora lo rompe y lo
# deja cada pocos minutos.
MAXIMO_CERCA = 0.5
# Con menos, «el máximo» sería el de anteayer.
MAXIMO_DIAS = 7


def maximo(serie: list[tuple[datetime, float]], precio: float | None) -> Maximo | None:
    """Lo lejos que está del más alto de lo guardado (lo de /supertrend, 90 días)."""
    if precio is None or not serie:
        return None
    dias = round((serie[-1][0] - serie[0][0]).total_seconds() / 86400)
    if dias < MAXIMO_DIAS:
        return None
    # Si lo tocó varias veces, la última.
    cuando, alto = max(reversed(serie), key=lambda x: x[1])
    if precio >= alto:
        cuando, alto = serie[-1][0], precio
    return Maximo(alto, cuando, dias, max(0.0, (1 - precio / alto) * 100))


# Desde el doble, como las barras naranjas del detalle. El aviso al móvil espera
# al triple: aquí no molesta.
VOLUMEN_PICO = 2.0
VOLUMEN_HORAS = volumen_.HORAS


def pico_volumen(
    serie: list[tuple[datetime, float]], ahora: datetime
) -> PicoVolumen | None:
    """Si lo negociado en 24 h pasa del doble de lo normal. None si no, o sin una
    semana de volumen guardado."""
    normal = volumen_.normal(serie, ahora)
    vivos = [v for _, v in serie if v > 0]
    if not normal or not vivos or vivos[-1] / normal < VOLUMEN_PICO:
        return None
    return PicoVolumen(vivos[-1], normal)


def rango_dia(linea: list[float], precio: float | None) -> RangoDia | None:
    """Entre qué precios se ha movido en 24 h y dónde está ahora."""
    if precio is None or len(linea) < 2:
        return None
    minimo = min(*linea, precio)
    maximo = max(*linea, precio)
    # Sin moverse nada, la barra no diría nada.
    if maximo - minimo <= maximo * 1e-6:
        return None
    return RangoDia(minimo, maximo, (precio - minimo) / (maximo - minimo))


def realizada(movimientos: list[Movimiento]) -> float | None:
    ventas = [m for m in movimientos if m.tipo == "venta"]
    g = ganancias_.calcular(ventas)
    # Sin ninguna venta con lo que costó, un 0 € engañaría: no es que no ganaras.
    return g.total if g.por_cripto else None


def al_año(
    movimientos: list[Movimiento], precios: dict[str, float], ahora: datetime
) -> float | None:
    r = rentabilidad_.calcular(movimientos, precios, ahora)
    return None if r is None else r.anual


def banco(
    movimientos: list[Movimiento], precios: dict[str, float], ahora: datetime
) -> Banco | None:
    contra = deposito_.calcular(movimientos, precios, ahora, deposito_.TIPO)
    if contra is None:
        return None
    dentro, _ = rentabilidad_.contables(movimientos)
    return Banco(contra, deposito_.flujos(dentro, ahora))


def contra_btc(
    movimientos: list[Movimiento],
    serie_btc: list[tuple[datetime, float]],
    precios: dict[str, float],
) -> vsbtc_.Contra | None:
    """Lo de /vsbtc. None si solo has comprado bitcoin: sería compararlo consigo."""
    if all(m.coin_id == vsbtc_.BITCOIN for m in movimientos):
        return None
    contra = vsbtc_.calcular(movimientos, serie_btc, precios)
    # Vendido todo por más de lo que pusiste, no queda nada que comparar.
    return contra if contra and contra.ventaja is not None else None


def comisiones(
    movimientos: list[Movimiento], año: int
) -> comisiones_.Comisiones | None:
    c = comisiones_.calcular(movimientos, año)
    return c if c.con else None


def recompensas(movimientos: list[Movimiento], año: int) -> float | None:
    # Las apuntadas sin valor no suman: un 0 € diría que no te llegó nada.
    total = impuestos_.recompensas_de(movimientos, año)
    return total or None


def hacienda(
    movimientos: list[Movimiento], año: int, moneda: str
) -> impuestos_.Impuestos | None:
    # Los tramos son en euros: con dólares la cuota saldría mal.
    if moneda != "eur":
        return None
    i = impuestos_.calcular(movimientos, año)
    # Si ninguna venta se puede contar, un 0 € parecería que no ganaste nada.
    return i if i.ventas > i.sin_datos else None


def ahorrar(
    movimientos: list[Movimiento],
    posiciones: list[Posicion],
    precios: dict[str, float],
    año: int,
    moneda: str,
) -> compensar_.Compensacion | None:
    """Lo de /compensar. Solo si hay algo que vender: para decir que no, ya está él."""
    if moneda != "eur":
        return None
    c = compensar_.calcular(
        impuestos_.calcular(movimientos, año),
        fifo_.lotes(movimientos, tuple(posiciones)),
        precios,
    )
    return c if c.ventas else None


# Se apunta una foto al día: con más de un día y medio, el bot no la está guardando.
VIDA_DOMINIO = timedelta(hours=36)


def dominio(fotos: list[dominancia_.Foto], ahora: datetime) -> Dominio | None:
    if not fotos or ahora - fotos[-1].cuando > VIDA_DOMINIO:
        return None
    ultima = fotos[-1]
    antes = dominancia_.hace(fotos[:-1], ultima.cuando, 1)
    largo = None
    for dias in dominancia_.TRAMOS:
        de_entonces = dominancia_.hace(fotos[:-1], ultima.cuando, dias)
        if dias >= 7 and de_entonces is not None:
            largo = (dias, ultima.bitcoin - de_entonces.bitcoin)
    return Dominio(
        ultima.bitcoin,
        None if antes is None else ultima.bitcoin - antes.bitcoin,
        [(f.cuando, f.bitcoin) for f in fotos],
        largo,
    )


def desde(movimientos: list[Movimiento]) -> date | None:
    compra = primera_.buscar(movimientos)
    return None if compra is None else compra.cuando.astimezone().date()


@dataclass(frozen=True)
class Hito:
    cuando: datetime
    que: str  # primera, grande, venta, recompensa, nueva, numero o record
    coin_id: str | None = None
    dinero: float | None = None
    cambio: float | None = None  # lo que ha hecho el precio desde esa compra
    numero: int = 0


# Las compras redondas que se celebran.
REDONDAS = (10, 25, 50, 100, 250, 500, 1000)
# De la que nunca sobra a la primera que se cae si no caben todos.
IMPORTAN = ("primera", "record", "grande", "venta", "recompensa", "numero", "nueva")
HITOS = 8


def hitos(
    movimientos: list[Movimiento],
    precios: dict[str, float],
    mejor: record_.Record | None,
) -> list[Hito]:
    """Lo que ha marcado tu cartera, de lo más viejo a lo último. Vacío con menos
    de tres: eso aún no es una historia."""
    lista = en_orden(movimientos)
    compras = [m for m in lista if m.tipo == "compra"]
    que: dict[int, tuple[str, int]] = {}

    def apunta(m: Movimiento | None, nombre: str, numero: int = 0) -> None:
        # Cada movimiento sale una vez, con lo más importante que fue.
        if m is not None and m.id not in que:
            que[m.id] = (nombre, numero)

    apunta(primera_.buscar(lista), "primera")
    con_coste = [m for m in compras if m.coste]
    if len(con_coste) > 1:
        apunta(max(con_coste, key=lambda m: m.coste), "grande")
    for tipo in ("venta", "recompensa"):
        apunta(next((m for m in lista if m.tipo == tipo), None), tipo)
    for n in REDONDAS:
        if len(compras) >= n:
            apunta(compras[n - 1], "numero", n)
    vistas = set()
    for m in compras:
        if m.coin_id not in vistas:
            vistas.add(m.coin_id)
            apunta(m, "nueva")

    salen = []
    for m in lista:
        if m.id not in que:
            continue
        nombre, numero = que[m.id]
        cada = m.coste / m.cantidad if m.coste and m.cantidad else None
        sube = cambio(precios.get(m.coin_id), cada) if m.tipo == "compra" else None
        salen.append(Hito(m.cuando, nombre, m.coin_id, m.coste, sube, numero))
    # Sin compras apuntadas, el récord solo no cuenta nada.
    if mejor is not None and salen:
        salen.append(Hito(mejor.cuando, "record", None, mejor.maximo))
    if len(salen) < 3:
        return []
    salen.sort(key=lambda h: IMPORTAN.index(h.que))
    return sorted(salen[:HITOS], key=lambda h: h.cuando)


def hodl(
    posiciones: list[Posicion], movimientos: list[Movimiento], hoy: date
) -> dict[str, hodl_.Hodl]:
    lista, _ = hodl_.calcular(posiciones, movimientos, hoy)
    return {h.coin_id: h for h in lista}


def busca(coin_id: str) -> str:
    """Lo que encuentra el buscador del panel: el nombre y el símbolo."""
    simbolo = (de_id(coin_id) or "").lower()
    return f"{coin_id.replace('-', ' ')} {simbolo}".strip()


def muestrear(valores: list, n: int) -> list:
    """Como mucho n, repartidos, y siempre con el último: es el de ahora."""
    if len(valores) <= n:
        return list(valores)
    paso = (len(valores) - 1) / (n - 1)
    return [valores[round(i * paso)] for i in range(n)]


def filas_cartera(
    posiciones: list[Posicion],
    precios: dict[str, float],
    antes: dict[str, float],
    lineas: dict[str, list[float]],
    largas: dict[str, list[float]] | None = None,
    velas: dict[str, list[Vela]] | None = None,
) -> tuple[list[Fila], list[str]]:
    """Las de la cartera, de la que más vale a la que menos, y las sin precio."""
    con_precio = [p for p in posiciones if precios.get(p.coin_id) is not None]
    faltan = [p.coin_id for p in posiciones if precios.get(p.coin_id) is None]
    total = sum(p.cantidad * precios[p.coin_id] for p in con_precio)

    filas = [
        Fila(
            p.coin_id,
            p.cantidad,
            precios[p.coin_id],
            p.cantidad * precios[p.coin_id],
            p.invertido,
            cambio(precios[p.coin_id], antes.get(p.coin_id)),
            p.cantidad * precios[p.coin_id] / total * 100 if total else 0.0,
            muestrear(lineas.get(p.coin_id, []), PUNTOS_MINI),
            muestrear((largas or {}).get(p.coin_id, []), PUNTOS_GRAFICA),
            (velas or {}).get(p.coin_id, []),
        )
        for p in con_precio
    ]
    return sorted(filas, key=lambda f: f.valor, reverse=True), faltan


# Los que caben en barras sin montarse las cifras.
MESES_METIDO = 12


def metido_por_mes(movimientos: list[Movimiento], hoy: date) -> list[Metido]:
    """Del más viejo a este, con los meses en blanco, que son los que cuentan si
    eres constante. Vacío con un solo mes: no hay con qué compararlo."""
    por_mes: dict[date, list[float]] = {}
    for m in movimientos:
        # Las recompensas no las has puesto tú.
        if m.tipo not in ("compra", "venta") or not m.coste:
            continue
        suma = por_mes.setdefault(
            m.cuando.astimezone().date().replace(day=1), [0.0, 0.0]
        )
        suma[m.tipo == "venta"] += m.coste
    if not por_mes:
        return []
    mes, lista = hoy.replace(day=1), []
    while mes >= min(por_mes) and len(lista) < MESES_METIDO:
        lista.append(Metido(mes, *por_mes.get(mes, (0.0, 0.0))))
        mes = (mes - timedelta(days=1)).replace(day=1)
    # Si hace más de un año que no tocas nada, serían todo huecos.
    if len(lista) < 2 or not any(m.comprado or m.vendido for m in lista):
        return []
    return lista[::-1]


# Las que caben en la tarjeta sin que sea una lista sin fin.
JUNTADAS = 6


def juntado(
    filas: list[Fila], movimientos: list[Movimiento], ahora: datetime
) -> list[Juntado]:
    """En el orden de la cartera. Con un solo movimiento no hay nada que ver."""
    mes = ahora - timedelta(days=30)
    lista = []
    for f in filas:
        suyos = en_orden([m for m in movimientos if m.coin_id == f.coin_id])
        if len(suyos) < 2:
            continue
        # Lo que tenías antes del primero: lo del .env, o nada.
        pasos = [(suyos[0].cuando, _tenias(suyos[0]))]
        for m in suyos:
            suma = m.tipo in ("compra", "recompensa")
            pasos.append((m.cuando, _tenias(m) + (m.cantidad if suma else -m.cantidad)))
        # Por si lo cambiaste a mano en el .env después del último.
        pasos.append((ahora, f.cantidad))
        antes = [q for t, q in pasos if t <= mes]
        lista.append(
            Juntado(f.coin_id, pasos, f.cantidad, antes[-1] if antes else pasos[0][1])
        )
    return lista[:JUNTADAS]


def _tenias(m: Movimiento) -> float:
    return m.antes.cantidad if m.antes else 0.0


def filas_vigiladas(
    ids: list[str],
    precios: dict[str, float],
    antes: dict[str, float],
    series: dict[str, list[tuple[datetime, float]]],
    horas: float,
) -> dict[str, Fila]:
    """Las que vigilas y no tienes, para su detalle: sin cantidad ni coste."""
    return {
        c: Fila(
            c,
            0.0,
            precios[c],
            0.0,
            None,
            cambio(precios[c], antes.get(c)),
            0.0,
            larga=muestrear([p for _, p in series.get(c, [])], PUNTOS_GRAFICA),
            velas=velas_detalle(series.get(c, []), horas),
        )
        for c in ids
        if c in precios
    }


def aportes(filas: list[Fila]) -> list[Aporte]:
    """Lo que gana o pierde cada una, de la que más gana a la que más pierde."""
    con = [f for f in filas if f.ganancia is not None]
    # Me quedo con las que más mueven, ganen o pierdan.
    con = sorted(con, key=lambda f: abs(f.ganancia), reverse=True)[:APORTES]
    tope = max((abs(f.ganancia) for f in con), default=0)
    # Con una sola, la barra diría lo mismo que el total.
    if len(con) < 2 or not tope:
        return []
    lista = [Aporte(f.coin_id, f.ganancia, abs(f.ganancia) / tope) for f in con]
    return sorted(lista, key=lambda a: a.ganancia, reverse=True)


def escala_grafica(
    valores: list[float], btc: list[float], metido: float | None
) -> tuple[float, float]:
    """Una sola escala para todo lo que va en la gráfica de la cartera.

    Lo metido entra aunque quede lejos: el hueco hasta ahí es lo que ganas."""
    todos = valores + btc + ([metido] if metido else [])
    return min(todos), max(todos)


# Con menos días, el histograma es un puñado de barras sueltas.
MIN_HISTOGRAMA = 20
# Más allá, todo junto en la barra del borde: un -25 % no merece diez barras vacías.
TOPE_HISTOGRAMA = 10


def _corte(cambio: float) -> int:
    """La barra de un %, con lo de fuera del tope en la del borde."""
    return math.floor(max(-TOPE_HISTOGRAMA, min(TOPE_HISTOGRAMA - 0.001, cambio)))


@dataclass(frozen=True)
class Histograma:
    desde: int  # el % de la primera barra; cada una es de 1 punto
    barras: list[int]  # cuántos días caen en cada una
    hoy: float | None
    dias: int
    mediana: float  # la mitad de los días se mueve menos que esto, arriba o abajo
    menos_que_hoy: float | None  # el % de días que se movieron menos que hoy

    def barra(self, cambio: float) -> int:
        """En qué barra cae un %."""
        return min(max(_corte(cambio) - self.desde, 0), len(self.barras) - 1)


def histograma(dias: list[Dia], hoy: float | None) -> Histograma | None:
    """Cuántos días se ha movido la cartera cada %. None con pocos días."""
    cambios = [d.cambio for d in dias if d.cambio is not None]
    if len(cambios) < MIN_HISTOGRAMA:
        return None

    # De la barra del más bajo a la del más alto, y que entre la de hoy.
    extremos = [*cambios, *([hoy] if hoy is not None else [])]
    desde = _corte(min(extremos))
    barras = [0] * (_corte(max(extremos)) - desde + 1)
    for c in cambios:
        barras[_corte(c) - desde] += 1
    sueltos = sorted(abs(c) for c in cambios)
    mitad = len(sueltos) // 2
    mediana = (
        sueltos[mitad]
        if len(sueltos) % 2
        else (sueltos[mitad - 1] + sueltos[mitad]) / 2
    )
    menos = None
    if hoy is not None:
        menos = sum(abs(c) < abs(hoy) for c in cambios) / len(cambios) * 100
    return Histograma(desde, barras, hoy, len(cambios), mediana, menos)


# Las de la cuadrícula: un mes de cierres, como /correlacion a secas.
DIAS_CORRELACION = 30
# Con dos, la cuadrícula sería una sola casilla: para eso ya está /correlacion.
MIN_CORRELACION = 3


def correlaciones(
    cierres: list[tuple[date, str, float]], ids: list[str]
) -> correlacion_.Matriz | None:
    """Todas contra todas, con las que tienen días bastantes. None si no llegan
    a MIN_CORRELACION o no hay ninguna pareja que medir."""
    series: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        series.setdefault(coin_id, []).append((dia, precio))
    con_dias = [c for c in ids if len(series.get(c, [])) > correlacion_.MINIMO]
    if len(con_dias) < MIN_CORRELACION:
        return None
    m = correlacion_.matriz({c: series[c] for c in con_dias})
    return m if m.con_valor else None


def _peor_forma(areas: list[float], lado: float) -> float:
    """Lo alargada que queda la pieza más alargada de una tira."""
    s = sum(areas)
    return max(max(lado * lado * a / (s * s), s * s / (lado * lado * a)) for a in areas)


def _colocar(areas: list[float], ancho: float, alto: float) -> list[tuple]:
    """El squarified de toda la vida: tiras por el lado corto, y se cierra una
    tira cuando la siguiente pieza la deja más alargada. Áreas de mayor a menor."""
    salen: list[tuple] = []
    x = y = 0.0
    quedan = list(areas)
    while quedan:
        lado = min(ancho, alto)
        tira = [quedan.pop(0)]
        while quedan and _peor_forma([*tira, quedan[0]], lado) <= _peor_forma(
            tira, lado
        ):
            tira.append(quedan.pop(0))
        grueso = sum(tira) / lado
        avance = 0.0
        for a in tira:
            largo = a / grueso
            if ancho >= alto:
                salen.append((x, y + avance, grueso, largo))
            else:
                salen.append((x + avance, y, largo, grueso))
            avance += largo
        if ancho >= alto:
            x, ancho = x + grueso, ancho - grueso
        else:
            y, alto = y + grueso, alto - grueso
    return salen


def mosaico(filas: list[Fila]) -> list[Pieza]:
    """Lo que tienes en un mosaico: cada una ocupa lo que pesa. Vacío con menos
    de dos, que una sola sería un cuadro entero."""
    con = sorted((f for f in filas if f.valor > 0), key=lambda f: f.valor, reverse=True)
    if len(con) < 2:
        return []
    trozos = [(f.coin_id, f.valor, f.cambio_24h, f.porcentaje) for f in con[:PIEZAS]]
    resto = con[PIEZAS:]
    # Con una sola de sobra, mejor ella con su nombre que un «Otras» de una.
    if len(resto) == 1:
        f = resto[0]
        trozos.append((f.coin_id, f.valor, f.cambio_24h, f.porcentaje))
    elif resto:
        valor = sum(f.valor for f in resto)
        cambios = [f.cambio_24h for f in resto]
        # Lo de ayer de cada una, para sacar el % de todas juntas.
        junto = None
        if None not in cambios:
            ayer = sum(
                f.valor / (1 + c / 100) for f, c in zip(resto, cambios, strict=True)
            )
            junto = (valor / ayer - 1) * 100
        costes = [f.invertido for f in resto]
        gana = cambio(valor, sum(costes)) if all(costes) else None
        trozos.append((reparto_.OTRAS, valor, junto, gana))
    trozos.sort(key=lambda t: t[1], reverse=True)

    total = sum(t[1] for t in trozos)
    alto = 100.0
    ancho = alto * MOSAICO_RATIO
    areas = [t[1] / total * ancho * alto for t in trozos]
    return [
        Pieza(
            coin_id,
            valor,
            valor / total * 100,
            cambio_,
            x / ancho * 100,
            y / alto * 100,
            w / ancho * 100,
            h / alto * 100,
            gana,
        )
        for (coin_id, valor, cambio_, gana), (x, y, w, h) in zip(
            trozos, _colocar(areas, ancho, alto), strict=True
        )
    ]


def marcas(
    movimientos: list[Movimiento],
    tramos: dict[str, tuple[datetime, datetime]],
) -> dict[str, list[Marca]]:
    """tramos es el primer y el último precio guardado de cada una."""
    salen: dict[str, list[Marca]] = {}
    for m in movimientos:
        if m.coin_id not in tramos or not m.coste or not m.cantidad:
            continue
        desde, hasta = tramos[m.coin_id]
        # Las de antes del tramo no caben, y con un solo precio no hay eje.
        if hasta <= desde or not desde <= m.cuando <= hasta:
            continue
        x = (m.cuando - desde) / (hasta - desde)
        marca = Marca(m.tipo, m.cantidad, m.coste / m.cantidad, m.cuando, x, m.coin_id)
        salen.setdefault(m.coin_id, []).append(marca)
    return salen


def pasos_medio(
    movimientos: list[Movimiento],
    tramos: dict[str, tuple[datetime, datetime]],
    ahora: dict[str, float | None],
) -> dict[str, list[PasoMedio]]:
    """Cómo ha ido tu precio medio en el tramo. ahora es el de hoy de cada una.

    Las que no han cambiado no salen: para esas basta una raya."""
    suyos: dict[str, list[Movimiento]] = {}
    for m in en_orden(movimientos):
        suyos.setdefault(m.coin_id, []).append(m)
    salen = {}
    for coin_id, lista in suyos.items():
        if coin_id not in tramos or not ahora.get(coin_id):
            continue
        desde, hasta = tramos[coin_id]
        if hasta <= desde:
            continue
        dentro = [m for m in lista if desde < m.cuando <= hasta]
        # Cada movimiento guarda cómo estabas antes: eso vale hasta que llega él.
        cortes = [((m.cuando - desde) / (hasta - desde), m.antes) for m in dentro]
        # Lo apuntado después del último precio guardado ya cuenta para hoy.
        ratos = [(x, precio_medio(antes)) for x, antes in cortes]
        ratos.append((1.0, ahora[coin_id]))
        pasos: list[PasoMedio] = []
        x = 0.0
        for fin, medio in ratos:
            # Vender no cambia el medio: se alarga el escalón que había.
            if (
                pasos
                and medio
                and pasos[-1].hasta == x
                and math.isclose(pasos[-1].medio, medio, rel_tol=1e-6)
            ):
                pasos[-1] = PasoMedio(pasos[-1].desde, fin, medio)
            elif medio and fin > x:
                pasos.append(PasoMedio(x, fin, medio))
            x = fin
        if len(pasos) > 1 or (pasos and pasos[0].desde > 0):
            salen[coin_id] = pasos
    return salen


def marcas_cartera(
    movimientos: list[Movimiento], serie: list[tuple[datetime, float]]
) -> list[Marca]:
    """Las de todas, sobre la gráfica de la cartera."""
    if len(serie) < 2:
        return []
    tramo = (serie[0][0], serie[-1][0])
    todas = marcas(movimientos, {m.coin_id: tramo for m in movimientos})
    return sorted(
        (m for lista in todas.values() for m in lista), key=lambda m: m.cuando
    )


@dataclass(frozen=True)
class Raya:
    """Una /alerta o un /stop sobre la gráfica del detalle."""

    objetivo: float
    stop: bool
    nota: str | None
    altura: float  # de 0 arriba a 1 abajo
    zona: str  # "dentro", "arriba" o "abajo"
    atr: bool = False  # el stop que sugiere /atr, que no has puesto tú
    nivel: str = ""  # "soporte", "resistencia" o "pivote": tampoco son tuyos


def rayas(
    alertas: list[Alerta], coin_id: str, escala: tuple[float, float]
) -> list[Raya]:
    """Las alertas de esa cripto. De las que se salen del tramo, solo la más cercana
    por cada lado: pegadas al borde, varias se pisarían."""
    dentro, fuera = [], {}
    for a in alertas:
        if a.coin_id != coin_id:
            continue
        donde = posicion_medio(list(escala), a.objetivo)
        if donde is None:
            continue
        es_stop = stop_.es_stop(a.nota)
        # La nota del stop es solo "Stop: -15%...": la raya ya lo dice.
        raya = Raya(a.objetivo, es_stop, None if es_stop else a.nota, *donde)
        if raya.zona == "dentro":
            dentro.append(raya)
            continue
        borde = escala[1] if raya.zona == "arriba" else escala[0]
        otra = fuera.get(raya.zona)
        if otra is None or abs(raya.objetivo - borde) < abs(otra.objetivo - borde):
            fuera[raya.zona] = raya
    return sorted([*dentro, *fuera.values()], key=lambda r: r.altura)


# El de en medio de /atr: con 1,5 salta en un día movido normal.
VECES_ATR = atr_.VECES[1]


def stop_atr(serie: list[tuple[datetime, float]]) -> float | None:
    """Donde pondría /atr el stop, redondeado como allí. None sin días bastantes."""
    medida = atr_.calcular(estocastico.velas(serie))
    if medida is None or medida.stop(VECES_ATR) <= 0:
        return None
    return float(f"{medida.stop(VECES_ATR):.4g}")


def meneos(
    series: dict[str, list[tuple[datetime, float]]], filas: list[Fila]
) -> list[Meneo]:
    """De la que más se mueve a la que menos. Sin días bastantes, no sale."""
    lista = []
    for f in filas:
        medida = atr_.calcular(estocastico.velas(series.get(f.coin_id, [])))
        if medida is None or not medida.ahora:
            continue
        lista.append(
            Meneo(
                f.coin_id,
                medida.porcentaje,
                f.valor * medida.porcentaje / 100,
                medida.cambio,
            )
        )
    return sorted(lista, key=lambda m: -m.pct)


def raya_atr(stop: float | None, escala: tuple[float, float]) -> Raya | None:
    donde = posicion_medio(list(escala), stop)
    if donde is None:
        return None
    return Raya(stop, False, None, *donde, atr=True)


def niveles(serie: list[tuple[datetime, float]], hoy: date) -> Niveles | None:
    """Con la serie de 90 días de /soporte, que ya trae el ayer de /pivotes."""
    if not serie:
        return None
    s = soporte.calcular(serie)
    p = pivotes.calcular(estocastico.velas(serie), serie[-1][1], hoy)
    n = Niveles(
        s.soportes[0].precio if s and s.soportes else None,
        s.resistencias[0].precio if s and s.resistencias else None,
        p.p if p else None,
    )
    return n if any((n.soporte, n.resistencia, n.pivote)) else None


def rayas_niveles(n: Niveles | None, escala: tuple[float, float]) -> list[Raya]:
    """Solo los que caen dentro: pegados al borde se pisarían con las alertas.
    El pivote, el último: cambia cada día y es el primero que sobra."""
    if n is None:
        return []
    lista = []
    for nivel, precio in (
        ("resistencia", n.resistencia),
        ("soporte", n.soporte),
        ("pivote", n.pivote),
    ):
        donde = posicion_medio(list(escala), precio)
        if donde and donde[1] == "dentro":
            lista.append(Raya(precio, False, None, *donde, nivel=nivel))
    return lista


BARRAS_VOLUMEN = 40


def volumenes(
    serie: list[tuple[datetime, float]],
    desde: datetime,
    hasta: datetime,
    n: int = BARRAS_VOLUMEN,
) -> Volumenes | None:
    """Por trozos de tiempo, para que casen con la gráfica de encima. None si
    no hay volumen guardado en al menos dos trozos."""
    serie = [(c, v) for c, v in serie if v > 0 and desde <= c <= hasta]
    total = (hasta - desde).total_seconds()
    if len(serie) < 2 or total <= 0:
        return None
    trozos: list[list[float]] = [[] for _ in range(n)]
    for cuando, v in serie:
        i = min(n - 1, int((cuando - desde).total_seconds() / total * n))
        trozos[i].append(v)
    medias = [sum(t) / len(t) if t else 0.0 for t in trozos]
    if sum(1 for m in medias if m) < 2:
        return None
    tope = max(medias)
    return Volumenes(
        [m / tope for m in medias], serie[-1][1], median(v for _, v in serie), tope
    )


def velas_detalle(serie: list[tuple[datetime, float]], horas: float) -> list[Vela]:
    """Las velas del tramo, del tamaño de /historico. Con muy pocas, ninguna, y en
    el año tampoco: 365 en el ancho de un detalle no se distinguen."""
    if horas >= TRAMOS[LARGO]:
        return []
    lista = velas_.agrupar(serie, velas_.tamaño(horas))
    return lista if len(lista) >= velas_.MINIMO else []


def escala_detalle(
    larga: list[float],
    medio: float | None,
    velas: list[Vela] | None = None,
    pasos: list[PasoMedio] | None = None,
) -> tuple[float, float]:
    """(suelo, techo) de la gráfica del detalle, con tu precio medio dentro."""
    # Es justo lo que interesa ver, aunque quede lejos y aplaste la línea.
    valores = larga + ([medio] if medio else [])
    valores += [e.medio for e in pasos or []]
    # La línea va muestreada y se salta picos que las mechas sí tienen.
    for v in velas or []:
        valores += [v.alto, v.bajo]
    return min(valores), max(valores)


def total_antes(posiciones: list[Posicion], antes: dict[str, float]) -> float | None:
    """Lo que valía ayer lo que tienes hoy. Sin el de una, no hay con qué comparar."""
    if not posiciones or any(antes.get(p.coin_id) is None for p in posiciones):
        return None
    return sum(p.cantidad * antes[p.coin_id] for p in posiciones)


def alertas(
    puntuales: list[Puntual], precios: dict[str, float], valor_cartera: float | None
) -> list[Alerta]:
    """Las de /alerta, primero las que están más cerca de saltar."""
    lista = [
        Alerta(
            p.id,
            p.coin_id,
            p.objetivo,
            p.sube,
            valor_cartera if p.coin_id == CARTERA else precios.get(p.coin_id),
            p.nota,
            p.repite,
            p.dormida,
            p.pausada,
            p.pausada_hasta,
        )
        for p in puntuales
    ]
    # Las que no tienen precio, al final: no se sabe lo que les falta. Las
    # dormidas y las pausadas, detrás de todas: no van a saltar.
    return sorted(
        lista, key=lambda a: (a.pausada, a.dormida, a.falta is None, abs(a.falta or 0))
    )


def recientes(
    lista: list[Movimiento], precios: dict[str, float], n: int = RECIENTES
) -> list[Reciente]:
    """Las últimas compras y ventas con coste, la más nueva primero."""
    # Las recompensas no las elegiste tú, y sin coste no hay con qué comparar.
    salen = [
        m for m in lista if m.tipo in ("compra", "venta") and m.coste and m.cantidad
    ]
    salen.sort(key=lambda m: m.cuando, reverse=True)
    return [
        Reciente(
            m.coin_id,
            m.tipo,
            m.cantidad,
            m.coste / m.cantidad,
            m.cuando,
            cambio(precios.get(m.coin_id), m.coste / m.cantidad),
            m.nota,
        )
        for m in salen[:n]
    ]


def apuntes(lista: list[Movimiento], precios: dict[str, float]) -> list[Apunte]:
    """Todos, también las recompensas y los que no tienen precio; el más nuevo antes."""
    return [
        Apunte(
            m.id,
            m.coin_id,
            m.tipo,
            m.cantidad,
            m.coste,
            m.cuando,
            cambio(precios.get(m.coin_id), m.coste / m.cantidad)
            if m.coste and m.cantidad
            else None,
            m.nota,
        )
        for m in reversed(en_orden(lista))
    ]


def rsis(cierres: list[tuple[date, str, float]]) -> dict[str, float]:
    """El RSI de cada una con los cierres de cada día. Sin días bastantes, no sale."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        r = rsi_.calcular(dias)
        if r is not None:
            salen[coin_id] = r.valor
    return salen


def semaforos(
    cierres: list[tuple[date, str, float]], indice: Indice | None
) -> dict[str, Semaforo]:
    """La luz de /semaforo de cada una, con lo guardado y el miedo de hoy."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        dias.sort()
        votos = []
        for resultado, votar in (
            (rsi_.calcular(dias), semaforo_.de_rsi),
            (macd_.calcular(dias), semaforo_.de_macd),
            (bollinger_.calcular(dias), semaforo_.de_bandas),
        ):
            if resultado is not None:
                votos.append(votar(resultado))
        medias = {v: media_.calcular(dias, v) for v in media_.VENTANAS}
        voto = semaforo_.de_medias(dias[-1][1], medias)
        if voto is not None:
            votos.append(voto)
        # Sin nada de sus precios, el miedo solo pintaría lo mismo en todas.
        if not votos:
            continue
        # El funding no: el panel no sale a internet por cada una.
        if indice is not None:
            votos.append(semaforo_.de_miedo(indice))
        luz = semaforo_.luz(votos)
        if luz is not None:
            salen[coin_id] = Semaforo(luz, votos)
    return salen


def impulsos(cierres: list[tuple[date, str, float]]) -> dict[str, impulso_.Impulso]:
    """El color de /impulso de cada una, con los mismos cierres que el semáforo."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        resultado = impulso_.calcular(sorted(dias))
        if resultado is not None:
            salen[coin_id] = resultado
    return salen


def supertrends(
    series: dict[str, list[tuple[datetime, float]]],
) -> dict[str, supertrend_.Supertrend]:
    """Hacia dónde va cada una con /supertrend. Sin días bastantes, no sale."""
    salen = {}
    for coin_id, serie in series.items():
        resultado = supertrend_.calcular(estocastico.velas(serie))
        if resultado is not None:
            salen[coin_id] = resultado
    return salen


# A dos del nueve ya merece mirarlo; antes sería una pastilla más casi siempre.
TD_DESDE = td_.NUEVE - 2


def tds(series: dict[str, list[tuple[datetime, float]]]) -> dict[str, td_.Td]:
    """La cuenta de /td de cada una, solo si va por el 7, el 8 o el 9."""
    salen = {}
    for coin_id, serie in series.items():
        resultado = td_.calcular(volatilidad.por_dias(serie))
        if resultado is not None and resultado.cuenta >= TD_DESDE:
            salen[coin_id] = resultado
    return salen


def laterales(
    series: dict[str, list[tuple[datetime, float]]],
) -> dict[str, lateral_.Lateral]:
    """Si va de lado o con tendencia, como /lateral. En medio de las dos no sale:
    sería una pastilla más que no dice nada."""
    salen = {}
    for coin_id, serie in series.items():
        resultado = lateral_.calcular(estocastico.velas(serie))
        if resultado is not None and resultado.zona != "medio":
            salen[coin_id] = resultado
    return salen


# Un mes: con menos no se ve si viene de sobrecompra; con más, se aplasta.
DIAS_RSI_DETALLE = 30


def rsis_detalle(
    cierres: list[tuple[date, str, float]], n: int = DIAS_RSI_DETALLE
) -> dict[str, list[tuple[date, float]]]:
    """El RSI de cada uno de los últimos n días. Sin días bastantes, no sale."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        lista = rsi_.serie(dias, n)
        if len(lista) >= 2:
            salen[coin_id] = lista
    return salen


@dataclass(frozen=True)
class Media:
    dias: int
    # Lo que valía en cada punto de la gráfica del detalle; None donde faltan días.
    puntos: list[float | None]

    @property
    def ahora(self) -> float | None:
        return self.puntos[-1]


def medias_detalle(
    cierres: list[tuple[date, str, float]],
    series: dict[str, list[tuple[datetime, float]]],
    ahora: datetime,
) -> dict[str, list[Media]]:
    """Las medias de 7 y 30 días de cada una, en los mismos puntos que su línea."""
    por_cripto: dict[str, list[tuple[datetime, float]]] = {}
    hoy = ahora.astimezone().date()
    for dia, coin_id, precio in cierres:
        # El cierre es el de las doce de la noche, y el de hoy, el de ahora.
        cuando = datetime.combine(dia, time.max).astimezone()
        por_cripto.setdefault(coin_id, []).append(
            (ahora if dia == hoy else cuando, precio)
        )
    salen = {}
    for coin_id, serie in series.items():
        momentos = muestrear([cuando for cuando, _ in serie], PUNTOS_GRAFICA)
        lineas = [
            Media(n, media_.linea(por_cripto.get(coin_id, []), n, momentos))
            for n in media_.EN_GRAFICA
        ]
        lineas = [m for m in lineas if any(p is not None for p in m.puntos)]
        if lineas:
            salen[coin_id] = lineas
    return salen


# Dos días seguidos pasan todas las semanas: a partir de tres ya es una racha.
RACHA_MINIMA = 3


# Hoy, ayer o anteayer: más atrás ya no es noticia.
MACD_CRUCE_DIAS = 2


def macds(cierres: list[tuple[date, str, float]]) -> dict[str, macd_.Macd]:
    """El /macd de cada una, solo si ha cruzado su señal en los últimos 3 días."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        m = macd_.calcular(sorted(dias))
        if m and m.cruce_hace is not None and m.cruce_hace <= MACD_CRUCE_DIAS:
            salen[coin_id] = m
    return salen


def divergencias(
    cierres: list[tuple[date, str, float]],
) -> dict[str, divergencia_.Divergencia]:
    """Las de /divergencia, solo las que tienen un par que no cuadra."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        d = divergencia_.calcular(sorted(dias))
        if d is not None and d.par is not None:
            salen[coin_id] = d
    return salen


def velas_ayer(
    series: dict[str, list[tuple[datetime, float]]], hoy: date
) -> dict[str, patron_.Patron]:
    """El patrón de la vela diaria de ayer de cada una, como el aviso de /patron."""
    salen = {}
    for coin_id, serie in series.items():
        p = patron_.de_ayer(velas_.agrupar(serie, 24), hoy)
        if p is not None:
            salen[coin_id] = p
    return salen


def calmas(cierres: list[tuple[date, str, float]]) -> dict[str, calma_.Calma]:
    """Las de /tormenta que ahora mismo están muy quietas."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        c = calma_.calcular(dias)
        if c is not None and c.quieta:
            salen[coin_id] = c
    return salen


def fuera_de_banda(
    cierres: list[tuple[date, str, float]],
) -> dict[str, bollinger_.Bandas]:
    """Las de /bollinger que ahora mismo están por encima o por debajo."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        b = bollinger_.calcular(dias)
        if b is not None and b.zona != "dentro":
            salen[coin_id] = b
    return salen


def rachas_criptos(cierres: list[tuple[date, str, float]]) -> dict[str, racha_.Racha]:
    """Las de /racha, con los mismos cierres del RSI. Solo las de RACHA_MINIMA."""
    por_cripto: dict[str, list[tuple[date, float]]] = {}
    for dia, coin_id, precio in cierres:
        por_cripto.setdefault(coin_id, []).append((dia, precio))
    salen = {}
    for coin_id, dias in por_cripto.items():
        r = racha_.calcular(sorted(dias))
        if r is not None and r.dias >= RACHA_MINIMA:
            salen[coin_id] = r
    return salen


def zona_rsi(valor: float) -> str:
    """'caliente' en sobrecompra, 'fria' en sobreventa y '' entre medias."""
    if valor >= rsi_.SOBRECOMPRA:
        return "caliente"
    if valor <= rsi_.SOBREVENTA:
        return "fria"
    return ""


def proximas(
    ahora: datetime,
    hora: time | None,
    compras: list[Movimiento],
    n: int | None = FECHAS,
    recordatorios: list[recordar.Recordatorio] = (),
    moneda: str = "eur",
) -> list[Fecha]:
    """Lo que viene, lo más cerca primero. hora es la del resumen; sin ella, no
    hay resúmenes que esperar."""
    local = ahora.astimezone()
    hoy = local.date()
    fechas = [
        Fecha(
            halving.calcular(hoy).siguiente,
            "El halving de bitcoin, más o menos",
            "⛏️",
            "halving",
        )
    ]

    if hora is not None:
        # Si hoy toca pero ya ha pasado la hora, el que viene es el siguiente.
        pasada = local.time() >= hora
        domingo = hoy + timedelta(days=(6 - hoy.weekday()) % 7)
        if domingo == hoy and pasada:
            domingo += timedelta(days=7)
        uno = hoy if hoy.day == 1 and not pasada else _primero_del_mes(hoy)
        enero = (
            hoy
            if (hoy.month, hoy.day) == (1, 1) and not pasada
            else date(hoy.year + 1, 1, 1)
        )
        a_las = f"a las {hora:%H:%M}"
        fechas += [
            Fecha(domingo, f"El resumen de la semana, {a_las}", "🗓️"),
            Fecha(uno, f"El resumen del mes, {a_las}", "📆"),
            Fecha(enero, f"Tu año en cripto, {a_las}", "🎆"),
        ]

    abril = date(hoy.year, 4, 1)
    if hoy > abril:
        abril = date(hoy.year + 1, 4, 1)
    fechas.append(
        Fecha(abril, "Abre la campaña de la Renta", "🧾", f"renta-{abril.year}")
    )

    for m in compras:
        if m.tipo != "compra":
            continue
        dia = _cumple(m.cuando.astimezone().date(), hoy)
        años = dia.year - m.cuando.astimezone().year
        if años >= 1 and (dia - hoy).days <= DIAS_CUMPLES:
            nombre = m.coin_id.replace("-", " ").title()
            texto = f"Tu compra de {nombre} cumple {años} año{'s' if años > 1 else ''}"
            fechas.append(Fecha(dia, texto, "🎂", f"compra-{m.id}-{dia.year}"))

    simbolo = SIMBOLOS.get(moneda, moneda.upper() + " ")
    for r in recordatorios:
        dia = _siguiente_compra(r, local, hora)
        nombre = r.coin_id.replace("-", " ").title()
        texto = f"Tus {simbolo}{_num(r.importe)} de {nombre} de cada {r.nombre_dia}"
        fechas.append(Fecha(dia, texto, "🛒", f"recordar-{r.coin_id}", True))

    return sorted(fechas, key=lambda f: f.dia)[:n]


def _siguiente_compra(
    r: recordar.Recordatorio, local: datetime, hora: time | None
) -> date:
    hoy = local.date()
    dia = hoy + timedelta(days=(r.dia - hoy.weekday()) % 7)
    # Si hoy ya te lo mandé (o se pasó la hora), el siguiente es la semana que viene.
    if dia == hoy and (r.ultimo == hoy or local.time() >= (hora or recordar.HORA)):
        dia += timedelta(days=7)
    return dia


def _primero_del_mes(hoy: date) -> date:
    return date(hoy.year + hoy.month // 12, hoy.month % 12 + 1, 1)


def _cumple(dia: date, hoy: date) -> date:
    """El próximo cumpleaños de ese día, hoy incluido."""
    este = _en_el_año(dia, hoy.year)
    return este if este >= hoy else _en_el_año(dia, hoy.year + 1)


def _en_el_año(dia: date, año: int) -> date:
    # El 29 de febrero, el 28 los años que no son bisiestos.
    ultimo = calendar.monthrange(año, dia.month)[1]
    return date(año, dia.month, min(dia.day, ultimo))


def reparto(filas: list[Fila], cartera: list[str]) -> list[reparto_.Trozo]:
    """Los trozos del anillo, como los de /reparto.

    cartera es el orden de la cartera: fija el color de cada una, ordenes como
    ordenes la tabla."""
    sitio = {c: i for i, c in enumerate(cartera)}
    ordenadas = sorted(filas, key=lambda f: sitio.get(f.coin_id, len(sitio)))
    return reparto_.trozos(ordenadas)


@dataclass(frozen=True)
class Objetivo:
    coin_id: str
    peso: float  # el % que es ahora
    objetivo: float  # el % de /ideal
    color: int | None  # el de su trozo; None si no tiene trozo propio
    fuera: bool  # se sale del margen de /ideal


def objetivos(
    filas: list[Fila],
    trozos: list[reparto_.Trozo],
    suyo: ideal_.Ideal | None,
    faltan: list[str],
) -> list[Objetivo]:
    """Las del anillo en su orden y detrás las que quieres sin trozo propio."""
    # Sin el precio de una, las demás pesarían de más: mejor no enseñar nada.
    if suyo is None or faltan or len(trozos) < 2:
        return []
    partes = {
        p.coin_id: p
        for p in ideal_.partes([Valor(f.coin_id, f.valor) for f in filas], suyo.reparto)
    }
    color = {t.coin_id: t.color for t in trozos if t.coin_id != reparto_.OTRAS}
    sin_trozo = sorted(
        (c for c in suyo.reparto if c not in color), key=lambda c: -suyo.reparto[c]
    )
    return [
        Objetivo(
            c,
            partes[c].peso,
            partes[c].objetivo,
            color.get(c),
            abs(partes[c].puntos) >= suyo.margen,
        )
        for c in [*color, *sin_trozo]
    ]


def rebalanceo(
    filas: list[Fila],
    suyo: ideal_.Ideal | None,
    objetivos_: list[Objetivo],
    precios: dict[str, float],
) -> list[rebalanceo_.Paso]:
    """Solo lo que hay que mover, y solo si alguna se sale: como el aviso de /ideal."""
    if suyo is None or not any(o.fuera for o in objetivos_):
        return []
    # Una que quieres y no tienes necesita su precio para decir cuánta comprar.
    if any(c not in precios for c in suyo.reparto):
        return []
    valores = [Valor(f.coin_id, f.valor) for f in filas]
    pasos = rebalanceo_.calcular(valores, suyo.reparto, precios)
    return [p for p in pasos if p.mover]


def orden(ruta: str) -> str:
    """El ?orden= de la dirección, o por valor si no viene o no vale."""
    pedido = parse_qs(urlsplit(ruta).query).get("orden", [""])[0]
    return pedido if pedido in ORDENES else ORDENES[0]


def orden_vigilo(ruta: str) -> str:
    """El ?vigilo= de la dirección: va aparte del de la cartera."""
    pedido = parse_qs(urlsplit(ruta).query).get("vigilo", [""])[0]
    return pedido if pedido in ORDENES_VIGILO else ORDENES_VIGILO[0]


# Con dos o tres se ven todas de un vistazo.
MIN_FILTRAR = 4


def filtros_vigiladas(lista: list[Vigilada], tuyas: set[str]) -> dict[str, set[str]]:
    """Qué criptos salen con cada botón. El de las que no tienes, solo si tienes
    alguna y no todas."""
    if len(lista) < MIN_FILTRAR:
        return {}
    todas = {v.coin_id for v in lista}
    salen = {
        "todas": todas,
        "suben": {v.coin_id for v in lista if (v.cambio_24h or 0) > 0},
        "bajan": {v.coin_id for v in lista if (v.cambio_24h or 0) < 0},
    }
    faltan = todas - tuyas
    if faltan and faltan != todas:
        salen["faltan"] = faltan
    return salen


def filtros_alertas(lista: list[Alerta]) -> dict[str, set[int]]:
    """Qué alertas salen con cada botón. Vacío si no hay nada que separar."""
    if len(lista) < MIN_FILTRAR:
        return {}
    paradas = {a.id for a in lista if a.pausada or a.dormida}
    salen = {
        "alza": {a.id for a in lista if a.sube} - paradas,
        "baja": {a.id for a in lista if not a.sube} - paradas,
        "paradas": paradas,
    }
    salen = {cual: ids for cual, ids in salen.items() if ids}
    if len(salen) < 2:
        return {}
    return {"todas": {a.id for a in lista}} | salen


def ordenar_vigiladas(lista: list[Vigilada], como: str) -> list[Vigilada]:
    """Los números, de más a menos y las que no lo tienen al final. El nombre, de
    la A a la Z."""
    if como == "nombre":
        return sorted(lista, key=lambda v: v.coin_id)
    if como not in ("24h", "rsi"):
        return lista

    def clave(v: Vigilada) -> tuple[bool, float]:
        dato = v.cambio_24h if como == "24h" else v.rsi
        return dato is None, -(dato or 0)

    return sorted(lista, key=clave)


def ordenar(filas: list[Fila], como: str) -> list[Fila]:
    """De más a menos. Las que no tienen el dato, al final y por valor."""

    def clave(f: Fila) -> tuple[bool, float, float]:
        dato = {"valor": f.valor, "24h": f.cambio_24h, "ganancia": f.porcentaje}[como]
        return dato is None, -(dato or 0), -f.valor

    return sorted(filas, key=clave)


def tramo(ruta: str) -> str:
    """El ?tramo= de la dirección. Si no viene o no es uno de los que hay, 7d."""
    pedido = parse_qs(urlsplit(ruta).query).get("tramo", [""])[0]
    return pedido if pedido in TRAMOS else TRAMO


def clave_panel() -> str:
    """La de PANEL_CLAVE en el .env. Nunca se enseña ni se loguea."""
    return os.getenv("PANEL_CLAVE", "").strip()


def acceso(ruta: str, clave: str) -> bool:
    """Si la petición trae la clave. Sin clave puesta, el panel es solo local y
    no hace falta."""
    if not clave:
        return True
    dada = parse_qs(urlsplit(ruta).query).get("clave", [""])[0]
    # compare_digest tarda lo mismo acierte o no: no da pistas de por dónde va.
    return hmac.compare_digest(dada.encode(), clave.encode())


def nieva(hoy: date) -> bool:
    """De unos días antes de Nochebuena a Reyes."""
    return (hoy.month, hoy.day) >= (12, 20) or (hoy.month, hoy.day) <= (1, 6)


# Si ese día justo no hay precios, vale uno de alrededor: sigue siendo hace un año.
MARGEN_AÑO = 3


def hace_un_año(hoy: date) -> date:
    """El mismo día del año pasado. El 29 de febrero, el 28."""
    try:
        return hoy.replace(year=hoy.year - 1)
    except ValueError:
        return date(hoy.year - 1, 2, 28)


def dia_de_hace_un_año(
    cierres: list[tuple[date, str, float]], hoy: date
) -> tuple[date, dict[str, float]] | None:
    """El día guardado más cerca de hace un año, con el cierre de cada cripto."""
    fecha = hace_un_año(hoy)
    por_dia: dict[date, dict[str, float]] = {}
    for dia, coin_id, precio in cierres:
        if abs((dia - fecha).days) <= MARGEN_AÑO:
            por_dia.setdefault(dia, {})[coin_id] = precio
    if not por_dia:
        return None
    # Con empate, el de antes, como en /dia.
    dia = min(por_dia, key=lambda d: (abs(d - fecha), d))
    return dia, por_dia[dia]


def hay_fuegos(hoy: date) -> bool:
    """Nochevieja y Año Nuevo."""
    return (hoy.month, hoy.day) in ((12, 31), (1, 1))


def cuenta_atras(ahora: datetime) -> datetime | None:
    """Las doce de la noche que vienen, en Nochevieja; None los demás días."""
    local = ahora.astimezone()
    if (local.month, local.day) != (12, 31):
        return None
    # La medianoche de aquí: en UTC a la mayoría le tocaría una hora antes.
    return datetime(local.year + 1, 1, 1).astimezone()


# De sobra para la línea del widget grande, que mide un palmo.
PUNTOS_WIDGET = 60


def a_json(p: "Panel", parado_: bool) -> dict:
    """Lo justo para un widget: el total, cómo va y cada cripto."""
    return {
        "moneda": p.moneda,
        "total": p.total,
        "cambio_24h": p.cambio_24h,
        "ganancia": p.ganancia,
        "porcentaje": p.porcentaje,
        "actualizado": p.actualizado.isoformat() if p.actualizado else None,
        "parado": parado_,
        "serie": [round(v, 2) for _, v in muestrear(p.serie, PUNTOS_WIDGET)],
        "criptos": [
            {
                "id": f.coin_id,
                "valor": f.valor,
                "cambio_24h": f.cambio_24h,
                "peso": f.peso,
            }
            for f in p.filas
        ],
    }


def url_app() -> str:
    """La dirección pública (https) del panel, para abrirlo desde Telegram."""
    return os.getenv("PANEL_URL", "").strip().rstrip("/")


# Con menos, la cabecera de gzip casi ocupa lo que ahorra.
MIN_COMPRIMIR = 1024


def comprimir(cuerpo: bytes, tipo: str, acepta: str) -> bytes | None:
    """El cuerpo en gzip, o None si va mejor tal cual. acepta es Accept-Encoding."""
    # Los PNG ya vienen comprimidos.
    if tipo.startswith("image/") or len(cuerpo) < MIN_COMPRIMIR:
        return None
    for trozo in acepta.lower().split(","):
        nombre, _, calidad = trozo.partition(";")
        if nombre.strip() == "gzip":
            # "gzip;q=0" es que no lo quiere.
            if re.fullmatch(r"\s*q=0(\.0*)?\s*", calidad):
                return None
            return gzip.compress(cuerpo, 6)
    return None


def cabeceras(ruta: str) -> dict[str, str]:
    """Lo que le dejo hacer al navegador con cada página del panel."""
    de_telegram = ruta.split("?")[0].startswith("/app")
    # Telegram Web abre el panel en un marco; el resto del mundo, no.
    marco = "https://*.telegram.org" if de_telegram else "'none'"
    script = " https://telegram.org" if de_telegram else ""
    politica = (
        "default-src 'self'",
        # El JS y el CSS van dentro de la propia página.
        f"script-src 'self' 'unsafe-inline'{script}",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: blob:",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'none'",
        f"frame-ancestors {marco}",
    )
    return {
        "Content-Security-Policy": "; ".join(politica),
        # La dirección lleva la clave: que no salga de aquí al pulsar un enlace.
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
    }


def _firma(clave: bytes, texto: str) -> str:
    return hmac.new(clave, texto.encode(), hashlib.sha256).hexdigest()


def usuario_telegram(init_data: str, token: str, ahora: float) -> int | None:
    """El id de quien abre el panel desde Telegram, si la firma es buena y de
    hace menos de un día. Así lo explica Telegram para las Mini Apps."""
    campos = dict(parse_qsl(init_data, keep_blank_values=True))
    dada = campos.pop("hash", "")
    texto = "\n".join(f"{k}={v}" for k, v in sorted(campos.items()))
    clave = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(dada.encode(), _firma(clave, texto).encode()):
        return None
    try:
        if ahora - int(campos["auth_date"]) > VIDA_FIRMA:
            return None
        return int(json.loads(campos["user"])["id"])
    except (KeyError, ValueError, TypeError):
        return None


def sesion(secreto: bytes, ahora: float, vida: int = VIDA_SESION) -> str:
    """Un pase para no tener que firmar cada vez que se refresca: caduca solo."""
    caduca = str(int(ahora) + vida)
    return f"{caduca}.{_firma(secreto, caduca)}"


def sesion_valida(
    ruta: str, secreto: bytes, ahora: float, nombre: str = "sesion"
) -> bool:
    dada = parse_qs(urlsplit(ruta).query).get(nombre, [""])[0]
    caduca, _, firma = dada.partition(".")
    if not hmac.compare_digest(firma.encode(), _firma(secreto, caduca).encode()):
        return False
    return caduca.isdigit() and int(caduca) > ahora


def caducidad(ruta: str, nombre: str) -> int:
    """Cuándo caduca el pase de la dirección. Compruébalo antes con sesion_valida."""
    return int(parse_qs(urlsplit(ruta).query)[nombre][0].partition(".")[0])


def secreto_enlaces(token: str) -> bytes:
    """Sale del token del bot: así el bot firma y el panel comprueba sin
    guardar nada. Cambiar el token anula todos los enlaces."""
    return hmac.new(b"EnlaceCompartido", token.encode(), hashlib.sha256).digest()


def enlace(url: str, token: str, ahora: float) -> str:
    return f"{url}/ver?pase={sesion(secreto_enlaces(token), ahora, VIDA_ENLACE)}"


def parado(actualizado: datetime | None, ahora: datetime, intervalo: int) -> bool:
    if actualizado is None:
        return True
    return ahora - actualizado > timedelta(seconds=intervalo * CICLOS_PARADO)


def hace(actualizado: datetime | None, ahora: datetime) -> str:
    if actualizado is None:
        return "todavía sin precios"
    segundos = max(0, int((ahora - actualizado).total_seconds()))
    if segundos < 60:
        return "hace un momento"
    minutos = segundos // 60
    if minutos < 60:
        return f"hace {minutos} min"
    horas = minutos // 60
    if horas < 48:
        return f"hace {horas} h"
    return f"hace {horas // 24} días"


@dataclass(frozen=True)
class Capa:
    """Una cripto en la gráfica del reparto: de dónde a dónde llega, en %."""

    coin_id: str  # OTRAS si junta varias, como en el anillo
    color: int | None
    abajo: list[float]
    arriba: list[float]

    @property
    def antes(self) -> float:
        return self.arriba[0] - self.abajo[0]

    @property
    def ahora(self) -> float:
        return self.arriba[-1] - self.abajo[-1]


def capas(
    serie: list[tuple[datetime, dict[str, float]]],
    trozos: list[reparto_.Trozo],
    n: int,
) -> list[Capa]:
    """El reparto en cada momento, apilado: la que más pesa hoy, abajo.

    Va con los mismos trozos que el anillo, así los colores y "Otras" cuadran.
    """
    if len(trozos) < 2 or len(serie) < 2:
        return []
    sueltas = {t.coin_id for t in trozos if t.coin_id != reparto_.OTRAS}
    pesos: dict[str, list[float]] = {t.coin_id: [] for t in trozos}
    for _, valores in muestrear(serie, n):
        total = sum(valores.values()) or 1
        for t in trozos:
            if t.coin_id == reparto_.OTRAS:
                valor = sum(v for c, v in valores.items() if c not in sueltas)
            else:
                valor = valores.get(t.coin_id, 0.0)
            pesos[t.coin_id].append(valor / total * 100)

    resultado, suelo = [], [0.0] * len(pesos[trozos[0].coin_id])
    for t in trozos:
        techo = [a + b for a, b in zip(suelo, pesos[t.coin_id], strict=True)]
        resultado.append(Capa(t.coin_id, t.color, suelo, techo))
        suelo = techo
    return resultado


def abanico(
    calendario: list[Dia], valor: float, dias: int = futuro_.DIAS
) -> Abanico | None:
    """Lo de /futuro con los cierres del calendario. None sin días bastantes."""
    suyos = [(d.dia, d.valor) for d in calendario if d.valor is not None]
    suyos = suyos[-(futuro_.HORAS // 24 + 1) :]
    f = futuro_.calcular(valor, suyos, dias)
    if f is None:
        return None
    # Se abre con la raíz de los días: a los 4 días, el doble que al primero.
    al_dia = f.al_dia / 100

    def banda(z: float) -> list[tuple[float, float]]:
        return [
            (
                valor * math.exp(-z * al_dia * math.sqrt(k)),
                valor * math.exp(z * al_dia * math.sqrt(k)),
            )
            for k in range(dias + 1)
        ]

    return Abanico(
        suyos[-dias:],
        f,
        banda(futuro_.PROBABLE),
        banda(futuro_.CASI_SEGURO),
    )


def compras(
    movimientos: list[Movimiento],
    series: dict[str, list[tuple[datetime, float]]],
    indices: list[Indice],
    precios: dict[str, float],
) -> Compras | None:
    """Lo de /timing con los precios guardados y lo de /sesgo con los índices que
    haya. None si no sale ninguna de las dos."""
    hechas = timing_.a_mirar(movimientos)
    t = timing_.calcular(hechas, series) if hechas else None
    s = sesgo_.calcular(movimientos, indices, precios) if indices else None
    if s is not None and s.compras is None and s.ventas is None:
        s = None
    if t is None and s is None:
        return None
    return Compras(t, s)


def gratis(
    posiciones: list[Posicion],
    movimientos: list[Movimiento],
    precios: dict[str, float],
) -> list[gratis_.Gratis]:
    """Lo de /gratis a secas: la que antes te sale gratis primero. Sin las que no
    sé lo que metiste."""
    lista = []
    for p in posiciones:
        suyos = [m for m in movimientos if m.coin_id == p.coin_id]
        g = gratis_.calcular(p, precios.get(p.coin_id, 0.0), suyos)
        if g is not None:
            lista.append(g)
    return gratis_.ordenar(lista)


def lotes(
    filas: list[Fila],
    posiciones: list[Posicion],
    movimientos: list[Movimiento],
    año: int,
    moneda: str,
) -> list[LotesPanel]:
    """Lo de /lotes y /sivendo ... todo, cripto a cripto, en el orden de las filas."""
    quedan = fifo_.lotes(movimientos, tuple(posiciones))
    este_año = impuestos_.calcular(movimientos, año)
    suyas = {p.coin_id: p for p in posiciones}
    lista = []
    for f in filas:
        if not quedan.get(f.coin_id) or f.coin_id not in suyas:
            continue
        historia = [m for m in movimientos if m.coin_id == f.coin_id]
        venta = sivendo_.calcular(
            suyas[f.coin_id], f.cantidad, f.valor, None, este_año, historia
        )
        lista.append(
            LotesPanel(
                lotes_.calcular(f.coin_id, quedan[f.coin_id], f.precio),
                venta.ganancia,
                # Los tramos son en euros: con dólares la cuota saldría mal.
                venta.hacienda if moneda == "eur" else None,
            )
        )
    return lista


def meta_plan(total: float | None, meta: float | None) -> float:
    """La cifra con la que abre la calculadora: tu /meta si aún no has llegado y,
    si no, una redonda que sea el doble de lo que tienes, por arriba."""
    if meta and (total is None or meta > total):
        return meta
    if not total:
        return 10000.0
    doble = total * 2
    escalon = 10 ** math.floor(math.log10(doble))
    return math.ceil(doble / escalon) * escalon


@dataclass(frozen=True)
class Hueco:
    coin_id: str
    valor: float
    objetivo: float  # el % de /ideal
    precio: float | None


def huecos(
    filas: list[Fila],
    suyo: ideal_.Ideal | None,
    faltan: list[str],
    precios: dict[str, float],
) -> list[Hueco]:
    """Lo que necesita la calculadora de /aportar: lo de /ideal y lo que tienes."""
    if suyo is None or faltan or not filas:
        return []
    tienes = {f.coin_id: f.valor for f in filas}
    lista = [
        Hueco(c, tienes.get(c, 0.0), suyo.reparto.get(c, 0.0), precios.get(c))
        for c in dict.fromkeys([*tienes, *suyo.reparto])
    ]
    return sorted(lista, key=lambda h: -h.objetivo)


def equilibrio(filas: list[Fila]) -> equilibrio_.Cartera | None:
    """Lo de /equilibrio con las filas de la cartera. None si no sé lo que costó
    ninguna."""
    hecho = equilibrio_.calcular(
        [Valor(f.coin_id, f.valor, f.invertido, f.cantidad) for f in filas]
    )
    return hecho if hecho.criptos else None


def arrastre(filas: list[Fila], betas: dict[str, float | None]) -> dict[str, float]:
    """La beta con la que la mueve /escenario: bitcoin 1, las estables 0 y las
    que no tienen días bastantes, como bitcoin."""
    hecho = escenario_.calcular([Valor(f.coin_id, f.valor) for f in filas], betas, 1)
    if hecho is None:
        return {}
    return {f.coin_id: 1.0 if f.beta is None else f.beta for f in hecho.filas}


def riesgo(
    filas: list[Fila],
    calendario: list[Dia],
    btc: list[tuple[date, float]],
    dias: int = sharpe_.DIAS,
    malo: riesgo_.DiaMalo | None = None,
) -> RiesgoPanel | None:
    """Lo de /sharpe y /riesgo con lo que ya tiene el panel. None sin cartera."""
    reparto = riesgo_.calcular(
        [Valor(f.coin_id, f.valor) for f in filas], movimiento=None, btc=None, malo=malo
    )
    if reparto is None:
        return None
    suyos = [(d.dia, d.valor) for d in calendario if d.valor is not None]
    suyos = suyos[-(dias + 1) :]
    mios = sharpe_.calcular(suyos)
    de_btc = None
    # Solo si tienes algo más que bitcoin: si no, sería el mismo número dos veces.
    if mios is not None and any(f.coin_id != "bitcoin" for f in filas):
        desde = suyos[0][0]
        de_btc = sharpe_.calcular([(d, p) for d, p in btc if d >= desde])
    return RiesgoPanel(mios, de_btc, reparto, calmar_.calcular(suyos[-dias:]))


# Más escalones no caben en el móvil: el resto va junto en "Otras".
ESCALONES = 6


@dataclass(frozen=True)
class Escalon:
    coin_id: str  # reparto_.OTRAS si junta varias
    desde: float
    hasta: float
    puntos: float  # lo que pone en el % de la cartera

    @property
    def cambio(self) -> float:
        return self.hasta - self.desde


@dataclass(frozen=True)
class Cascada:
    desde: datetime
    antes: float
    ahora: float
    escalones: list[Escalon]
    bajo: float  # dónde empieza el eje: desde cero las diferencias no se verían
    alto: float

    @property
    def porcentaje(self) -> float:
        return (self.ahora / self.antes - 1) * 100

    def altura(self, valor: float) -> float:
        """De 0 a 1, dentro del eje."""
        return (valor - self.bajo) / (self.alto - self.bajo)


def cascada(serie: list[tuple[datetime, dict[str, float]]]) -> Cascada | None:
    """Lo de /contribucion en escalones: de lo que valía a lo que vale.

    None con una sola cripto (sería la cartera otra vez) o si no se ha movido.
    """
    c = contribucion_.calcular(serie)
    if c is None or len(c.partes) < 2 or not c.cambio:
        return None
    partes = c.partes
    if len(partes) > ESCALONES:
        grandes = sorted(partes, key=lambda p: abs(p.cambio), reverse=True)
        sueltas = {p.coin_id for p in grandes[: ESCALONES - 1]}
        resto = [p for p in partes if p.coin_id not in sueltas]
        partes = [p for p in partes if p.coin_id in sueltas]
        partes.append(
            contribucion_.Parte(
                reparto_.OTRAS,
                sum(p.antes for p in resto),
                sum(p.ahora for p in resto),
            )
        )
    escalones, va = [], c.antes
    for p in partes:
        escalones.append(Escalon(p.coin_id, va, va + p.cambio, c.puntos(p)))
        va += p.cambio
    cifras = [c.antes] + [e.hasta for e in escalones]
    bajo, alto = min(cifras), max(cifras)
    # Un poco de aire por abajo, para que la barra más baja no se quede en nada.
    bajo = max(0.0, bajo - (alto - bajo) * 0.4)
    return Cascada(c.desde, c.antes, va, escalones, bajo, alto)


# Con más, la gráfica de comparar es un plato de espaguetis.
MAX_COMPARADAS = 6
# Los colores de la paleta: --reparto-1 a --reparto-6.
COLORES = 6


def colores_comparar(
    ids: list[str], trozos: list[reparto_.Trozo]
) -> dict[str, int | None]:
    """El color de cada línea: el mismo que en el anillo si lo tiene, y si no,
    el primero libre. None, en gris, si se acaban."""
    suyos = {t.coin_id: t.color for t in trozos if t.color is not None}
    libres = [i for i in range(COLORES) if i not in suyos.values()]
    colores: dict[str, int | None] = {}
    for c in ids:
        if c in suyos:
            colores[c] = suyos[c]
        else:
            colores[c] = libres.pop(0) if libres else None
    return colores


def trazo_en_tiempo(
    puntos: list[tuple[datetime, float]],
    desde: datetime,
    hasta: datetime,
    ancho: float,
    alto: float,
    escala: tuple[float, float],
    decimales: int = 1,
) -> str:
    """Como trazo, pero cada punto en su hora: con un hueco en los precios de
    una, las demás no se descolocan."""
    total = (hasta - desde).total_seconds() or 1
    suelo, techo = escala
    rango = techo - suelo or 1
    partes = []
    for cuando, v in puntos:
        x = (cuando - desde).total_seconds() / total * ancho
        y = alto * (1 - (v - suelo) / rango)
        partes.append(f"{x:.1f},{y:.{decimales}f}")
    return "M" + " L".join(partes)


# En la tarjeta de alertas no caben más; el resto está en /ultimo.
ULTIMOS_AVISOS = 5


def ultimos_avisos(p: Panel) -> list[Ultimo]:
    """Los últimos avisos de lo que vigilas, el más nuevo primero."""
    precios = {v.coin_id: v.precio for v in p.vigiladas}
    lista = juntar(list(precios), p.avisos, precios)
    return [u for u in lista if u.aviso][:ULTIMOS_AVISOS]


def en_bitcoin(
    serie: list[tuple[datetime, float]], btc: list[tuple[datetime, float]]
) -> list[float]:
    """Lo que valdría la cartera si al principio de la serie lo hubieras pasado
    todo a bitcoin. Vacío si no hay precio de bitcoin para ese principio."""
    btc = sorted(btc)
    valores, i, ultimo = [], 0, None
    for cuando, _ in serie:
        # El último precio guardado hasta ese momento: no van a la misma hora.
        while i < len(btc) and btc[i][0] <= cuando:
            ultimo = btc[i][1]
            i += 1
        if ultimo is None:
            return []
        valores.append(ultimo)
    return [serie[0][1] * v / valores[0] for v in valores]


def tramo_anterior(
    historia: list[tuple[datetime, float]],
    serie: list[tuple[datetime, float]],
    horas: float,
) -> list[tuple[datetime, float]]:
    """El tramo de antes puesto encima del de ahora: con las horas de este y saliendo
    del mismo punto, que es como se ve cuál de los dos va mejor.

    Vacío si no está casi entero: media semana contra una no dice nada."""
    if len(serie) < 2:
        return []
    tramo = timedelta(hours=horas)
    inicio, fin = serie[-1][0] - tramo, serie[-1][0]
    antes = [(c + tramo, v) for c, v in historia if inicio <= c + tramo <= fin]
    if len(antes) < 2 or not antes[0][1]:
        return []
    margen = tramo / 10
    if antes[0][0] - inicio > margen or fin - antes[-1][0] > margen:
        return []
    # Si el de ahora está a medias, tampoco.
    if serie[0][0] - inicio > margen:
        return []
    factor = serie[0][1] / antes[0][1]
    return [(c, v * factor) for c, v in muestrear(antes, PUNTOS_GRAFICA)]


def por_dia(movimientos: list[Movimiento]) -> dict[date, list[Movimiento]]:
    """Los movimientos de cada día, en la hora de aquí y del primero al último."""
    dias: dict[date, list[Movimiento]] = {}
    for m in en_orden(movimientos):
        dias.setdefault(m.cuando.astimezone().date(), []).append(m)
    return dias


def hay_largo(historia: list[tuple[datetime, float]], ahora: datetime) -> bool:
    """Con menos, el botón del año enseñaría lo mismo que el de 90 días."""
    return bool(historia) and ahora - historia[0][0] > timedelta(days=91)


def dias_cartera(
    posiciones: list[Posicion],
    cierres: list[tuple[date, str, float]],
    hoy: date,
    semanas: int = 53,
) -> list[Dia]:
    """Semanas enteras, de lunes a domingo, desde el primer día con precio (y
    como mucho un año) hasta la de hoy. Con lo que tienes ahora, no con lo que
    tenías entonces: es cómo le ha ido a tu reparto de hoy."""
    cantidades = {p.coin_id: p.cantidad for p in posiciones}
    precios: dict[date, dict[str, float]] = {}
    for dia, coin_id, precio in cierres:
        if coin_id in cantidades:
            precios.setdefault(dia, {})[coin_id] = precio

    valores = {
        dia: sum(cantidades[c] * p[c] for c in cantidades)
        for dia, p in precios.items()
        # Sin el de una, el total saldría hundido ese día.
        if all(c in p for c in cantidades)
    }
    if not valores:
        return []

    lunes_hoy = hoy - timedelta(days=hoy.weekday())
    primero = min(valores)
    inicio = max(
        primero - timedelta(days=primero.weekday()),
        lunes_hoy - timedelta(weeks=semanas - 1),
    )
    dias = []
    dia = inicio
    while dia <= lunes_hoy + timedelta(days=6):
        valor = valores.get(dia)
        ayer = valores.get(dia - timedelta(days=1))
        dias.append(Dia(dia, valor, cambio(valor, ayer)))
        dia += timedelta(days=1)
    return dias


@dataclass(frozen=True)
class Mes:
    """Una casilla del mes a mes, debajo del calendario."""

    mes: date  # el día 1
    cambio: float  # en %, del cierre del mes anterior al último día con precio
    desde: date | None  # si no hay mes anterior, el primer día con precio


def meses(dias: list[Dia]) -> list[Mes]:
    """Lo que hizo la cartera cada mes, con los mismos días que el calendario."""
    cierres: dict[date, Dia] = {}
    primeros: dict[date, Dia] = {}
    for d in dias:
        if d.valor is None:
            continue
        clave = d.dia.replace(day=1)
        primeros.setdefault(clave, d)
        cierres[clave] = d
    lista, antes = [], None
    for clave in sorted(cierres):
        # El primero no tiene con qué compararse: cuenta desde su primer día.
        base = antes.valor if antes else primeros[clave].valor
        desde = None if antes else primeros[clave].dia
        if base and not (desde and desde == cierres[clave].dia):
            lista.append(Mes(clave, cambio(cierres[clave].valor, base), desde))
        antes = cierres[clave]
    return lista


@dataclass(frozen=True)
class Racha:
    """Días seguidos en verde o en rojo."""

    dias: int
    sube: bool
    desde: date
    hasta: date


def rachas(dias: list[Dia], igual: float) -> tuple[Racha | None, Racha | None]:
    """La de ahora y la más larga en verde. Un día plano o sin dato corta la racha."""
    tramos: list[Racha | None] = []
    for d in dias:
        if d.cambio is None or abs(d.cambio) < igual:
            # Los días que faltan de esta semana no cuentan: aún no han llegado.
            if d.valor is not None or d.cambio is not None:
                tramos.append(None)
            continue
        sube = d.cambio > 0
        ultima = tramos[-1] if tramos else None
        if ultima is not None and ultima.sube == sube:
            tramos[-1] = Racha(ultima.dias + 1, sube, ultima.desde, d.dia)
        else:
            tramos.append(Racha(1, sube, d.dia, d.dia))
    ahora = tramos[-1] if tramos else None
    verdes = [t for t in tramos if t is not None and t.sube]
    # Con empate, la más reciente: es la que recuerdas.
    larga = max(reversed(verdes), key=lambda t: t.dias, default=None)
    return ahora, larga


def posicion_medio(linea: list[float], medio: float | None) -> tuple[float, str] | None:
    """Dónde cae tu precio medio en la mini: (altura de 0 arriba a 1 abajo, zona).

    zona es "dentro", "arriba" o "abajo". Fuera del rango se pega al borde: si
    estirara la escala para que cupiera, la línea del día se quedaría plana."""
    if medio is None or len(linea) < 2:
        return None
    suelo, techo = min(linea), max(linea)
    if medio > techo:
        return 0.0, "arriba"
    if medio < suelo:
        return 1.0, "abajo"
    if techo == suelo:
        return 0.5, "dentro"
    return 1 - (medio - suelo) / (techo - suelo), "dentro"


def trazo(
    valores: list[float],
    ancho: float,
    alto: float,
    escala: tuple[float, float] | None = None,
) -> str:
    """La línea en un path de SVG. Vacío si no hay al menos dos puntos.

    escala es (suelo, techo), para que dos líneas compartan alturas."""
    if len(valores) < 2:
        return ""
    suelo, techo = escala or (min(valores), max(valores))
    # Plano: a media altura, que dividir por cero no dibuja nada.
    rango = techo - suelo or 1
    medio = 0.5 if techo == suelo else None
    paso = ancho / (len(valores) - 1)

    puntos = []
    for i, v in enumerate(valores):
        y = alto * (1 - (medio if medio is not None else (v - suelo) / rango))
        puntos.append(f"{i * paso:.1f},{y:.1f}")
    return "M" + " L".join(puntos)
