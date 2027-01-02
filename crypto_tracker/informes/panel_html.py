"""La página del panel. Los datos vienen hechos de panel.py."""

import json
import math
import random
import re
from datetime import date, datetime, time, timedelta, timezone
from html import escape
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from .. import version
from ..avisos.avisados import Ultimo
from ..avisos.recordar import DIAS
from ..curiosidades.prediccion import EJEMPLO as EJEMPLO_PREDICCION
from ..curiosidades.prediccion import EnJuego
from ..hacienda import impuestos
from ..indicadores import dominancia as dominancia_
from ..indicadores import halving, miedo
from ..indicadores import lateral as lateral_
from ..indicadores import rsi as rsi_
from ..indicadores import td as td_
from ..indicadores.finde import Finde
from ..indicadores.mercado import grande
from ..indicadores.velas import Vela
from ..inversion import deposito as deposito_
from ..inversion import doble as doble_
from ..inversion import mitad as mitad_
from ..inversion import plan as plan_
from ..inversion import rebalanceo as rebalanceo_
from ..inversion import riesgo as riesgo_
from ..inversion import sharpe as sharpe_
from ..inversion import timing as timing_
from ..inversion.emocion import EMOCIONES, Grupo, en_frase
from ..inversion.herencia import Sitio, en_exchanges
from ..inversion.hodl import Hodl
from ..inversion.meta import Meta
from ..inversion.movimientos import Movimiento
from ..inversion.pelotazo import Jugada
from ..inversion.plan import cuanto as cuanto_plan
from ..inversion.reparto import OTRAS
from ..inversion.tesis import EnCurso
from ..mensajes.analisis import PATRONES
from ..mensajes.base import SIMBOLOS, _num, describir
from ..mensajes.cartera import VEREDICTO_TIMING
from ..mensajes.mercado import HUMOR_COMPRAS
from ..nucleo.simbolos import de_id
from .mes import MESES
from .panel import (
    LARGO,
    LEJOS_ALERTA,
    ORDENES,
    ORDENES_VIGILO,
    PUNTOS_GRAFICA,
    SEGUNDOS_CINTA,
    TOPE_HISTOGRAMA,
    TRAMOS,
    Alerta,
    Apunte,
    Dia,
    Fila,
    Hito,
    Juntado,
    Marca,
    Media,
    Niveles,
    Objetivo,
    Panel,
    PasoMedio,
    Pieza,
    Raya,
    Reciente,
    Vigilada,
    Volumenes,
    aportes,
    busca,
    cambio,
    capas,
    cascada,
    cinta,
    colores_comparar,
    cuenta_atras,
    en_bitcoin,
    escala_detalle,
    escala_grafica,
    extremos_24h,
    fiesta,
    filtros_alertas,
    filtros_vigiladas,
    hace,
    hay_fuegos,
    histograma,
    meses,
    meta_plan,
    mosaico,
    muestrear,
    nieva,
    ordenar_vigiladas,
    posicion_medio,
    rachas,
    raya_atr,
    rayas,
    rayas_niveles,
    tinte_dia,
    trazo,
    trazo_en_tiempo,
    ultimos_avisos,
    vueltas_cinta,
    zona_rsi,
)

# Cada cuánto se refresca sola, en segundos. Los precios no cambian más rápido.
REFRESCO = 60

ANCHO, ALTO = 600, 180
MINI_ANCHO, MINI_ALTO = 100, 28


def _nombre(coin_id: str) -> str:
    return escape(coin_id.replace("-", " ").title())


def _importe(valor: float | None, moneda: str) -> str:
    if valor is None:
        return "—"
    simbolo = SIMBOLOS.get(moneda, moneda.upper() + " ")
    signo = "-" if valor < 0 else ""
    return f"{signo}{simbolo}{_num(abs(valor))}"


def _copiable(valor: float | None, moneda: str) -> str:
    """Un precio que se copia al tocarlo, para llevarlo al exchange o a /alerta."""
    if valor is None:
        return _importe(valor, moneda)
    return (
        '<button class="precio-copia" type="button" title="Copiar">'
        f"{_importe(valor, moneda)}</button>"
    )


def _enlace(coin_id: str) -> str:
    # Los ids son los de CoinGecko, así que la página de cada una sale directa.
    url = f"https://www.coingecko.com/es/monedas/{quote(coin_id)}"
    return (
        f'<a class="moneda" href="{url}" target="_blank" rel="noopener">'
        f"{_nombre(coin_id)}</a>"
    )


def _dinero(valor: float | None, moneda: str) -> str:
    # El span es para el botón de ocultar cifras. Los precios de mercado van con
    # _importe: no dicen nada de lo que tienes.
    if valor is None:
        return "—"
    return f'<span class="dinero">{_importe(valor, moneda)}</span>'


def partir_centimos(texto: str) -> tuple[str, str]:
    """'€7.300,45' -> ('€7.300', ',45'). Sin decimales, todo va en la primera."""
    entero, coma, resto = texto.rpartition(",")
    if not coma or not resto[:1].isdigit():
        return texto, ""
    return entero, coma + resto


def _total(valor: float, moneda: str) -> str:
    """Como _dinero, con los céntimos aparte para hacerlos pequeños. El JS los
    vuelve a partir cada vez que escribe la cifra."""
    entero, cent = partir_centimos(_importe(valor, moneda))
    if cent:
        cent = f'<span class="total__cent">{cent}</span>'
    return f'<span class="dinero">{entero}{cent}</span>'


def _en_btc(p: Panel) -> str:
    """El total en bitcoin para que lo ponga el JS. Vacío sin su precio."""
    if p.total is None or not p.serie_btc or not p.serie_btc[-1][1]:
        return ""
    btc = p.total / p.serie_btc[-1][1]
    # Cinco decimales son unos céntimos de euro; con muy poco no se vería nada.
    texto = f"{btc:,.5f}" if btc >= 0.001 else f"{btc:.8f}"
    return texto.replace(",", "@").replace(".", ",").replace("@", ".") + " BTC"


def _total_cabecera(p: Panel) -> str:
    total = _total(p.total, p.moneda)
    btc = _en_btc(p)
    if not btc:
        return f'<p class="total" data-k="total">{total}</p>'
    return (
        f'<p class="total" data-k="total" data-en-btc="{btc}">'
        '<button class="total__cambia" type="button" aria-pressed="false" '
        f'title="Verlo en bitcoin (B)">{total}'
        '<span class="total__moneda" aria-hidden="true">₿</span></button></p>'
    )


def _pct(valor: float | None, signo: bool = True) -> str:
    if valor is None:
        return "—"
    texto = f"{valor:+.2f}" if signo else f"{valor:.1f}"
    return texto.replace(".", ",") + " %"


def _tono(valor: float | None) -> str:
    if valor is None or abs(valor) < 0.005:
        return "neutro"
    return "sube" if valor > 0 else "baja"


def _cantidad(valor: float) -> str:
    # Las cantidades no son dinero: 0,1 BTC, no 0,10.
    texto = f"{valor:,.8f}".rstrip("0").rstrip(".")
    return texto.replace(",", "@").replace(".", ",").replace("@", ".")


def _medio_mini(f: Fila, moneda: str) -> str:
    donde = posicion_medio(f.linea, f.medio)
    if donde is None:
        return ""
    altura, zona = donde
    # Pegada al borde del todo, la mitad del trazo quedaría fuera del dibujo.
    y = min(max(altura * MINI_ALTO, 1), MINI_ALTO - 1)
    texto = {
        "dentro": "Tu precio medio",
        "arriba": "Tu precio medio, por encima de todo el día",
        "abajo": "Tu precio medio, por debajo de todo el día",
    }[zona]
    return (
        f'<path class="mini__medio mini__medio--{zona}" d="M0,{y:.1f} H{MINI_ANCHO}" '
        f'vector-effect="non-scaling-stroke"><title>{texto}: '
        f"{_importe(f.medio, moneda)}</title></path>"
    )


def _mini(linea: list[float], tono: str, extra: str = "") -> str:
    d = trazo(linea, MINI_ANCHO, MINI_ALTO)
    if not d:
        # Una raya punteada en vez del texto: repetido en cada fila ensuciaba.
        return (
            f'<svg class="mini mini--vacia" viewBox="0 0 {MINI_ANCHO} {MINI_ALTO}" '
            'preserveAspectRatio="none" role="img" aria-label="sin histórico">'
            f'<title>sin histórico</title><path d="M0,{MINI_ALTO / 2} '
            f'H{MINI_ANCHO}" vector-effect="non-scaling-stroke"/></svg>'
        )
    # El punto es una raya de nada con la punta redonda: un círculo, con el dibujo
    # estirado a lo ancho, saldría ovalado.
    final = d.rsplit(",", 1)[1]
    return (
        f'<svg class="mini mini--{tono}" viewBox="0 0 {MINI_ANCHO} {MINI_ALTO}" '
        'preserveAspectRatio="none" aria-hidden="true">'
        f'<path class="mini__area" d="{d} L{MINI_ANCHO},{MINI_ALTO} L0,{MINI_ALTO} Z"/>'
        f'{extra}<path d="{d}" vector-effect="non-scaling-stroke"/>'
        f'<path class="mini__punto" d="M{MINI_ANCHO},{final} h0" '
        'vector-effect="non-scaling-stroke"/></svg>'
    )


# Los degradados de las minigráficas, una vez para todas. Fuera de <main>, que el
# refresco lo cambia entero.
DEGRADADOS = (
    '<svg class="degradados" width="0" height="0" aria-hidden="true"><defs>'
    + "".join(
        f'<linearGradient id="mini-{tono}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" style="stop-color:var(--{color});stop-opacity:0.32"/>'
        f'<stop offset="1" style="stop-color:var(--{color});stop-opacity:0"/>'
        "</linearGradient>"
        for tono, color in (("sube", "sube"), ("baja", "baja"), ("neutro", "acento"))
    )
    + "</defs></svg>"
)


def _cuando(p: Panel, ahora: datetime) -> str:
    texto = hace(p.actualizado, ahora)
    if p.actualizado is None:
        return texto
    local = p.actualizado.astimezone()
    exacta = f"{DIAS[local.weekday()]} {local:%d/%m} a las {local:%H:%M:%S}"
    # En el móvil no hay ratón que enseñe el title: allí va la hora a la vista.
    return (
        f'<time datetime="{local.isoformat()}" title="{exacta}">{texto}</time>'
        f'<span class="estado__hora"> · {local:%d/%m %H:%M}</span>'
    )


def resumen(p: Panel, ahora: datetime, oculto: bool) -> str:
    """El texto para pegar en WhatsApp. Oculto: solo porcentajes, sin cifras."""
    lineas = [f"*Mi cartera* · {ahora.astimezone():%d/%m}"]
    if p.ganancia is not None:
        desde = f"{_pct(p.porcentaje)} desde que compré"
        if oculto:
            lineas.append(desde)
        else:
            total = _importe(p.total, p.moneda)
            lineas.append(f"{total} · {_importe(p.ganancia, p.moneda)} ({desde})")
    elif not oculto:
        lineas.append(_importe(p.total, p.moneda))
    if p.cambio_24h is not None:
        lineas.append(f"En 24 h: {_pct(p.cambio_24h)}")
    lineas.append("")
    for f in p.filas:
        nombre = f.coin_id.replace("-", " ").title()
        peso = _pct(f.peso, signo=False)
        if oculto:
            lineas.append(f"{nombre}: {peso} del total")
        else:
            lineas.append(f"{nombre}: {_importe(f.valor, p.moneda)} ({peso})")
    return "\n".join(lineas)


def avisos_navegador(p: Panel) -> list[dict]:
    """Los avisos que ha mandado el bot, para que el JS saque los nuevos."""
    lista = []
    for coin_id, a in sorted(p.avisos.items(), key=lambda par: par[1].cuando):
        hora = a.cuando.astimezone()
        verbo = "Ha subido" if a.sube else "Ha bajado"
        flecha = "🔺" if a.sube else "🔻"
        lista.append(
            {
                "id": f"{coin_id}@{a.cuando.isoformat()}",
                "titulo": f"{flecha} {coin_id.replace('-', ' ').title()}",
                "texto": f"{verbo} a {_importe(a.precio, p.moneda)} ({hora:%H:%M})",
            }
        )
    return lista


def _copiar(p: Panel, ahora: datetime) -> str:
    if p.total is None:
        return ""
    # Los dos textos van ya hechos: el JS solo elige según tengas las cifras tapadas.
    return (
        '<button class="copiar" type="button" title="Copiar resumen"'
        f' data-texto="{escape(resumen(p, ahora, False))}"'
        f' data-oculto="{escape(resumen(p, ahora, True))}">📋</button>'
    )


def _anillo(p: Panel) -> str:
    """El reparto de la cartera en un anillo, con la leyenda al lado."""
    # Con una sola el anillo entero no cuenta nada.
    if len(p.reparto) < 2:
        return ""
    trozos, leyenda, hecho = [], [], 0.0
    objetivo = {o.coin_id: o for o in p.objetivos}
    for i, t in enumerate(p.reparto):
        color = "otras" if t.color is None else t.color + 1
        nombre = "Otras" if t.coin_id == OTRAS else _nombre(t.coin_id)
        # r=15.915 da una vuelta de 100: así el % es directamente el trazo.
        trozos.append(
            f'<circle r="15.915" cx="21" cy="21" data-trozo="{i}" '
            f'style="--c:var(--reparto-{color})" '
            f'stroke-dasharray="{t.peso:.2f} {100 - t.peso:.2f}" '
            f'stroke-dashoffset="{25 - hecho:.2f}">'
            f"<title>{nombre}: {_pct(t.peso, signo=False)}</title></circle>"
        )
        leyenda.append(
            f'<li data-trozo="{i}" tabindex="0" style="--c:var(--reparto-{color})">'
            f"<span>{nombre}</span>"
            f"<b>{_pct(t.peso, signo=False)}</b>"
            f"{_quieres(objetivo.get(t.coin_id), p.objetivos)}</li>"
        )
        hecho += t.peso
    # Las que quieres y no tienen trozo: sin ellas no cuadra el aro de dentro.
    for o in p.objetivos:
        if o.color is None:
            leyenda.append(
                '<li class="anillo__falta" style="--c:var(--reparto-otras)">'
                f"<span>{_nombre(o.coin_id)}</span>"
                f"<b>{_pct(o.peso, signo=False)}</b>{_quieres(o, p.objetivos)}</li>"
            )
    return f"""
  <div class="anillo{" anillo--ideal" if p.objetivos else ""}">
    <div class="anillo__dibujo">
    <svg viewBox="0 0 42 42" role="img" aria-label="Qué parte es cada una">
      {"".join(trozos)}{_aro_ideal(p.objetivos)}
    </svg>
    <span class="anillo__centro" aria-hidden="true"></span>
    </div>
    {_leyenda_ideal("".join(leyenda), p)}
  </div>"""


def _aportes(p: Panel) -> str:
    lista = aportes(p.filas)
    if not lista:
        return ""
    filas = []
    for a in lista:
        tono = _tono(a.ganancia)
        mas = "+" if a.ganancia > 0 else ""
        filas.append(
            f'<li class="aporte aporte--{tono}" style="--ancho:{a.ancho:.3f}">'
            f"<span>{_nombre(a.coin_id)}</span>"
            '<span class="aporte__barra"><span></span></span>'
            f'<b class="num--{tono}">{mas}{_dinero(a.ganancia, p.moneda)}</b></li>'
        )
    return f"""
  <div class="aportes">
    <p class="aportes__titulo">Lo que gana cada una</p>
    <ul>{"".join(filas)}</ul>
  </div>"""


def _leyenda_ideal(leyenda: str, p: Panel) -> str:
    lista = f'<ul class="anillo__leyenda">{leyenda}</ul>'
    if not p.objetivos:
        return lista
    return (
        f'<div>{lista}<small class="anillo__nota">→ lo que quieres con /ideal, '
        f"y por dentro el aro fino</small>{_mover(p)}</div>"
    )


def _mover(p: Panel) -> str:
    """Lo de /rebalanceo para volver a /ideal, cuando alguna se ha ido de más."""
    if not p.rebalanceo:
        return ""
    pasos = []
    for paso in p.rebalanceo:
        vende = paso.mover < 0
        verbo = ("Vende toda" if not paso.objetivo else "Vende") if vende else "Compra"
        cuanto = _dinero(abs(paso.mover), p.moneda)
        cantidad = f'<span class="dinero">{_cantidad(paso.cantidad)}</span>'
        pasos.append(
            f'<li class="mover__{"vende" if vende else "compra"}">'
            f"{'💸' if vende else '🛒'} {verbo} <b>{cuanto}</b> de "
            f"{_nombre(paso.coin_id)} <small>{cantidad}</small></li>"
        )
    return (
        '<div class="mover" title="Como /rebalanceo: al precio de ahora y sin '
        'comisiones"><small>Para volver a tu reparto:</small>'
        f"<ul>{''.join(pasos)}</ul></div>"
    )


def _quieres(o: Objetivo | None, todos: list[Objetivo]) -> str:
    if not todos:
        return ""
    # Otras junta varias: su objetivo no sería de ninguna.
    if o is None:
        return "<i></i>"
    clase = ' class="anillo__fuera"' if o.fuera else ""
    return f"<i{clase}>→ {_pct(o.objetivo, signo=False)}</i>"


def _aro_ideal(objetivos: list[Objetivo]) -> str:
    """El reparto de /ideal en un aro fino por dentro, con los mismos colores."""
    if not objetivos:
        return ""
    aro, hecho = [], 0.0
    for o in objetivos:
        if o.objetivo <= 0:
            continue
        color = "otras" if o.color is None else o.color + 1
        aro.append(
            f'<circle class="anillo__ideal" r="10.5" cx="21" cy="21" pathLength="100" '
            f'style="--c:var(--reparto-{color})" '
            f'stroke-dasharray="{o.objetivo:.2f} {100 - o.objetivo:.2f}" '
            f'stroke-dashoffset="{25 - hecho:.2f}">'
            f"<title>{_nombre(o.coin_id)}: quieres "
            f"{_pct(o.objetivo, signo=False)}</title></circle>"
        )
        hecho += o.objetivo
    return "".join(aro)


def _cabecera(p: Panel, ahora: datetime, parado: bool) -> str:
    estado = "parado" if parado else "vivo"
    cuando = _cuando(p, ahora)
    avisos = escape(json.dumps(avisos_navegador(p), ensure_ascii=False))
    celebrar = fiesta(p.record, p.total, p.meta, ahora.astimezone().date()) or ""
    aviso = (
        '<span class="estado__texto">El bot no guarda precios desde '
        f"{cuando}. ¿Está encendido?</span>"
        if parado
        else f'<span class="estado__texto">Actualizado {cuando}</span>'
    )
    if p.total is None:
        grande = '<p class="total total--vacio">Sin cartera</p>'
        detalle = (
            '<p class="detalle">Apunta lo que tienes con <code>/compra</code> o en '
            "<code>PORTFOLIO</code> del <code>.env</code>.</p>"
        )
    else:
        grande = _total_cabecera(p)
        partes = []
        if p.ganancia is not None:
            t = _tono(p.ganancia)
            partes.append(
                f'<span class="pastilla pastilla--{t}" data-k="ganancia">'
                f"{_dinero(p.ganancia, p.moneda)} · {_pct(p.porcentaje)}</span>"
                '<span class="detalle__nota">desde que compraste</span>'
            )
        if p.al_año is not None:
            # No sale del total de arriba: lo del .env no lleva fecha y no cuenta.
            partes.append(
                f'<span class="pastilla pastilla--{_tono(p.al_año)}" '
                'title="Como /rentabilidad: solo lo apuntado con /compra y su '
                'precio, contando cuándo entró cada euro">'
                f"{_pct(p.al_año)}</span>"
                '<span class="detalle__nota">al año</span>'
            )
        if p.cambio_24h is not None:
            t = _tono(p.cambio_24h)
            # Al lado del +0,96 % quedaba raro sin signo; el menos ya lo pone _importe.
            mas = "+" if (p.dinero_24h or 0) > 0 else ""
            partes.append(
                f'<span class="pastilla pastilla--{t}" data-k="cambio">'
                f"{mas}{_dinero(p.dinero_24h, p.moneda)} · {_pct(p.cambio_24h)}</span>"
                '<span class="detalle__nota">en 24 h</span>'
            )
        if p.realizada is not None:
            mas = "+" if p.realizada > 0 else ""
            partes.append(
                f'<span class="pastilla pastilla--{_tono(p.realizada)}" '
                f'data-k="realizada">{mas}{_dinero(p.realizada, p.moneda)}</span>'
                '<span class="detalle__nota">con lo vendido</span>'
            )
        # Cada pastilla con su texto: si no, en el móvil el texto baja solo.
        pares = "".join(f'<span class="detalle__par">{x}</span>' for x in partes)
        detalle = f'<p class="detalle">{pares}</p>' if partes else ""

    return f"""
<header class="cabecera seccion" style="--i:0" data-avisos="{avisos}"
        data-fiesta="{escape(celebrar)}"
        data-a-punto="{sum(a.a_punto for a in p.alertas)}">
  <div class="cabecera__fila">
    <span class="marca">CryptoPriceTracker</span>
    <span class="cabecera__lado">
      <button class="estado estado--{estado}" type="button"
              title="Actualizar ahora (R)">
        <span class="estado__anillo"><span class="estado__punto"></span></span>{aviso}
      </button>
      <span class="botones">
        <button class="lupa" type="button"
          title="Buscar una cripto, una tarjeta o algo que hacer (/)">🔍</button>
        <button class="campana" type="button" aria-pressed="false" hidden>🔕</button>
        {_copiar(p, ahora)}
        <button class="tema" type="button" title="Claro u oscuro (T)">🌗</button>
        <button class="compacto" type="button" aria-pressed="false"
                title="Más junto (C)">🗜️</button>
        <button class="elegir" type="button" title="Elegir tarjetas (E)">🧩</button>
        <button class="tele" type="button" title="Modo tele (P)">📺</button>
        <button class="ojo" type="button" aria-pressed="false"
                title="Ocultar cifras (O)">👁</button>
      </span>
    </span>
  </div>
  <div class="cabecera__cuerpo">
    <div>
  <p class="etiqueta">Tu cartera</p>
  {grande}
  {detalle}
  {_visita(p) if p.filas else ""}
  {_hace_un_año(p)}
  {_record(p)}
  {_caida(p)}
  {_meta(p)}
  {_animo(p)}
  {_dominio(p)}
    </div>
    {_anillo(p)}
    {_aportes(p)}
  </div>
</header>"""


def _apartados(tarjetas: str) -> str:
    """Los botones para ver solo las de un tema. Uno sin ninguna tarjeta no sale."""
    hay = set(re.findall(r'data-tarjeta="([a-z]+)"', tarjetas))
    botones = "".join(
        f'<button class="apartado" type="button" data-apartado="{clave}" '
        f'aria-pressed="false">{nombre}</button>'
        for clave, (nombre, suyas) in APARTADOS.items()
        if hay.intersection(suyas)
    )
    return (
        '<nav class="apartados seccion" style="--i:1" aria-label="Tarjetas que ves">'
        '<button class="apartado" type="button" data-apartado="" '
        f'aria-pressed="true">Todo</button>{botones}</nav>'
    )


def _saltos(p: Panel) -> str:
    """La barra de abajo del móvil, para ir a cada tarjeta sin bajar a dedo."""
    saltos = [
        ("grafica", "📈", "Gráfica", True),
        ("cartera", "💼", "Cartera", bool(p.filas)),
        ("vigilo", "🔭", "Vigilo", True),
        ("alertas", "🔔", "Alertas", True),
        ("fechas", "📅", "Fechas", bool(p.fechas)),
    ]
    enlaces = "".join(
        f'<a href="#t-{clave}" data-salto="{clave}"><span aria-hidden="true">'
        f"{emoji}</span>{texto}</a>"
        for clave, emoji, texto, hay in saltos
        if hay
    )
    return f'<nav class="saltos" aria-label="Ir a">{enlaces}</nav>'


def _simbolo(coin_id: str) -> str:
    return de_id(coin_id) or coin_id.replace("-", " ").upper()


# La flecha además del color: con daltonismo, o en la foto en blanco y negro.
FLECHAS_CINTA = {"sube": "▲", "baja": "▼", "neutro": "•"}


CINTA_ANCHO, CINTA_ALTO = 44, 14


def _mini_cinta(linea: list[float], tono: str) -> str:
    """Las últimas 24 h en una rayita, entre el precio y el %."""
    d = trazo(linea, CINTA_ANCHO, CINTA_ALTO)
    if not d:
        return ""
    return (
        f'<svg class="cinta__mini cinta__mini--{tono}" '
        f'viewBox="0 0 {CINTA_ANCHO} {CINTA_ALTO}" preserveAspectRatio="none" '
        f'aria-hidden="true"><path class="cinta__area" '
        f'd="{d} L{CINTA_ANCHO},{CINTA_ALTO} L0,{CINTA_ALTO} Z"/>'
        f'<path d="{d}" vector-effect="non-scaling-stroke"/></svg>'
    )


def _cinta(p: Panel) -> str:
    """Lo que vigilas pasando arriba, como en la tele."""
    salen = cinta(p.vigiladas)
    if not salen:
        return ""

    def item(v: Vigilada, eco: bool) -> str:
        tono = _tono(v.cambio_24h)
        # Las repetidas, para llenar el ancho: el lector las leería dos veces.
        marca = ' class="cinta__eco" aria-hidden="true"' if eco else ""
        return (
            f"<li{marca}><b>{escape(_simbolo(v.coin_id))}</b>"
            f"<span>{_importe(v.precio, p.moneda)}</span>"
            f"{_mini_cinta(v.linea, tono)}"
            f'<span class="num--{tono}">{FLECHAS_CINTA[tono]} '
            f"{_pct(v.cambio_24h)}</span></li>"
        )

    vueltas = vueltas_cinta(len(salen))
    items = "".join(item(v, i > 0) for i in range(vueltas) for v in salen)
    vuelta = vueltas * len(salen) * SEGUNDOS_CINTA
    # Va dos veces: al llegar la primera a la mitad, la segunda está donde empezó.
    return f"""
<div class="cinta seccion" style="--i:0; --vuelta:{vuelta}s"
     aria-label="Lo que vigilo, en 24 h">
  <div class="cinta__ventana">
    <div class="cinta__pista">
      <ul class="cinta__tramo">{items}</ul>
      <ul class="cinta__tramo" aria-hidden="true">{items}</ul>
    </div>
  </div>
</div>"""


def _fija(p: Panel) -> str:
    """La barra de arriba del móvil, con el total, para cuando la cabecera se va."""
    if p.total is None:
        return ""
    cambio_ = (
        f'<span class="pastilla pastilla--{_tono(p.cambio_24h)}">'
        f"{_pct(p.cambio_24h)}</span>"
        if p.cambio_24h is not None
        else ""
    )
    btc = _en_btc(p)
    en_btc = f' data-en-btc="{btc}"' if btc else ""
    return (
        '<div class="fija" aria-hidden="true">'
        f'<span class="fija__que">Tu cartera</span>'
        f"<strong{en_btc}>{_dinero(p.total, p.moneda)}</strong>"
        f"{cambio_}</div>"
    )


def matiz(valor: int) -> int:
    """El tono del fondo: de rojo con miedo extremo (0) a verde con codicia
    extrema (100), pasando por el ámbar."""
    return round(valor * 1.4)


def _record(p: Panel) -> str:
    r = p.record
    # Si acaba de empezar a guardar, el récord es de hace un rato y no dice nada.
    if r is None or p.total is None:
        return ""
    if r.en_record:
        texto = "En su récord: nunca ha valido tanto"
    else:
        texto = (
            f"A {_pct(r.caida)} de su récord, "
            f"{_dinero(r.maximo, p.moneda)} el {r.cuando.astimezone():%d/%m}"
        )
    lleva = min(100.0, r.ahora / r.maximo * 100) if r.maximo > 0 else 0
    return (
        f'<div class="record" title="Lo máximo que ha valido desde el '
        f'{r.desde.astimezone():%d/%m/%Y}">'
        f'<p class="record__texto">🏔️ {texto}</p>'
        f'<span class="record__barra"><span style="width:{lleva:.1f}%"></span></span>'
        "</div>"
    )


def _caida(p: Panel) -> str:
    c = p.caida
    if c is None:
        return ""
    tramo = f"{c.cuando_pico.astimezone():%d/%m} → {c.cuando_valle.astimezone():%d/%m}"
    if c.recuperado:
        dias = max(1, (c.recuperado - c.cuando_valle).days)
        vuelta = f"volvió en {dias} {'día' if dias == 1 else 'días'}"
    else:
        vuelta = "aún no ha vuelto"
    return (
        '<p class="record__texto record__peor" title="Como /caida cartera: de un '
        'pico al valle que vino después, con lo que tienes hoy">'
        f'📉 Peor caída <b class="num--baja">{_pct(c.peor)}</b> ({tramo}), '
        f"{vuelta}</p>"
    )


def _meta(p: Panel) -> str:
    if p.meta is None or not p.total:
        return ""
    m = Meta(p.total, p.meta)
    cifra = _dinero(m.meta, p.moneda)
    if m.falta <= 0:
        texto = f"Meta de {cifra} cumplida"
    else:
        texto = f"Hacia {cifra}: faltan {_dinero(m.falta, p.moneda)}"
    return (
        '<div class="record record--meta" title="La de /meta">'
        f'<p class="record__texto">🏁 {texto} · {m.hecho:.0f} %</p>'
        f'<span class="record__barra"><span style="width:{m.hecho:.1f}%"></span></span>'
        "</div>"
    )


def _animo(p: Panel) -> str:
    if p.miedo is None:
        return ""
    emoji, nombre = miedo.nombre(p.miedo)
    return (
        '<p class="animo" title="Índice de miedo y codicia de alternative.me">'
        f'<span class="animo__punto"></span>Mercado: {emoji} {escape(nombre)} · '
        f"{p.miedo.valor}/100</p>"
    )


def _dominio(p: Panel) -> str:
    d = p.dominio
    if d is None:
        return ""
    # En puntos y no en %: de 57 a 58 es un punto, no un 1,75 %.
    cambio_ = ""
    if d.cambio is not None:
        puntos = f"{d.cambio:+.1f}".replace(".", ",")
        cambio_ = f' · <span class="num--{_tono(d.cambio)}">{puntos}</span> en 24 h'
    return (
        '<p class="animo" title="La parte de todo el mercado cripto que es bitcoin">'
        '<span class="animo__punto animo__punto--btc"></span>'
        f"<span>Bitcoin: {_pct(d.bitcoin, signo=False)} del mercado"
        f"{cambio_}</span></p>"
    )


def _fondo(p: Panel) -> str:
    clases, estilo = [], []
    if p.miedo is not None:
        clases.append("con-animo")
        estilo.append(f"--animo:{matiz(p.miedo.valor)}")
    tinte = tinte_dia(p.cambio_24h)
    if tinte:
        clases.append(f"dia-{tinte[0]}")
        estilo.append(f"--dia:{tinte[1]}")
    if not clases:
        return ""
    return f' class="{" ".join(clases)}" style="{";".join(estilo)}"'


def _altura(v: float, escala: tuple[float, float]) -> float:
    """En % desde arriba, con la misma cuenta que trazo()."""
    suelo, techo = escala
    return round(100 - (v - suelo) / (techo - suelo) * 100, 1) if techo > suelo else 50


def _pico(
    valores: list[float], i: int, arriba: bool, moneda: str, escala: tuple
) -> str:
    x = i / (len(valores) - 1) * 100
    clase = "pico" if arriba else "pico pico--abajo"
    # El desplazamiento va con x: en el borde izquierdo la cifra queda a la
    # derecha del punto y en el derecho a la izquierda, sin salirse nunca.
    return (
        f'<span class="{clase}" style="left:{x:.1f}%;--x:{x:.1f}%;'
        f'top:{_altura(valores[i], escala)}%">'
        f'<span class="pico__cifra">{_dinero(valores[i], moneda)}</span></span>'
    )


CURSOR = (
    '<span class="cursor"></span><span class="cursor__punto"></span>'
    '<span class="cursor__texto"></span>'
)


def _picos(
    valores: list[float], moneda: str, escala: tuple | None = None, extra: str = ""
) -> str:
    alto, bajo = max(valores), min(valores)
    escala = escala or (bajo, alto)
    if alto == bajo:
        punto = _pico(valores, 0, True, moneda, escala)
        return (
            f'<div class="grafica__picos grafica__picos--plana">{punto}{extra}'
            f"{CURSOR}</div>"
        )
    puntos = _pico(valores, valores.index(alto), True, moneda, escala) + _pico(
        valores, valores.index(bajo), False, moneda, escala
    )
    return f'<div class="grafica__picos">{puntos}{extra}{CURSOR}</div>'


def _es_largo(desde: datetime, hasta: datetime) -> bool:
    return hasta - desde > timedelta(days=100)


def _dia_del_punto(t: datetime, largo: bool) -> str:
    """En un año, el día con su año: la hora da igual y 19/12 saldría dos veces."""
    return f"{t.astimezone():{'%d/%m/%y' if largo else '%d/%m %H:%M'}}"


def puntos_cursor(
    puntos: list[tuple[datetime, float]],
    moneda: str,
    escala: tuple[float, float] | None = None,
    btc: list[float] | None = None,
    etiquetas: dict[int, str] | None = None,
) -> list:
    """Para el JS de la gráfica: [hora, cifra, altura en %, en bitcoin, compra o
    venta] de cada punto. Los dos últimos van a None si no hay."""
    valores = [v for _, v in puntos]
    largo = _es_largo(puntos[0][0], puntos[-1][0])
    escala = escala or (min(valores), max(valores))
    etiquetas = etiquetas or {}
    return [
        [
            _dia_del_punto(t, largo),
            _importe(v, moneda),
            _altura(v, escala),
            _importe(btc[i], moneda) if btc else None,
            etiquetas.get(i),
        ]
        for i, (t, v) in enumerate(puntos)
    ]


# Lo que pinta el JS al arrastrar por la gráfica.
MEDIDA = (
    '<span class="medida" hidden><span class="medida__texto" role="status">'
    "</span></span>"
)


def _para_medir(puntos: list[tuple[datetime, float]], moneda: str) -> str:
    """Las cifras sin formato: de "€1.234,50" no se puede restar."""
    return escape(
        json.dumps(
            {
                "simbolo": SIMBOLOS.get(moneda, moneda.upper() + " "),
                "valores": [round(v, 2) for _, v in puntos],
            },
            ensure_ascii=False,
        )
    )


def _marcas_grafica(
    marcas: list[Marca], valores: list[float], escala: tuple, moneda: str
) -> tuple[str, dict[int, str]]:
    """Los puntos de las compras y ventas, y lo que dice el cursor al pasar."""
    puntos, etiquetas = [], {}
    for m in marcas:
        # Encima de la línea muestreada: con la hora exacta quedaría flotando.
        i = round(m.x * (len(valores) - 1))
        x = i / (len(valores) - 1) * 100
        que = "compra" if m.tipo == "compra" else "venta"
        texto = f"{que} de {_cantidad(m.cantidad)} {_nombre(m.coin_id)}"
        etiquetas[i] = f"{etiquetas[i]}, {texto}" if i in etiquetas else texto
        titulo = (
            f"{texto[0].upper()}{texto[1:]} a {_importe(m.precio, moneda)}"
            f" · {m.cuando.astimezone():%d/%m}"
        )
        puntos.append(
            f'<span class="mov mov--{m.tipo}" style="left:{x:.1f}%;'
            f'top:{_altura(valores[i], escala)}%" title="{escape(titulo)}"></span>'
        )
    return "".join(puntos), etiquetas


def _leyenda(
    valores: list[float],
    btc: list[float],
    desde,
    moneda: str,
    metido: float | None,
    antes: str = "",
) -> str:
    partes = [antes] if antes else []
    if btc:
        diferencia = btc[-1] - valores[-1]
        if abs(diferencia) < 0.005:
            cuanto = "lo mismo que tienes"
        else:
            lado = "más" if diferencia > 0 else "menos"
            cuanto = f"{_dinero(abs(diferencia), moneda)} {lado} de lo que tienes"
        partes.append(
            '<span class="leyenda leyenda--btc">'
            f"Todo en bitcoin desde el {desde:%d/%m/%y}: {_dinero(btc[-1], moneda)}, "
            f"{cuanto}</span>"
        )
    if metido:
        partes.append(
            '<span class="leyenda leyenda--metido">'
            f"Lo que metiste: {_dinero(metido, moneda)}</span>"
        )
    if not partes:
        return ""
    return (
        '<p class="grafica__leyenda">'
        '<span class="leyenda leyenda--tuya">Tu cartera</span>'
        f"{''.join(partes)}</p>"
    )


def _contra_antes(p: Panel) -> str:
    """La leyenda de la línea gris: lo que hizo el tramo anterior."""
    if not p.anterior:
        return ""
    antes = cambio(p.anterior[-1][1], p.anterior[0][1])
    cuales = TITULOS_TRAMO[p.tramo].split("últim", 1)[1].split(" ", 1)[1]
    articulo = TITULOS_TRAMO[p.tramo].split(" ", 1)[0]
    return (
        '<span class="leyenda leyenda--antes">'
        f"{articulo} {cuales} de antes: {_pct(antes)}</span>"
    )


TITULOS_TRAMO = {
    "24h": "Las últimas 24 h",
    "7d": "Los últimos 7 días",
    "30d": "Los últimos 30 días",
    "90d": "Los últimos 90 días",
    LARGO: "Los últimos 12 meses",
}


def _tramo_corto(tramo: str) -> str:
    return "1 año" if tramo == LARGO else f"{tramo[:-1]} {tramo[-1]}"


def _tramos(elegido: str, hay_largo: bool = False) -> str:
    botones = "".join(
        f'<button class="tramo" type="button" data-tramo="{t}" '
        f'aria-pressed="{"true" if t == elegido else "false"}">'
        f"{_tramo_corto(t)}</button>"
        for t in TRAMOS
        # Elegido sale siempre: si no, no habría botón del que estás viendo.
        if t != LARGO or hay_largo or elegido == LARGO
    )
    return f'<div class="tramos" role="group" aria-label="Tramo">{botones}</div>'


# Una línea cualquiera que sube y baja, para la gráfica sin datos.
SILUETA = "M0,120 C60,100 90,135 150,110 S240,60 300,85 S390,130 450,90 S540,40 600,60"


def _dos_colores(y: float) -> str:
    """Los degradados que cambian de golpe en y (en % desde arriba): por encima de
    lo que metiste vas ganando, y por debajo, perdiendo."""
    # En unidades de la gráfica y no de la línea: si es plana, su caja no tiene alto.
    hasta = f'gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="0" y2="{ALTO}"'
    return f"""
      <linearGradient id="dos-linea" {hasta}>
        <stop offset="{y}%" class="dos--sube"/>
        <stop offset="{y}%" class="dos--baja"/>
      </linearGradient>
      <linearGradient id="dos-relleno" {hasta}>
        <stop offset="0" class="dos--sube dos--lejos"/>
        <stop offset="{y}%" class="dos--sube dos--cerca"/>
        <stop offset="{y}%" class="dos--baja dos--cerca"/>
        <stop offset="1" class="dos--baja dos--lejos"/>
      </linearGradient>"""


def _grafica(p: Panel) -> str:
    titulo = TITULOS_TRAMO[p.tramo]
    tramos = _tramos(p.tramo, p.hay_largo)
    if len(p.serie) < 2:
        # La silueta ocupa lo mismo que la gráfica: cuando llegan datos, no salta.
        cuerpo = (
            '<div class="esqueleto">'
            f'<svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" '
            f'aria-hidden="true"><path class="esqueleto__area" d="{SILUETA} '
            f'L{ANCHO},{ALTO} L0,{ALTO} Z"/><path class="esqueleto__linea" '
            f'd="{SILUETA}" vector-effect="non-scaling-stroke"/></svg>'
            '<p class="vacio esqueleto__texto">Aún no hay precios suficientes '
            "para dibujarla. Vuelve cuando el bot lleve un rato guardando.</p>"
            "</div>"
        )
        return _tarjeta(titulo, cuerpo, 1, "grafica", tramos, "grafica")

    puntos = muestrear(p.serie, PUNTOS_GRAFICA)
    valores = [v for _, v in puntos]
    # Si solo tienes bitcoin, las dos líneas serían la misma.
    solo_btc = all(f.coin_id == "bitcoin" for f in p.filas)
    btc = [] if solo_btc else en_bitcoin(puntos, p.serie_btc)
    metido = p.invertido or None
    antes = [v for _, v in p.anterior]
    escala = escala_grafica(valores, btc + antes, metido)
    linea = trazo(valores, ANCHO, ALTO, escala)
    area = f"{linea} L{ANCHO},{ALTO} L0,{ALTO} Z"
    linea_btc = (
        f'<path class="grafica__btc" d="{trazo(btc, ANCHO, ALTO, escala)}" '
        'vector-effect="non-scaling-stroke"/>'
        if btc
        else ""
    )
    linea_antes = ""
    if antes:
        # Puede empezar unos minutos antes o después que la tuya.
        d = trazo_en_tiempo(
            p.anterior, puntos[0][0], puntos[-1][0], ANCHO, ALTO, escala
        )
        linea_antes = (
            f'<path class="grafica__antes" d="{d}" vector-effect="non-scaling-stroke"/>'
        )
    tono = _tono(valores[-1] - (metido or valores[0]))
    desde, hasta = puntos[0][0].astimezone(), puntos[-1][0].astimezone()
    movs, etiquetas = _marcas_grafica(p.marcas_cartera, valores, escala, p.moneda)
    datos = escape(
        json.dumps(
            puntos_cursor(puntos, p.moneda, escala, btc, etiquetas),
            ensure_ascii=False,
        )
    )
    leyenda = _leyenda(valores, btc, desde, p.moneda, metido, _contra_antes(p))
    raya, etiqueta, dos, colores = "", "", "", ""
    if metido:
        y = _altura(metido, escala)
        dos, colores = " grafica--dos", _dos_colores(y)
        # El relleno, hasta la raya y no hasta abajo: es lo que ganas o pierdes.
        suelo = f"{y * ALTO / 100:.1f}"
        area = f"{linea} L{ANCHO},{suelo} L0,{suelo} Z"
        raya = (
            f'<line class="grafica__metido" x1="0" x2="{ANCHO}" y1="{y * ALTO / 100}" '
            f'y2="{y * ALTO / 100}" vector-effect="non-scaling-stroke"/>'
        )
        etiqueta = f'<span class="metido" style="top:{y}%">lo que metiste</span>'

    en_el_tramo = cambio(p.serie[-1][1], p.serie[0][1])
    png = _boton_png(p.tramo, en_el_tramo, desde, hasta, bool(btc))

    cuerpo = f"""
<div class="grafica grafica--{tono}{dos}">
  <div class="grafica__zona" data-puntos="{datos}"
       data-medir="{_para_medir(puntos, p.moneda)}">
  {_picos(valores, p.moneda, escala, MEDIDA + movs + etiqueta)}
  <svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" role="img"
       aria-label="Lo que ha valido tu cartera en los últimos días">
    <defs>
      <linearGradient id="relleno" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" class="grafica__luz"/>
        <stop offset="1" class="grafica__sombra"/>
      </linearGradient>{colores}
      <clipPath id="corte"><rect class="grafica__corte" width="{ANCHO}"
        height="{ALTO + 20}" y="-10"/></clipPath>
    </defs>
    <g clip-path="url(#corte)">
      <path class="grafica__area" d="{area}"/>
      {raya}{linea_antes}{linea_btc}
      <path class="grafica__linea" d="{linea}" vector-effect="non-scaling-stroke"/>
    </g>
  </svg>
  </div>
  <div class="grafica__fechas">
    <span>{_dia_del_punto(desde, _es_largo(desde, hasta))}</span>
    <span class="grafica__botones">
      <button class="repetir" type="button">▶ Ver cómo fue</button>{png}
      <button class="entera" type="button" hidden>⤢ Entera</button>
    </span>
    <span>{_dia_del_punto(hasta, _es_largo(desde, hasta))}</span>
  </div>
  {leyenda}{_leyenda_movs(p.marcas_cartera)}
</div>"""
    if en_el_tramo is not None:
        tono = _tono(en_el_tramo)
        titulo += f' · <span class="h2__cambio num--{tono}">{_pct(en_el_tramo)}</span>'
    return _tarjeta(titulo, cuerpo, 1, "grafica", tramos, "grafica")


def _banda(abajo: list[float], arriba: list[float]) -> str:
    """Una capa del reparto: por arriba de izquierda a derecha y vuelta por abajo."""
    paso = ANCHO / (len(arriba) - 1)

    def y(pct: float) -> str:
        return f"{ALTO * (1 - pct / 100):.1f}"

    ida = [f"{i * paso:.1f},{y(v)}" for i, v in enumerate(arriba)]
    vuelta = [f"{i * paso:.1f},{y(v)}" for i, v in reversed(list(enumerate(abajo)))]
    return f"M{' L'.join(ida)} L{' L'.join(vuelta)} Z"


def _apilada(p: Panel) -> str:
    lista = capas(p.apilada, p.reparto, PUNTOS_GRAFICA)
    if not lista:
        return ""
    bandas, leyenda = [], []
    for c in lista:
        color = "otras" if c.color is None else c.color + 1
        nombre = "Otras" if c.coin_id == OTRAS else _nombre(c.coin_id)
        de_a = f"{_pct(c.antes, signo=False)} → {_pct(c.ahora, signo=False)}"
        bandas.append(
            f'<path class="apilada__capa" style="--c:var(--reparto-{color})" '
            f'd="{_banda(c.abajo, c.arriba)}"><title>{nombre}: {de_a}</title></path>'
        )
        puntos = c.ahora - c.antes
        movido = f"{puntos:+.1f}".replace(".", ",")
        leyenda.append(
            f'<li style="--c:var(--reparto-{color})"><span>{nombre}</span>'
            f"<b>{de_a}</b>"
            f'<small class="num--{_tono(puntos)}">{movido} pts</small></li>'
        )
    desde, hasta = p.apilada[0][0].astimezone(), p.apilada[-1][0].astimezone()
    cuerpo = f"""
<div class="apilada">
  <svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" role="img"
       aria-label="Qué parte de la cartera ha sido cada una en el tramo">
    {"".join(reversed(bandas))}
  </svg>
  <div class="grafica__fechas">
    <span>{_dia_del_punto(desde, _es_largo(desde, hasta))}</span>
    <span>{_dia_del_punto(hasta, _es_largo(desde, hasta))}</span></div>
  <ul class="apilada__leyenda">{"".join(leyenda)}</ul>
  <p class="nota">Con lo que tienes hoy, así que solo cambia por lo que se mueve el
    precio de cada una. Es lo que va descolocando el reparto que querías.</p>
</div>"""
    titulo = f"Cómo se ha movido el reparto · {_tramo_corto(p.tramo)}"
    return _tarjeta(titulo, cuerpo, 2, "ancha", clave="apilada")


def _paso(clase: str, abajo: float, alto: float, i: int, nombre: str, bajo: str) -> str:
    return (
        f'<li class="cascada__paso cascada__paso--{clase}" '
        f'style="--abajo:{abajo:.3f};--alto:{alto:.3f};--i:{i}">'
        f'<span class="cascada__carril"><span class="cascada__barra"></span></span>'
        f"<b>{nombre}</b>{bajo}</li>"
    )


def _cascada(p: Panel) -> str:
    c = cascada(p.apilada)
    if c is None:
        return ""
    tramo = _tramo_corto(p.tramo)
    pasos = [
        _paso(
            "total",
            0,
            c.altura(c.antes),
            0,
            f"Hace {tramo}",
            f"<small>{_dinero(c.antes, p.moneda)}</small>",
        )
    ]
    for i, e in enumerate(c.escalones, 1):
        tono = _tono(e.puntos)
        nombre = "Otras" if e.coin_id == OTRAS else escape(_simbolo(e.coin_id))
        puntos = f"{e.puntos:+.1f}".replace(".", ",")
        mas = "+" if e.cambio >= 0 else ""
        pasos.append(
            _paso(
                tono,
                c.altura(min(e.desde, e.hasta)),
                abs(c.altura(e.hasta) - c.altura(e.desde)),
                i,
                nombre,
                f'<small class="num--{tono}">{puntos} pts</small>'
                f"<small>{mas}{_dinero(e.cambio, p.moneda)}</small>",
            )
        )
    pasos.append(
        _paso(
            "total",
            0,
            c.altura(c.ahora),
            len(pasos),
            "Ahora",
            f"<small>{_dinero(c.ahora, p.moneda)}</small>",
        )
    )
    primera = c.escalones[0]
    quien = "Otras" if primera.coin_id == OTRAS else _nombre(primera.coin_id)
    cuerpo = f"""
<p class="cascada__dice">La cartera ha ido
  <b class="num--{_tono(c.porcentaje)}">{_pct(c.porcentaje)}</b>, y lo que más ha
  empujado hacia ahí es {quien}.</p>
<ol class="cascada" style="--base:{c.altura(c.antes):.3f}"
    aria-label="Lo que ha puesto cada una en lo que ha ganado o perdido la cartera">
  {"".join(pasos)}
</ol>
<p class="nota">Como <code>/contribucion</code>: con lo que tienes hoy, así que solo
  cuenta lo que se ha movido el precio. Los puntos de todas suman el % de la
  cartera. La raya es lo que valía al principio.</p>"""
    return _tarjeta(
        f"Qué ha movido la cartera · {tramo}", cuerpo, 2, "ancha", clave="cascada"
    )


def _ratio(valor: float) -> str:
    return f"{valor:.2f}".replace(".", ",")


def _ficha(titulo: str, grande: str, debajo: str, tono: str = "") -> str:
    clase = f" riesgo__cifra--{tono}" if tono else ""
    return (
        f'<div class="riesgo__ficha"><span>{titulo}</span>'
        f'<b class="riesgo__cifra{clase}">{grande}</b><small>{debajo}</small></div>'
    )


def _riesgo(p: Panel) -> str:
    r = p.riesgo
    if r is None:
        return ""
    s, rep = r.sharpe, r.reparto
    fichas = []
    if s is None:
        fichas.append(
            _ficha(
                "Sharpe",
                "—",
                "hace falta un mes de días seguidos de tu cartera",
            )
        )
    else:
        contra = ""
        if r.sharpe_btc is not None:
            mejor = "mejor" if s.ratio > r.sharpe_btc.ratio else "peor"
            contra = f" · {mejor} que bitcoin ({_ratio(r.sharpe_btc.ratio)})"
        fichas.append(
            _ficha("Sharpe", _ratio(s.ratio), f"{s.nota}{contra}", _tono(s.ratio))
        )
        if s.sortino is not None:
            fichas.append(
                _ficha(
                    "Sortino",
                    _ratio(s.sortino),
                    "lo mismo, contando como susto solo lo que baja",
                    _tono(s.sortino),
                )
            )
        if r.calmar is not None:
            fichas.append(
                _ficha(
                    "Calmar",
                    _ratio(r.calmar.ratio),
                    f"{r.calmar.nota} (un {_pct(-r.calmar.peor, signo=False)})",
                    _tono(r.calmar.ratio),
                )
            )
        fichas.append(
            _ficha(
                "Se mueve al año",
                _pct(s.se_mueve, signo=False),
                f"y ha ido {_pct(s.gana)} en {s.contados} días",
            )
        )
    if rep.malo is not None:
        fichas.append(
            _ficha(
                "Un día malo",
                _pct(rep.malo.cambio),
                "1 de cada 20 pierdes eso o más, unos "
                f"{_dinero(rep.si_es_malo, p.moneda)}; cuando toca, de media un "
                f"{_pct(-rep.malo.de_media, signo=False)}",
                "baja",
            )
        )
    nombre = _nombre(rep.mayor)
    if rep.cuantas == 1:
        debajo = "todo lo que tienes: lo que haga, lo hace tu cartera"
    else:
        debajo = (
            f"si cae un {riesgo_.CAIDA} %, tu cartera cae un "
            f"{_pct(rep.si_cae, signo=False)}; es como tener "
            f"{f'{rep.equivalentes:.1f}'.replace('.', ',')} a partes iguales"
        )
    fichas.append(
        f'<div class="riesgo__ficha riesgo__ficha--peso" style="--peso:{rep.peso:.1f}">'
        f"<span>Lo que más pesa</span>"
        f'<b class="riesgo__cifra">{nombre} · {_pct(rep.peso, signo=False)}</b>'
        f'<span class="riesgo__barra" aria-hidden="true"><span></span></span>'
        f"<small>{debajo}</small></div>"
    )
    cuerpo = f"""
<div class="riesgo">{"".join(fichas)}</div>
<p class="nota">Como <code>/sharpe</code>, <code>/calmar</code> y
  <code>/riesgo</code>: lo que gana la cartera para lo que se mueve, con lo que tienes
  hoy y sin restar lo que daría un depósito. De 1 para arriba está bien.</p>"""
    dias = s.contados if s else sharpe_.DIAS
    return _tarjeta(f"Riesgo · {dias} d", cuerpo, 2, "ancha", clave="riesgo")


def _meses_del_año(meses: dict[int, float]) -> str:
    tope = max((abs(v) for v in meses.values()), default=0) or 1
    barras = []
    for mes in range(1, 13):
        nombre = MESES[mes - 1]
        v = meses.get(mes)
        if v is None:
            barra, titulo = "", f"{nombre.capitalize()}: sin precios"
        else:
            # Un mes casi plano se vería vacío: con un mínimo, se ve que estuvo.
            alto = max(abs(v) / tope * 100, 4)
            barra = (
                f'<span class="anual__barra anual__barra--{_tono(v)}" '
                f'style="--alto:{alto:.0f}"></span>'
            )
            titulo = f"{nombre.capitalize()}: {_pct(v)}"
        barras.append(
            f'<li class="anual__mes" title="{titulo}" style="--n:{mes}">'
            f'<span class="anual__caja">{barra}</span><small>{nombre[0]}</small></li>'
        )
    return f'<ol class="anual__meses" aria-label="Mes a mes">{"".join(barras)}</ol>'


def _anual(p: Panel) -> str:
    t = p.anual
    if t is None:
        return ""
    if t.desde:
        cuando = f"desde el {t.desde:%d/%m}, el primer día con precios"
    elif t.hasta:
        cuando = "del 1 de enero a hoy"
    else:
        cuando = "el año entero"
    total = ""
    if t.total is not None:
        total = (
            f'<p class="anual__total num--{_tono(t.total)}">{_pct(t.total)}'
            f"<small>{cuando}</small></p>"
        )
    fichas = []
    if t.mejor:
        coin_id, v = t.mejor
        fichas.append(
            _ficha("La que mejor fue", f"{_nombre(coin_id)} · {_pct(v)}", "en el año")
        )
    if t.mejor_mes:
        mes, v = t.mejor_mes
        fichas.append(
            _ficha("El mejor mes", f"{MESES[mes - 1].capitalize()} · {_pct(v)}", "")
        )
    if t.compras or t.ventas:
        compras = f"{t.compras} compra{'' if t.compras == 1 else 's'}"
        ventas = f"y {t.ventas} venta{'' if t.ventas == 1 else 's'}"
        fichas.append(_ficha("Movimientos", compras, ventas))
    if t.mejor_compra:
        coin_id, v = t.mejor_compra
        fichas.append(
            _ficha(
                "Tu mejor compra",
                f"{_nombre(coin_id)} · {_pct(v)}",
                f"{t.verdes} de {t.juzgadas} van en verde",
            )
        )
    meses = _meses_del_año(t.meses) if t.meses else ""
    cuerpo = f"""
{total}
{meses}
<div class="riesgo">{"".join(fichas)}</div>
<p class="nota">Como <code>/anual tarjeta</code>, que te la da en imagen para
  enseñarla. Sale en diciembre y en enero.</p>"""
    boton = (
        '<button class="anual__historias descargar" type="button" '
        'aria-haspopup="dialog">▶ Verlo en historias</button>'
    )
    return _tarjeta(f"Tu {t.año}", cuerpo, 1, "ancha anual", junto=boton, clave="anual")


def _historia(tipo: str, cuerpo: str) -> str:
    return f'<section class="historia historia--{tipo}">{cuerpo}</section>'


def _historias(p: Panel, hoy: date) -> str:
    """«Tu año» a pantalla completa, por pasos, como las historias del móvil. Solo
    porcentajes y cuentas: se puede enseñar sin tapar nada."""
    t = p.anual
    if t is None:
        return ""
    pasos = [
        _historia(
            "portada",
            '<p class="historia__antes">Tu año en cripto</p>'
            f'<p class="historia__enorme">{t.año}</p>'
            '<p class="historia__pie">Toca para seguir</p>',
        )
    ]
    if t.total is not None:
        cuando = "hasta hoy" if t.hasta else "el año entero"
        if t.desde:
            cuando = f"desde el {t.desde:%d/%m}"
        dice = (
            "Un año en verde." if t.total > 0 else "No fue tu año. El que viene, más."
        )
        pasos.append(
            _historia(
                "total",
                f'<p class="historia__antes">Tu cartera, {cuando}</p>'
                f'<p class="historia__enorme num--{_tono(t.total)}">'
                f"{_pct(t.total)}</p>"
                f'<p class="historia__pie">{dice}</p>',
            )
        )
    if t.meses:
        mejor = ""
        if t.mejor_mes:
            mes, v = t.mejor_mes
            mejor = (
                f'<p class="historia__pie">El mejor, <b>{MESES[mes - 1]}</b>: '
                f'<b class="num--{_tono(v)}">{_pct(v)}</b></p>'
            )
        pasos.append(
            _historia(
                "meses",
                '<p class="historia__antes">Mes a mes</p>'
                f"{_meses_del_año(t.meses)}{mejor}",
            )
        )
    if t.mejor:
        coin_id, v = t.mejor
        pasos.append(
            _historia(
                "mejor",
                '<p class="historia__antes">La que mejor fue</p>'
                f'<p class="historia__grande">{_nombre(coin_id)}</p>'
                f'<p class="historia__enorme num--{_tono(v)}">{_pct(v)}</p>',
            )
        )
    if t.compras or t.ventas:
        pasos.append(
            _historia(
                "movimientos",
                '<p class="historia__antes">Este año apuntaste</p>'
                '<div class="historia__cuentas">'
                f'<p><b class="historia__enorme">{t.compras}</b>'
                f"<span>compra{'' if t.compras == 1 else 's'}</span></p>"
                f'<p><b class="historia__enorme">{t.ventas}</b>'
                f"<span>venta{'' if t.ventas == 1 else 's'}</span></p></div>",
            )
        )
    if t.mejor_compra:
        coin_id, v = t.mejor_compra
        pasos.append(
            _historia(
                "compra",
                '<p class="historia__antes">Tu mejor compra</p>'
                f'<p class="historia__grande">{_nombre(coin_id)}</p>'
                f'<p class="historia__enorme num--{_tono(v)}">{_pct(v)}</p>'
                f'<p class="historia__pie">{t.verdes} de {t.juzgadas} de tus compras '
                "del año van en verde</p>",
            )
        )
    # En diciembre el año aún no ha acabado; en enero ya es el pasado.
    adios = f"¡Feliz {t.año + 1}!" if hoy.year == t.año else f"Así fue tu {t.año}"
    pasos.append(
        _historia(
            "fin",
            f'<p class="historia__grande">{adios}</p>'
            '<p class="historia__pie">Nos vemos el año que viene.</p>'
            '<p class="historia__botones"><button class="historias__otra descargar" '
            'type="button">↺ Otra vez</button><button class="historias__fin '
            'descargar" type="button">Cerrar</button></p>',
        )
    )
    barras = "<span><i></i></span>" * len(pasos)
    return f"""
<dialog class="historias" aria-label="Tu {t.año} en historias" tabindex="-1">
  <div class="historias__barras" aria-hidden="true">{barras}</div>
  <button class="historias__cerrar" type="button" aria-label="Cerrar">✕</button>
  {"".join(pasos)}
  <p class="historias__ayuda">← → para moverte · espacio para parar</p>
</dialog>"""


def datos_banco(p: Panel) -> dict:
    """Lo que necesita el JS para rehacer el depósito con otro interés."""
    b = p.banco
    return {
        "simbolo": SIMBOLOS.get(p.moneda, p.moneda.upper() + " "),
        "vale": round(b.contra.real, 2),
        "flujos": [[round(años, 4), round(dinero, 2)] for años, dinero in b.flujos],
    }


def _banco(p: Panel) -> str:
    b = p.banco
    if b is None:
        return ""
    empate = b.contra.empate
    if empate is None:
        al_año = ""
    elif empate <= 0:
        al_año = (
            '<p class="banco__empate">Perdiendo, hasta debajo del colchón '
            "estaría mejor.</p>"
        )
    else:
        al_año = (
            '<p class="banco__empate">Para empatar, el depósito tendría que dar un '
            f"<b>{_pct(empate, signo=False)}</b> al año.</p>"
        )
    datos = escape(json.dumps(datos_banco(p)))
    cuerpo = f"""
<label class="plan__mando banco__mando"><span>En un depósito al
    <b class="plan__ver num" data-banco-ver></b></span>
  <input type="range" data-banco-tipo min="0.5" max="10" step="0.5"
         value="{deposito_.TIPO:g}" aria-label="Interés del depósito al año"></label>
<p class="banco__dice" aria-live="polite"></p>
<div class="banco__barras">
  <div class="banco__fila banco__fila--tuya"><span>Tu cartera</span>
    <span class="banco__barra"><span></span></span><b class="num"></b></div>
  <div class="banco__fila banco__fila--deposito"><span>El depósito</span>
    <span class="banco__barra"><span></span></span><b class="num"></b></div>
</div>
{al_año}
<p class="nota">Como <code>/deposito</code>: el mismo dinero, en las mismas fechas y
  sacando lo mismo al vender. Sin impuestos ni en uno ni en otro, y solo lo apuntado
  con precio.</p>"""
    return f"""
<section class="tarjeta seccion banco" style="--i:2" data-banco="{datos}"
         id="t-banco" data-tarjeta="banco">
  {ASA}<h2>{_plegable("banco", "¿Le gana al banco?")}</h2>
  {cuerpo}
</section>"""


def _duelo(barras: list[tuple[str, float, str]], moneda: str) -> str:
    """Dos cantidades en barras, para ver cuál gana. (nombre, valor, clase)"""
    techo = max(valor for _, valor, _ in barras) or 1
    filas = "".join(
        f'<div class="fantasma__barra fantasma__barra--{clase}" '
        f'style="--hecho:{valor / techo * 100:.1f}"><span>{nombre}</span>'
        '<span class="fantasma__raya" aria-hidden="true"><span></span></span>'
        f'<b class="num">{_dinero(valor, moneda)}</b></div>'
        for nombre, valor, clase in barras
    )
    return f'<div class="fantasma__barras duelo">{filas}</div>'


def _contra_btc(p: Panel) -> str:
    c = p.contra_btc
    if c is None:
        return ""
    # Menos de un céntimo son restos de los decimales.
    if abs(c.diferencia) < 0.01:
        dice = "Vas <b>igual que bitcoin</b>."
    else:
        quien = "Le ganas a bitcoin" if c.diferencia > 0 else "Bitcoin te gana"
        dice = (
            f'{quien} por <b class="num--{_tono(c.diferencia)}">'
            f"{_dinero(abs(c.diferencia), p.moneda)}</b> ({_pct(c.ventaja)})."
        )
    barras = [("Lo que compraste", c.real, "tuya"), ("Todo en bitcoin", c.btc, "btc")]
    fuera = ""
    if c.fuera:
        cuantos = (
            "1 movimiento no cuenta"
            if c.fuera == 1
            else f"{c.fuera} movimientos no cuentan"
        )
        fuera = f" {cuantos}: sin precio o sin bitcoin guardado de ese día."
    cuerpo = f"""
<p class="histo__hoy">{dice}</p>
{_duelo(barras, p.moneda)}
<p class="nota">Como <code>/vsbtc</code>: el mismo dinero en las mismas fechas, desde el
  {c.desde.astimezone():%d/%m/%Y}. Serían
  <span class="dinero">{_cantidad(c.sats)}</span> BTC.{fuera}</p>"""
    return _tarjeta("¿Le gana a bitcoin?", cuerpo, 2, clave="contrabtc")


def _inflacion(p: Panel) -> str:
    i = p.inflacion
    if i is None:
        return ""
    if abs(i.diferencia) < 0.01:
        dice = "Vas <b>justo igual</b> que los precios."
    else:
        cuanto = "más" if i.diferencia > 0 else "menos"
        dice = (
            f'Puedes comprar un <b class="num--{_tono(i.diferencia)}">'
            f"{_pct(abs(i.de_verdad), signo=False)} {cuanto}</b> que entonces."
        )
    barras = [
        ("Lo que vale", i.vale, "tuya"),
        ("Para empatar", i.necesario, "btc"),
    ]
    cuerpo = f"""
<p class="histo__hoy">{dice}</p>
{_duelo(barras, p.moneda)}
<p class="nota">Como <code>/inflacion</code>: desde tu primera compra
  ({i.desde.astimezone():%m/%Y}) los precios en España han
  {"subido" if i.subida > 0 else "bajado"} un {_pct(abs(i.subida), signo=False)}. Con el
  IPCA de Eurostat hasta {i.hasta:%m/%Y}.</p>"""
    return _tarjeta("¿Le gana a los precios?", cuerpo, 2, clave="inflacion")


def _abanico(p: Panel) -> str:
    a = p.abanico
    if a is None:
        return ""
    f = a.futuro
    # Acaba en lo que vale ahora, que es donde nace el abanico, no en el cierre de ayer.
    pasado = [v for _, v in a.pasado] + [f.valor]
    suelo = min(pasado + [abajo for abajo, _ in a.casi_seguro])
    techo = max(pasado + [arriba for _, arriba in a.casi_seguro])
    escala = (suelo, techo)
    mitad = ANCHO / 2

    def y(v: float) -> str:
        return f"{_altura(v, escala) * ALTO / 100:.1f}"

    def zona(banda: list[tuple[float, float]]) -> str:
        paso = mitad / (len(banda) - 1)
        ida = [
            f"{mitad + i * paso:.1f},{y(arriba)}" for i, (_, arriba) in enumerate(banda)
        ]
        vuelta = [
            f"{mitad + i * paso:.1f},{y(abajo)}"
            for i, (abajo, _) in reversed(list(enumerate(banda)))
        ]
        return f"M{' L'.join(ida)} L{' L'.join(vuelta)} Z"

    antes = trazo(pasado, mitad, ALTO, escala)
    hoy = y(f.valor)
    desde = a.pasado[0][0]
    hasta = a.pasado[-1][0] + timedelta(days=f.dias)
    al_dia = f"{f.al_dia:.1f}".replace(".", ",")

    def entre(banda: tuple[float, float]) -> str:
        return f"{_dinero(banda[0], p.moneda)} y {_dinero(banda[1], p.moneda)}"

    cuerpo = f"""
<div class="abanico">
  <svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" role="img"
       aria-label="Entre qué cifras puede estar tu cartera dentro de {f.dias} días">
    <line class="abanico__hoy" x1="{mitad}" x2="{mitad}" y1="0" y2="{ALTO}"
          vector-effect="non-scaling-stroke"/>
    <line class="abanico__igual" x1="{mitad}" x2="{ANCHO}" y1="{hoy}" y2="{hoy}"
          vector-effect="non-scaling-stroke"/>
    <g class="abanico__cono">
      <path class="abanico__casi" d="{zona(a.casi_seguro)}"/>
      <path class="abanico__probable" d="{zona(a.probable)}"/>
    </g>
    <path class="abanico__antes" d="{antes}" vector-effect="non-scaling-stroke"/>
  </svg>
  <div class="grafica__fechas"><span>{desde:%d/%m}</span><span>hoy</span>
    <span>{hasta:%d/%m}</span></div>
</div>
<ul class="abanico__dice">
  <li class="abanico__dice--probable"><span>2 de cada 3 veces</span>
    <b class="num">entre {entre(f.probable)}</b></li>
  <li class="abanico__dice--casi"><span>9 de cada 10</span>
    <b class="num">entre {entre(f.casi_seguro)}</b></li>
</ul>
<p class="nota">Como <code>/futuro</code>: tu cartera se mueve un {al_dia} % al día
  (con {f.contados} días). No dice si sube o baja, solo cuánto suele moverse.</p>"""
    return _tarjeta(f"Dentro de {f.dias} días", cuerpo, 2, "ancha", clave="abanico")


def _equilibrio(p: Panel) -> str:
    e = p.equilibrio
    if e is None:
        return ""
    filas = []
    for c in e.criptos:
        if abs(c.falta) < IGUAL:
            # Las estables suelen quedarse aquí: ni le falta ni gana.
            hecho, dice, tono = 100, "justo en lo que le costó", "neutro"
        elif c.falta > 0:
            # Lo que lleva andado hacia su precio medio: a 150 de 300, la mitad.
            hecho = c.precio / c.medio * 100
            dice = f"le falta un {_pct(c.falta, signo=False)}"
            tono = "baja"
        else:
            hecho = 100
            dice = f"ya gana: podría bajar un {_pct(-c.falta, signo=False)}"
            tono = "sube"
        filas.append(
            f'<li class="equilibrio__fila equilibrio__fila--{tono}" '
            f'style="--hecho:{hecho:.1f}">'
            f"<b>{_nombre(c.coin_id)}</b>"
            f'<span class="equilibrio__dice num">{dice}</span>'
            f"<small>sale sin perder a {_importe(c.medio, p.moneda)} · "
            f"hoy {_importe(c.precio, p.moneda)}</small>"
            '<span class="equilibrio__barra" aria-hidden="true"><span></span>'
            f"</span>{_extremos(c, tono, p.moneda)}</li>"
        )
    if e.total is None:
        total = ""
    elif abs(e.total) < IGUAL:
        total = "Todo junto está justo en lo que te costó."
    elif e.total > 0:
        total = (
            f"Todo junto tendría que subir un {_pct(e.total, signo=False)} "
            "para que dejes de perder."
        )
    else:
        total = (
            f"Todo junto ya ganas: podría bajar un {_pct(-e.total, signo=False)} "
            "y seguirías sin perder."
        )
    total += _extremos_juntos(e.total)
    sin = ""
    if e.sin_coste:
        nombres = ", ".join(_nombre(c) for c in e.sin_coste)
        sin = f" No sé lo que te costó {nombres}, así que no sale."
    cuerpo = f"""
<ol class="equilibrio">{"".join(filas)}</ol>
<p class="nota">{total}{sin} Como <code>/equilibrio</code>: con tu precio medio, de la
  que más lejos está a la que menos.</p>"""
    return _tarjeta("Para dejar de perder", cuerpo, 2, clave="equilibrio")


def _gratis(p: Panel) -> str:
    if not p.gratis:
        return ""
    filas = []
    for g in p.gratis:
        if g.ya:
            hecho, tono = 100, "sube"
            dice = "ya te sale gratis"
            debajo = "con lo que vendiste ya sacaste lo que metiste"
        elif g.llega:
            hecho, tono = g.parte, "sube"
            dice = f"vende un {_pct(g.parte, signo=False)}"
            queda = g.cantidad * g.precio - g.metido
            debajo = (
                f'<span class="dinero">{_cantidad(g.vender)}</span> para sacar '
                f"{_dinero(g.metido, p.moneda)} y te quedan "
                f"{_dinero(queda, p.moneda)} gratis"
            )
        else:
            # No llega ni vendiéndola toda: la barra es lo que sacarías.
            hecho, tono = g.cantidad * g.precio / g.metido * 100, "baja"
            dice = f"aún no: le falta un {_pct(g.falta, signo=False)}"
            debajo = (
                f"toda junta da {_dinero(g.cantidad * g.precio, p.moneda)} de "
                f"{_dinero(g.metido, p.moneda)}; a {_importe(g.objetivo, p.moneda)} "
                "llegaría"
            )
        filas.append(
            f'<li class="equilibrio__fila equilibrio__fila--{tono}" '
            f'style="--hecho:{hecho:.1f}">'
            f"<b>{_nombre(g.coin_id)}</b>"
            f'<span class="equilibrio__dice num">{dice}</span>'
            f"<small>{debajo}</small>"
            '<span class="equilibrio__barra" aria-hidden="true"><span></span>'
            "</span></li>"
        )
    cuerpo = f"""
<ol class="equilibrio">{"".join(filas)}</ol>
<p class="nota">Como <code>/gratis</code>: lo que vender para recuperar lo que
  metiste, contando lo que ya sacaste vendiendo, y quedarte lo demás sin haber
  puesto nada. Sin Hacienda: con <code>/gratis btc</code> te lo dice con ella.</p>"""
    return _tarjeta("Salir gratis", cuerpo, 2, clave="gratis")


def _fantasma(p: Panel) -> str:
    f = p.fantasma
    if f is None:
        return ""
    m = p.moneda
    filas = []
    for h in f.huecos:
        if h.vale is None:
            dice, tono = "sin precio guardado", "neutro"
        else:
            cambio = (h.vale / h.invertido - 1) * 100 if h.invertido else None
            dice = f"{_importe(h.vale, m)} · {_pct(cambio)}"
            tono = _tono(cambio)
        filas.append(
            f'<li class="fantasma__fila"><b>{_nombre(h.coin_id)}</b>'
            f'<span class="num num--{tono}">{dice}</span>'
            f"<small>metiste {_importe(h.invertido, m)}</small></li>"
        )
    filas.append(
        '<li class="fantasma__fila fantasma__fila--caja"><b>Sin invertir</b>'
        f'<span class="num">{_importe(f.caja, m)}</span></li>'
    )

    if f.valor is None:
        arriba = (
            '<p class="fantasma__total">Me falta el precio de alguna: sin total.</p>'
        )
    else:
        arriba = (
            f'<p class="fantasma__total"><b class="num">{_importe(f.valor, m)}</b> '
            f'<span class="num num--{_tono(f.cambio)}">{_pct(f.cambio)}</span> '
            f"de {_importe(f.importe, m)}</p>"
        )
    comparacion = ""
    if f.valor is not None and f.en_bitcoin is not None:
        techo = max(f.valor, f.en_bitcoin, f.importe)
        barras = [
            ("Tu fantasma", f.valor, f.cambio, "tuya"),
            ("Todo en bitcoin", f.en_bitcoin, f.cambio_bitcoin, "btc"),
        ]
        comparacion = (
            '<div class="fantasma__barras">'
            + "".join(
                f'<div class="fantasma__barra fantasma__barra--{clase}" '
                f'style="--hecho:{valor / techo * 100:.1f}"><span>{nombre}</span>'
                '<span class="fantasma__raya" aria-hidden="true"><span></span></span>'
                f'<b class="num num--{_tono(cambio)}">{_pct(cambio)}</b></div>'
                for nombre, valor, cambio, clase in barras
            )
            + "</div>"
        )
        veredicto = {
            "gana": "Le ganas a no hacer nada con bitcoin.",
            "pierde": "No hacer nada con bitcoin te habría ido mejor.",
            "igual": "Vas igual que si no hubieras hecho nada con bitcoin.",
        }.get(f.contra_bitcoin or "", "")
        if veredicto:
            comparacion += f'<p class="fantasma__veredicto">{veredicto}</p>'
    veces = "operación" if f.operaciones == 1 else "operaciones"
    cuerpo = f"""
{arriba}
{comparacion}
<ul class="fantasma">{"".join(filas)}</ul>
<p class="nota">Como <code>/fantasma</code>: dinero de mentira desde el
  {f.inicio.astimezone():%d/%m/%Y}, con {f.operaciones} {veces}. Con los últimos
  precios guardados, sin consultar nada.</p>"""
    return _tarjeta("Tu cartera fantasma", cuerpo, 2, clave="fantasma")


def _salirse(p: Panel) -> str:
    s = p.salirse
    if s is None:
        return ""
    d = s.dias
    filas = [
        ("Aguantando", d.total),
        (f"Sin sus {len(d.mejores)} mejores días", d.sin_mejores),
        ("Sin los 5 peores", d.sin_peores),
    ]
    tope = max(abs(v) for _, v in filas) or 1
    barras = "".join(
        f'<div class="salirse__fila salirse__fila--{_tono(v)}" '
        f'style="--hecho:{abs(v) / tope * 50:.1f}"><span>{nombre}</span>'
        '<span class="salirse__eje" aria-hidden="true"><span></span></span>'
        f'<b class="num num--{_tono(v)}">{_pct(v)}</b></div>'
        for nombre, v in filas
    )
    dias = "".join(
        f"<li><span>{m.dia:%d/%m/%y}</span>"
        f'<b class="num num--sube">{_pct(m.cambio)}</b></li>'
        for m in d.mejores
    )
    cuesta = d.total - d.sin_mejores
    cuerpo = f"""
<div class="salirse">{barras}</div>
<p class="salirse__dice">Perderte solo {len(d.mejores)} días de {d.dias} te habría
  costado <b class="num">{f"{cuesta:.1f}".replace(".", ",")}</b> puntos.</p>
<ol class="salirse__dias">{dias}</ol>
<p class="nota">Como <code>/mejoresdias</code>: {_nombre(s.coin_id)} desde el
  {s.desde:%d/%m/%Y}, con lo guardado. Los mejores días suelen caer pegados a los
  peores: quien se sale a esperar que pase el susto se los pierde.</p>"""
    return _tarjeta("Lo que cuesta salirse", cuerpo, 2, clave="salirse")


def _extremos(c, tono: str, moneda: str) -> str:
    """Debajo de la barra, a qué precio dobla y a cuál pierde la mitad."""
    if tono == "neutro":
        # Una estable no va a doblar nunca, sobra.
        return ""
    d = doble_.Doble(c.coin_id, c.precio, c.medio)
    m = mitad_.Mitad(c.coin_id, c.precio, c.medio)
    sube = (
        "ya lo has doblado"
        if d.falta <= 0
        else f"dobla a {_importe(d.objetivo, moneda)} (+{_pct(d.falta, signo=False)})"
    )
    baja = (
        "ya ha perdido más de la mitad"
        if m.aguanta <= 0
        else f"la mitad a {_importe(m.objetivo, moneda)} "
        f"(−{_pct(m.aguanta, signo=False)})"
    )
    return (
        f'<small class="equilibrio__extremos"><span>{sube}</span> · '
        f"<span>{baja}</span></small>"
    )


def _extremos_juntos(falta: float | None) -> str:
    sube, baja = doble_.junto(falta), mitad_.junto(falta)
    if sube is None or baja is None:
        return ""
    if sube <= 0:
        primero = " Ya has doblado lo que metiste"
    else:
        primero = f" Para doblarlo todo, un {_pct(sube, signo=False)} más"
    if baja <= 0:
        return f"{primero}, y ya has perdido más de la mitad."
    return f"{primero}; perderías la mitad si baja un {_pct(baja, signo=False)}."


def _jugada(j: Jugada, moneda: str) -> str:
    c = j.compra
    return (
        f'<li class="podio__fila"><b>{_nombre(c.coin_id)}</b>'
        f'<span class="podio__pct num--{_tono(j.cambio)}">{_pct(j.cambio)}</span>'
        f"<small>{c.cuando.astimezone():%d/%m/%y} · {_dinero(c.coste, moneda)} → "
        f"{_dinero(j.hoy, moneda)}</small></li>"
    )


def _podio(p: Panel) -> str:
    if p.podio is None:
        return ""
    lados = [
        ("Las mejores", p.podio.mejores),
        ("Las peores", p.podio.peores),
    ]
    columnas = "".join(
        f'<div><h3 class="podio__lado">{titulo}</h3><ol class="podio">'
        f"{''.join(_jugada(j, p.moneda) for j in lista)}</ol></div>"
        for titulo, lista in lados
    )
    cuerpo = f"""
<div class="podio__lados">{columnas}</div>
<p class="nota">Como <code>/pelotazo</code>: lo que valdría hoy cada compra, la hayas
  vendido o no, contra lo que pagaste.</p>"""
    return _tarjeta("Tus mejores y peores compras", cuerpo, 2, clave="podio")


def _kelly(p: Panel) -> str:
    k = p.kelly
    if k is None:
        return ""
    ventas = k.ganadas + k.perdidas
    if k.fraccion is None:
        dice = (
            "<b>No has perdido en ninguna</b>, y así la cuenta diría que lo metas "
            "todo. No te lo creas: aún no te ha tocado perder."
        )
    elif k.fraccion <= 0:
        dice = (
            '<b class="num--baja">No metas nada</b>: con estos resultados, lo que '
            "pierdes pesa más que lo que ganas."
        )
    else:
        dice = (
            f"Un <b>{_pct(k.mitad, signo=False)}</b> de tu dinero para cripto en cada "
            "compra."
        )
    medias = ""
    if k.ganadas:
        medias += (
            f'<li><b class="num--sube">{_pct(k.media_gana)}</b> de media cuando '
            "ganas</li>"
        )
    if k.perdidas:
        medias += (
            f'<li><b class="num--baja">{_pct(-k.media_pierde)}</b> de media cuando '
            "pierdes</li>"
        )
    entera = ""
    if k.fraccion is not None and k.fraccion > 0:
        entera = (
            f" La cuenta entera da un {_pct(k.fraccion, signo=False)}, pero con muchos "
            "bandazos: se usa la mitad."
        )
    cuerpo = f"""
<p class="histo__hoy">{dice}</p>
<div class="kelly__barra" aria-hidden="true">
  <span style="width:{k.acierto:.1f}%"></span></div>
<p class="kelly__acierto">{k.ganadas} de {ventas} ventas con ganancia</p>
<ul class="kelly__medias">{medias}</ul>
<p class="nota">Como <code>/kelly</code>: sale de lo que aciertas y de lo que ganas y
  pierdes cada vez.{entera} Son tus ventas de antes, no un consejo.</p>"""
    return _tarjeta("Cuánto meter en cada compra", cuerpo, 2, clave="kelly")


def _vendido(p: Panel) -> str:
    a = p.vendido
    if a is None:
        return ""
    tope = max(max(v.cobrado, v.hoy) for v in a.vendidas) or 1
    filas = []
    for v in a.vendidas:
        # Al revés que en el resto: que hoy te den más es lo que duele.
        tono = _tono(-v.diferencia)
        filas.append(
            f'<li class="vendido__fila"><b>{_nombre(v.coin_id)}</b>'
            f'<span class="vendido__dif num num--{tono}">'
            f"{'+' if v.diferencia > 0 else ''}{_dinero(v.diferencia, p.moneda)}</span>"
            f'<span class="vendido__barra" style="--hecho:{v.cobrado / tope * 100:.1f}'
            f'"><span></span><small>Te dieron {_dinero(v.cobrado, p.moneda)}</small>'
            "</span>"
            f'<span class="vendido__barra vendido__barra--hoy" '
            f'style="--hecho:{v.hoy / tope * 100:.1f}"><span></span>'
            f"<small>Hoy, {_dinero(v.hoy, p.moneda)} por "
            f"{_cantidad(v.cantidad)}</small></span></li>"
        )
    total = _dinero(abs(a.total), p.moneda)
    if a.total > 0:
        dice = f"Si no hubieras vendido, hoy tendrías <b>{total} más</b>."
    else:
        dice = f"Bien vendido: hoy te darían <b>{total} menos</b>."
    fuera = ""
    if a.sin_datos:
        cuantas = "una venta" if a.sin_datos == 1 else f"{a.sin_datos} ventas"
        fuera = f" No cuento {cuantas}: sin lo que te dieron o sin precio guardado."
    cuerpo = f"""
<p class="vendido__dice">{dice}</p>
<ol class="vendido">{"".join(filas)}</ol>
<p class="nota">Como <code>/arrepentido</code>: lo vendido de cada una junto, con el
  último precio guardado.{fuera}</p>"""
    return _tarjeta("Lo que vendiste", cuerpo, 2, clave="vendido")


# Por debajo de esto, que se mueva algo más o menos que antes es el baile normal.
CAMBIO_MENEO = 20


def _meneo(p: Panel) -> str:
    if not p.meneos:
        return ""
    mas = p.meneos[0].pct
    filas = []
    for m in p.meneos:
        antes = ""
        if m.cambio is not None and abs(m.cambio) >= CAMBIO_MENEO:
            antes = (
                " · más que hace dos semanas"
                if m.cambio > 0
                else " · menos que hace dos semanas"
            )
        filas.append(
            f'<li class="meneo__fila" style="--hecho:{m.pct / mas * 100:.1f}">'
            f"<b>{_nombre(m.coin_id)}</b>"
            f'<span class="meneo__dice num">± {_pct(m.pct, signo=False)} al día</span>'
            f"<small>unos {_dinero(m.dinero, p.moneda)} de lo tuyo{antes}</small>"
            '<span class="meneo__barra" aria-hidden="true"><span></span></span></li>'
        )
    cuerpo = f"""
<ol class="meneo">{"".join(filas)}</ol>
<p class="nota">Lo que se mueve en un día normal, como <code>/atr</code>: la media de
  14 días de lo que va de lo más alto a lo más bajo. La barra es contra la que más se
  mueve.</p>"""
    return _tarjeta("Cuánto se mueve cada una", cuerpo, 2, clave="meneo")


# Más trozos no se distinguen en la barra: el resto va junto al final.
TROZOS_LOTES = 8


def _lotes(p: Panel) -> str:
    if not p.lotes:
        return ""
    criptos = []
    for c in p.lotes:
        vivos, total = c.lotes.vivos, c.lotes.cantidad
        trozos = []
        for i, v in enumerate(vivos[:TROZOS_LOTES]):
            tono = "neutro" if v.ganancia is None else _tono(v.ganancia)
            fecha = f"del {v.cuando.astimezone():%d/%m/%Y}" if v.cuando else "del .env"
            a_cuanto = (
                f" a {_importe(v.precio_compra, p.moneda)}" if v.precio_compra else ""
            )
            pct = f", {_pct(v.porcentaje)}" if v.porcentaje is not None else ""
            primero = " (sale primero)" if i == 0 else ""
            titulo = f"{_cantidad(v.cantidad)} {fecha}{a_cuanto}{pct}{primero}"
            trozos.append(
                f'<span class="lotes__trozo lotes__trozo--{tono}" '
                f'style="flex-grow:{v.cantidad / total * 1000:.0f}" '
                f'title="{escape(titulo)}"></span>'
            )
        if len(vivos) > TROZOS_LOTES:
            resto = sum(v.cantidad for v in vivos[TROZOS_LOTES:])
            trozos.append(
                '<span class="lotes__trozo lotes__trozo--resto" '
                f'style="flex-grow:{resto / total * 1000:.0f}" '
                f'title="y {len(vivos) - TROZOS_LOTES} compras más"></span>'
            )
        primero = vivos[0]
        if len(vivos) == 1:
            sale = "Todo de una compra" if primero.cuando else "Todo es lo del .env"
        elif primero.cuando is None:
            sale = "Sale primero lo del .env"
        else:
            sale = f"Sale primero la compra del {primero.cuando.astimezone():%d/%m/%Y}"
        if primero.porcentaje is not None:
            sale += f", que va {_pct(primero.porcentaje)}"
        if c.ganancia is None:
            vender = "no sé lo que te costó todo"
        elif abs(c.ganancia) < 0.005:
            vender = "vendiéndola entera, ni ganas ni pierdes"
        else:
            vender = f"vendiéndola entera, {_dinero(c.ganancia, p.moneda)}"
            if c.hacienda is None:
                pass
            elif c.hacienda >= 0.005:
                vender += f" y a Hacienda {_dinero(c.hacienda, p.moneda)}"
            elif c.hacienda <= -0.005:
                # Con pérdida baja lo que pagas por lo que ya ganaste este año.
                vender += (
                    f" y pagarías {_dinero(-c.hacienda, p.moneda)} menos a Hacienda"
                )
            else:
                vender += " y nada a Hacienda"
        cuantos = [f"{len(vivos)} compra{'s' if len(vivos) != 1 else ''}"]
        if len(vivos) > 1:
            cuantos += [
                f"{n} en {color}"
                for n, color in ((c.lotes.verdes, "verde"), (c.lotes.rojos, "rojo"))
                if n
            ]
        criptos.append(
            f'<li><div class="lotes__cabeza"><b>{_nombre(c.lotes.coin_id)}</b>'
            f"<small>{' · '.join(cuantos)}</small></div>"
            f'<div class="lotes__barra" role="img" aria-label="{escape(sale)}">'
            f"{''.join(trozos)}</div>"
            f'<p class="lotes__dice">{sale}; {vender}.</p></li>'
        )
    cuerpo = f"""
<ol class="lotes">{"".join(criptos)}</ol>
<p class="nota">Como <code>/lotes</code> y <code>/sivendo</code>: cada trozo es lo
  que te queda de una compra, de la primera que saldría al vender a la última. Lo
  de Hacienda cuenta lo que ya llevas este año y vendiendo solo esa.</p>"""
    return _tarjeta("Si vendieras hoy", cuerpo, 2, clave="lotes")


def _ahorrar(p: Panel, hoy: date) -> str:
    c = p.ahorrar
    if c is None:
        return ""
    filas = "".join(
        f"""
<li class="fila fila--alerta">
  <div class="fila__nombre">
    <strong>{_nombre(v.coin_id)}</strong>
    <small>vende {"todo, " if v.todo else ""}<span class="dinero">\
{_cantidad(round(v.cantidad, 8))}</span> a {_importe(v.precio, p.moneda)}</small>
  </div>
  <span class="num num--baja">{_dinero(-v.perdida, p.moneda)}\
<small>de pérdida</small></span>
</li>"""
        for v in c.ventas
    )
    dias = (date(c.año + 1, 1, 1) - hoy).days
    plazo = "Queda 1 día" if dias == 1 else f"Quedan {dias} días"
    menos = ""
    if c.restado:
        menos = f", menos {_dinero(c.restado, p.moneda)} que perdiste otros años"
    queda = ""
    if c.queda >= 0.01:
        queda = f" Seguirías tributando por {_dinero(c.queda, p.moneda)}."
    avisos = []
    if c.sin_mirar:
        nombres = ", ".join(_nombre(coin_id) for coin_id in c.sin_mirar)
        avisos.append(f"De {nombres} me falta el precio o lo que te costó.")
    if c.sin_datos:
        ventas = "1 venta" if c.sin_datos == 1 else f"{c.sin_datos} ventas"
        avisos.append(f"No cuento {ventas} de este año: les falta el precio.")
    cuerpo = f"""
<p class="ahorrar__total"><b>{_dinero(c.ahorro, p.moneda)}</b> menos a Hacienda</p>
<p class="nota comisiones">Este año llevas ganado vendiendo
  <b>{_dinero(c.ganancia, p.moneda)}</b>{menos}: le tocarían unos
  <b>{_dinero(c.antes, p.moneda)}</b>. Si vendes esto en pérdidas, se restan.{queda}</p>
<ul class="lista">{filas}</ul>
<p class="nota">{plazo}: tiene que ser antes del 1 de enero. Como
  <code>/compensar</code>: orientativo, con FIFO, al precio de ahora y sin comisiones.
  Si vas a recomprar enseguida, pregúntale antes a tu gestor: Hacienda puede no
  admitir esa pérdida. {" ".join(avisos)}</p>"""
    return _tarjeta(
        "Lo que puedes ahorrar en Hacienda", cuerpo, 2, "ancha", clave="ahorrar"
    )


HUMORES = {
    "miedo": "😟 Con miedo",
    "codicia": "😏 Con codicia",
    "neutral": "😐 Neutral",
}


def _compras(p: Panel) -> str:
    c = p.compras
    if c is None:
        return ""
    fichas, dicen = [], []
    t = c.timing
    if t is not None:
        n = len(t.compras)
        menos = "menos" if t.ahorro >= 0 else "más"
        fichas.append(
            _ficha(
                "Contra los días de alrededor",
                _pct(t.ahorro),
                f"pagaste un {_pct(abs(t.ahorro), signo=False)} {menos} que un día "
                f"cualquiera · {t.baratas} de {n} más baratas",
                _tono(t.ahorro),
            )
        )
        if t.posicion is not None:
            fichas.append(
                f'<div class="riesgo__ficha compras__donde" '
                f'style="--donde:{t.posicion:.0f}"><span>Dónde caen</span>'
                f'<b class="riesgo__cifra">{t.posicion:.0f} de 100</b>'
                '<span class="compras__regla" aria-hidden="true"><span></span></span>'
                "<small>0, el día más barato de esas semanas; 100, el más caro</small>"
                "</div>"
            )
        dicen.append(VEREDICTO_TIMING[t.veredicto])
    lado = c.sesgo.compras if c.sesgo else None
    if lado is not None:
        grupos = "".join(
            f"<li>{' '.join(miedo.NOMBRES.get(g.clase, ('📊', g.clase)))}"
            f" <b>{g.veces}</b>"
            + (
                f' <span class="num--{_tono(g.cambio)}">hoy {_pct(g.cambio)}</span>'
                if g.cambio is not None
                else ""
            )
            + "</li>"
            for g in lado.grupos
        )
        humor = HUMORES[lado.humor] if lado.humor else "—"
        fichas.append(
            f'<div class="riesgo__ficha"><span>Con qué humor compras</span>'
            f'<b class="riesgo__cifra compras__humor">{humor}</b>'
            f"<small>índice medio {lado.media:.0f} en {lado.veces} compras</small>"
            f'<ul class="compras__grupos">{grupos}</ul></div>'
        )
        if lado.humor:
            dicen.append(HUMOR_COMPRAS[lado.humor])
    fuera = ""
    if t is not None and t.fuera:
        cuantas = "1 compra" if t.fuera == 1 else f"{t.fuera} compras"
        fuera = f" {cuantas} sin lo que costó o de antes de lo guardado, fuera."
    dice = "".join(f'<p class="compras__dice">👉 {d}</p>' for d in dicen)
    cuerpo = f"""
<div class="riesgo">{"".join(fichas)}</div>
{dice}
<p class="nota">Como <code>/timing</code> y <code>/sesgo</code>: cada compra contra la
  media de los {timing_.VENTANA} días de antes y de después, con los precios
  guardados, y el índice de miedo de alternative.me del día.{fuera}</p>"""
    return _tarjeta("Qué tal compras", cuerpo, 2, "ancha", clave="compras")


def _redondo(valor: float, moneda: str) -> str:
    """Sin céntimos, que encima de una barra no caben."""
    simbolo = SIMBOLOS.get(moneda, moneda.upper() + " ")
    cifra = f"{valor:,.0f}".replace(",", ".")
    return f'<span class="dinero">{simbolo}{cifra}</span>'


def _metido(p: Panel) -> str:
    """Lo que metes y sacas cada mes: lo comprado sube y lo vendido cuelga."""
    if not p.metido:
        return ""
    alto = max(m.comprado for m in p.metido)
    bajo = max(m.vendido for m in p.metido)
    barras = []
    for i, m in enumerate(p.metido):
        nombre = MESES[m.mes.month - 1][:3]
        # El año, solo donde hace falta: en el primero y cada enero.
        if i == 0 or m.mes.month == 1:
            nombre += f"<i> {m.mes:%y}</i>"
        ultimo = " metes__mes--este" if i == len(p.metido) - 1 else ""
        compra = venta = ""
        if m.comprado:
            compra = (
                f"<b>{_redondo(m.comprado, p.moneda)}</b>"
                f'<span style="height:{m.comprado / alto * 100:.1f}%"></span>'
            )
        if m.vendido:
            venta = (
                f'<span style="height:{m.vendido / bajo * 100:.1f}%"></span>'
                f"<b>{_redondo(m.vendido, p.moneda)}</b>"
            )
        abajo = f'<div class="metes__abajo">{venta}</div>' if bajo else ""
        barras.append(
            f'<li class="metes__mes{ultimo}" style="--i:{i}">'
            f'<div class="metes__arriba">{compra}</div>{abajo}'
            f"<small>{nombre}</small></li>"
        )
    comprado = sum(m.comprado for m in p.metido)
    vendido = sum(m.vendido for m in p.metido)
    n, con = len(p.metido), sum(1 for m in p.metido if m.comprado)
    veces = f"los {n}" if con == n else f"{con} de los {n}"
    sacado = f", y has sacado {_dinero(vendido, p.moneda)} vendiendo" if vendido else ""
    cuerpo = f"""
<p class="histo__hoy">Has comprado <b>{veces} últimos meses</b>: de media,
  <b>{_dinero(comprado / n, p.moneda)}</b> al mes.</p>
<ol class="metes" style="--arriba:{alto:.2f}fr;--abajo:{bajo:.2f}fr"
    aria-label="Lo que compras y vendes cada mes">
  {"".join(barras)}
</ol>
<p class="nota">En total has metido {_dinero(comprado, p.moneda)}{sacado}. El último es
  este mes, que aún no ha acabado. Las recompensas no cuentan.</p>"""
    return _tarjeta("Lo que metes cada mes", cuerpo, 2, "ancha", clave="metido")


JUNTADO_ANCHO, JUNTADO_ALTO = 300, 56


def _una_juntada(j: Juntado, desde: datetime, hasta: datetime) -> str:
    total = (hasta - desde).total_seconds() or 1
    techo = max(q for _, q in j.pasos) or 1

    def x(t: datetime) -> str:
        return f"{(t - desde).total_seconds() / total * JUNTADO_ANCHO:.1f}"

    def y(q: float) -> str:
        # Desde cero y no desde lo más bajo: aquí importa cuánto hay, no cuánto oscila.
        return f"{JUNTADO_ALTO * (1 - q / techo):.1f}"

    # En escalones: entre una compra y otra tienes lo mismo.
    linea = f"M0,{y(j.pasos[0][1])}" + "".join(f"H{x(t)}V{y(q)}" for t, q in j.pasos)
    cambia = j.ahora - j.hace_un_mes
    if abs(cambia) < 1e-9:
        mes = '<span class="junta__mes">igual que hace 30 días</span>'
    else:
        signo = "+" if cambia > 0 else "-"
        mes = (
            f'<span class="junta__mes {_tono(cambia)}"><span class="dinero">{signo}'
            f"{_cantidad(abs(cambia))}</span> en 30 días</span>"
        )
    return f"""
<li class="junta">
  <p class="junta__cabeza"><b>{_nombre(j.coin_id)}</b>
    <span class="dinero">{_cantidad(j.ahora)}</span></p>
  <svg viewBox="0 0 {JUNTADO_ANCHO} {JUNTADO_ALTO}" preserveAspectRatio="none"
       aria-hidden="true">
    <path class="junta__area" d="{linea}V{JUNTADO_ALTO}H0Z"/>
    <path class="junta__linea" d="{linea}" vector-effect="non-scaling-stroke"/>
  </svg>
  {mes}
</li>"""


def _juntado(p: Panel) -> str:
    """La cantidad de cada una con el tiempo: lo que depende de ti y no del precio."""
    if not p.juntado:
        return ""
    # Todas con las mismas fechas, para ver cuál empezaste antes.
    desde = min(j.pasos[0][0] for j in p.juntado)
    hasta = max(j.pasos[-1][0] for j in p.juntado)
    mas = [j for j in p.juntado if j.ahora > j.hace_un_mes + 1e-9]
    if not mas:
        dice = "En los últimos 30 días no has juntado más de ninguna."
    else:
        nombres = [_nombre(j.coin_id) for j in mas]
        juntas = " y ".join([", ".join(nombres[:-1]), nombres[-1]]).removeprefix(" y ")
        dice = f"En los últimos 30 días tienes más <b>{juntas}</b>."
    cuerpo = f"""
<p class="histo__hoy">{dice}</p>
<ul class="juntado">{"".join(_una_juntada(j, desde, hasta) for j in p.juntado)}</ul>
<p class="nota">La cantidad de cada una, valga lo que valga, desde el
  {desde.astimezone():%d/%m/%Y} hasta hoy. Sube al comprar y baja al vender.</p>"""
    return _tarjeta("Lo que has ido juntando", cuerpo, 2, "ancha", clave="juntado")


def _grupo_animo(g: Grupo, tope: float, venta: bool) -> str:
    icono, nombre = EMOCIONES[g.emocion]
    que = ("venta" if venta else "compra") + ("s" if g.veces != 1 else "")
    cabeza = (
        f'<strong><span aria-hidden="true">{icono}</span> {nombre}</strong>'
        f"<small>{g.veces} {que}</small>"
    )
    if g.cambio is None:
        return f'<li class="emociones__fila">{cabeza}<span class="num">—</span></li>'
    # En una venta, que haya subido después es malo: vendiste antes de tiempo.
    tono = _tono(-g.cambio if venta else g.cambio)
    ancho = abs(g.cambio) / tope * 50
    lado = "left" if g.cambio >= 0 else "right"
    return (
        f'<li class="emociones__fila">{cabeza}'
        f'<span class="num num--{tono}">{_pct(g.cambio)}</span>'
        f'<span class="emociones__barra emociones__barra--{tono}" aria-hidden="true">'
        f'<span style="{lado}:50%; width:{ancho:.1f}%"></span></span></li>'
    )


def _emociones(p: Panel) -> str:
    e = p.emociones
    if e is None:
        return ""
    # La misma escala en las dos listas, para poder compararlas.
    cambios = [abs(g.cambio) for g in e.compras + e.ventas if g.cambio is not None]
    tope = max(cambios, default=0) or 1
    listas = "".join(
        f'<div><h3 class="emociones__que">{titulo}</h3><ul class="emociones">'
        + "".join(_grupo_animo(g, tope, venta) for g in grupos)
        + "</ul></div>"
        for titulo, grupos, venta in (
            ("Compras, lo que van hoy", e.compras, False),
            ("Ventas, lo que ha hecho después", e.ventas, True),
        )
        if grupos
    )
    par = e.mejor_y_peor()
    dice = (
        f'<p class="compras__dice">👉 Tus mejores compras son con '
        f"{en_frase(par[0].emocion)} y las peores con {en_frase(par[1].emocion)}</p>"
        if par
        else ""
    )
    sin = ""
    if e.sin:
        cuantos = "1 movimiento" if e.sin == 1 else f"{e.sin} movimientos"
        sin = f" {cuantos} sin ánimo apuntado: <code>/emocion 12 miedo</code>."
    cuerpo = f"""
<div class="emociones__listas">{listas}</div>
{dice}
<p class="nota">Como <code>/emociones</code>. En las ventas, si después ha subido,
  vendiste antes de tiempo.{sin}</p>"""
    return _tarjeta("Tus emociones", cuerpo, 2, "ancha", clave="emociones")


# Con menos fotos no se ve hacia dónde va: sería una raya.
FOTOS_DOMINIO = 7
HACIA_DOMINIO = {
    "bitcoin": "🟠 El dinero vuelve a bitcoin: las altcoins pierden peso",
    "altcoins": "🌈 El dinero se va a las altcoins: bitcoin pierde peso",
    "": "Ni para un lado ni para otro: bitcoin se queda con lo suyo",
}


def _grafica_dominio(p: Panel) -> str:
    d = p.dominio
    if d is None or len(d.serie) < FOTOS_DOMINIO:
        return ""
    valores = [v for _, v in d.serie]
    bajo, alto = min(valores), max(valores)
    # Medio punto de aire: con 57,1 y 57,3 la línea iría de techo a suelo.
    escala = (bajo - 0.5, alto + 0.5)
    desde, hasta = d.serie[0][0], d.serie[-1][0]
    linea = trazo_en_tiempo(d.serie, desde, hasta, ANCHO, ALTO, escala)
    area = f"{linea} L{ANCHO},{ALTO} L0,{ALTO} Z"
    dice = ""
    if d.largo is not None:
        dias, puntos = d.largo
        if puntos >= dominancia_.PUNTOS:
            hacia = "bitcoin"
        elif puntos <= -dominancia_.PUNTOS:
            hacia = "altcoins"
        else:
            hacia = ""
        cuantos = f"{puntos:+.1f}".replace(".", ",")
        dice = (
            f'<p class="dominio__dice"><b class="num--{_tono(puntos)}">{cuantos} '
            f"puntos</b> en {dias} días. {HACIA_DOMINIO[hacia]}</p>"
        )
    cuerpo = f"""
<div class="dominio">
  <svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" role="img"
       aria-label="La parte del mercado que ha sido bitcoin cada día">
    <path class="dominio__area" d="{area}"/>
    <path class="dominio__linea" d="{linea}" vector-effect="non-scaling-stroke"/>
  </svg>
  <span class="dominio__cota dominio__cota--techo num"
        style="top:{_altura(alto, escala)}%">{_pct(alto, signo=False)}</span>
  <span class="dominio__cota num"
        style="top:{_altura(bajo, escala)}%">{_pct(bajo, signo=False)}</span>
</div>
<div class="grafica__fechas"><span>{desde.astimezone():%d/%m}</span>
  <span>{hasta.astimezone():%d/%m}</span></div>
{dice}
<p class="nota">Como <code>/dominancia</code>: una foto al día de qué parte de todo
  el mercado cripto es bitcoin, la que guarda el bot en <code>--loop</code>.</p>"""
    titulo = f"Bitcoin en el mercado · {_pct(d.bitcoin, signo=False)}"
    return _tarjeta(titulo, cuerpo, 2, clave="dominio")


def _miedo(p: Panel) -> str:
    t = miedo.tramo(p.indices)
    if t is None or len(t.dias) < miedo.MINIMO:
        return ""
    escala = (0.0, 100.0)
    zonas, desde = [], 0
    for i, (hasta, nombre) in enumerate(miedo.ZONAS):
        arriba, abajo = _altura(hasta, escala), _altura(desde, escala)
        zonas.append(
            f'<rect class="miedo__zona miedo__zona--{i}" x="0" '
            f'y="{arriba * ALTO / 100:.1f}" width="{ANCHO}" '
            f'height="{(abajo - arriba) * ALTO / 100:.1f}">'
            f"<title>{nombre}</title></rect>"
        )
        desde = hasta
    # A mediodía: el índice es del día entero y así el último no se sale del borde.
    puntos = [
        (datetime.combine(i.dia, time(12), tzinfo=timezone.utc), float(i.valor))
        for i in t.dias
    ]
    inicio, fin = puntos[0][0], puntos[-1][0]
    linea = trazo_en_tiempo(puntos, inicio, fin, ANCHO, ALTO, escala)
    emoji, nombre = miedo.nombre(t.hoy)
    zona = next(n for n, (hasta, _) in enumerate(miedo.ZONAS) if t.hoy.valor <= hasta)
    extremos = t.en("extreme fear")
    cuantos = f" · {extremos} en miedo extremo" if extremos else ""
    cuerpo = f"""
<div class="miedo">
  <svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" role="img"
       aria-label="El índice de miedo y codicia de cada día">
    {"".join(zonas)}
    <path class="miedo__linea" d="{linea}" vector-effect="non-scaling-stroke"/>
  </svg>
  <span class="miedo__hoy miedo__hoy--{zona}"
        style="top:{_altura(t.hoy.valor, escala)}%"></span>
</div>
<div class="grafica__fechas"><span>{inicio:%d/%m}</span><span>{fin:%d/%m}</span></div>
<p class="miedo__dice">{emoji} <b class="miedo__nombre--{zona}">{escape(nombre)}</b>.
  De media, <b class="num">{t.media:.0f}</b> en {len(t.dias)} días{cuantos}.</p>
<p class="nota">Como <code>/miedo 90d</code>: de 0, pánico, a 100, euforia. Lo da
  alternative.me una vez al día.</p>"""
    return _tarjeta(f"Miedo y codicia · {t.hoy.valor}", cuerpo, 2, clave="miedo")


DIAS_MAPA = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")


def _cuando_mapa(celda: tuple[int, int]) -> str:
    dia, hora = celda
    return f"los {DIAS_MAPA[dia].lower().removesuffix('s')}s a las {hora}:00"


def _finde(f: Finde | None) -> str:
    if f is None:
        return ""
    cuanto = f.cuanto if f.cuanto != "igual" else "más o menos igual"
    return (
        f'<p class="nota">En fin de semana se mueve <b>{cuanto}</b>: un '
        f"{_pct(f.mueve_finde, signo=False)} al día, y de lunes a viernes, un "
        f"{_pct(f.mueve_semana, signo=False)}.</p>"
    )


def _semana(p: Panel, hoy: date) -> str:
    """Los siete días en barras: lo que sube hacia arriba y lo que baja cuelga."""
    if p.semana is None:
        return ""
    s = p.semana.semana
    alto = max(0.0, s.mejor.media)
    bajo = max(0.0, -s.peor.media)
    de_hoy = s.de(hoy)
    barras = []
    for i, d in enumerate(s.dias):
        tono = _tono(d.media)
        cifra = f'<b class="num--{tono}">{_pct(d.media)}</b>'
        arriba = abajo = ""
        if d.media >= 0:
            arriba = f'{cifra}<span style="height:{d.media / (alto or 1) * 100:.1f}%">'
            arriba += "</span>"
        else:
            abajo = f'<span style="height:{-d.media / bajo * 100:.1f}%"></span>{cifra}'
        clase = " metes__mes--este" if d is de_hoy else ""
        barras.append(
            f'<li class="metes__mes{clase}" style="--i:{i}" '
            f'title="{d.nombre}: {_pct(d.media)} de media, {d.veces} veces">'
            f'<div class="metes__arriba">{arriba}</div>'
            f'<div class="metes__abajo">{abajo}</div>'
            f"<small>{d.nombre[:3]}</small></li>"
        )
    mejor, peor = s.mejor, s.peor
    cuerpo = f"""
<p class="histo__hoy">El que mejor va es el <b>{mejor.nombre.lower()}</b> y el que peor,
  el <b>{peor.nombre.lower()}</b>. Un {de_hoy.nombre.lower()} como hoy,
  <b class="num--{_tono(de_hoy.media)}">{_pct(de_hoy.media)}</b> de media.</p>
<ol class="metes metes--semana" style="--arriba:{alto:.4f}fr;--abajo:{bajo:.4f}fr"
    aria-label="Lo que cambia de media cada día de la semana">
  {"".join(barras)}
</ol>
{_finde(p.semana.finde)}
<p class="nota">Como <code>/diasemana</code> y <code>/finde</code>:
  {_nombre(p.semana.coin_id)} desde el
  {s.desde:%d/%m}, sin contar hoy. Es lo que ha pasado, no lo que va a pasar.</p>"""
    return _tarjeta("Qué día va mejor", cuerpo, 2, clave="semana")


def _mapa_horas(p: Panel, ahora: datetime) -> str:
    m = p.mapa_horas
    if m is None:
        return ""
    local = ahora.astimezone()
    tope = m.tope or 1
    filas = []
    for dia, nombre in enumerate(DIAS_MAPA):
        celdas = []
        for hora in range(24):
            valor = m.celdas.get((dia, hora))
            if valor is None:
                celdas.append('<span class="mapa__celda mapa__celda--vacia"></span>')
                continue
            lado = "barata" if valor < 0 else "cara"
            marcas = ""
            if (dia, hora) in (m.barata, m.cara):
                marcas += " mapa__celda--punta"
            if (dia, hora) == (local.weekday(), local.hour):
                marcas += " mapa__celda--ahora"
            celdas.append(
                f'<span class="mapa__celda mapa__celda--{lado}{marcas}" '
                f'style="--f:{abs(valor) / tope:.2f};--i:{hora}" '
                f'title="{nombre} a las {hora}:00: {_pct(valor)} sobre su día">'
                "</span>"
            )
        filas.append(
            f'<div class="mapa__fila"><b>{nombre[0] if dia != 2 else "X"}</b>'
            f"{''.join(celdas)}</div>"
        )
    horas = "".join(
        f"<span>{h}</span>" if h % 6 == 0 else "<span></span>" for h in range(24)
    )
    barata, cara = m.barata, m.cara
    cuerpo = f"""
<p class="mapa__dice">Suele estar más barata
  <b class="mapa__barata">{_cuando_mapa(barata)}</b> ({_pct(m.celdas[barata])}
  sobre su día) y más cara <b class="mapa__cara">{_cuando_mapa(cara)}</b>
  ({_pct(m.celdas[cara])}).</p>
<div class="mapa" role="img" aria-label="Lo barata o cara que suele estar cada hora
     de cada día de la semana">
  <div class="mapa__fila mapa__horas"><b></b>{horas}</div>
  {"".join(filas)}
</div>
<p class="nota">Como <code>/horas {escape(p.mapa_de)}</code>, con los {m.dias} días
  enteros guardados: cada hora contra la media de su día. Morado, más barata de lo
  normal; naranja, más cara. El recuadro es ahora. Son diferencias pequeñas y no
  se cumplen siempre.</p>"""
    titulo = f"Cuándo suele estar más barata · {_nombre(p.mapa_de)}"
    return _tarjeta(titulo, cuerpo, 2, "ancha", clave="mapa")


BAJO_ALTO = 120


def _bajo_record(p: Panel, hoy: date) -> str:
    b = p.bajo_record
    if b is None:
        return ""
    t0, t1 = b.puntos[0][0], b.puntos[-1][0]
    total = (t1 - t0).total_seconds() or 1

    def xy(cuando: datetime, pct: float) -> tuple[float, float]:
        x = (cuando - t0).total_seconds() / total * ANCHO
        # + 0.0 para que el récord no salga como -0.0
        return round(x, 1), round(pct / b.peor * BAJO_ALTO, 1) + 0.0

    puntos = [xy(c, v) for c, v in b.puntos]
    linea = "M" + " L".join(f"{x},{y}" for x, y in puntos)
    area = f"{linea} L{ANCHO},0 L0,0 Z"
    px, py = xy(b.cuando_peor, b.peor)
    donde = f"left:{px / ANCHO * 100:.1f}%;top:{py / BAJO_ALTO * 100:.1f}%"
    peor = b.cuando_peor.astimezone()
    dias = (hoy - b.ultimo_record.astimezone().date()).days
    if b.ahora > -0.05:
        ahora = ("Ahora", "en su récord", "", "sube")
    else:
        ahora = ("Ahora", _pct(b.ahora), "de su récord", "baja")
    cuando = "hoy" if dias <= 0 else f"hace {dias} {'día' if dias == 1 else 'días'}"
    datos = [
        ahora,
        ("Lo más hondo", _pct(b.peor), f"el {peor:%d/%m/%y}", "baja"),
        ("Último récord", cuando, f"el {b.ultimo_record.astimezone():%d/%m/%y}", ""),
    ]
    cuerpo = f"""
<div class="bajo">
  <div class="bajo__zona">
  <svg viewBox="0 0 {ANCHO} {BAJO_ALTO}" preserveAspectRatio="none" role="img"
       aria-label="Lo lejos que ha estado la cartera de su récord">
    <path class="bajo__area" d="{area}"/>
    <path class="bajo__linea" d="{linea}" vector-effect="non-scaling-stroke"/>
  </svg>
  <span class="bajo__peor" style="{donde}"
    title="Lo más hondo: {_pct(b.peor)} el {peor:%d/%m/%y}"></span>
  </div>
  <div class="grafica__fechas"><span>{t0.astimezone():%d/%m/%y}</span>
    <span>{t1.astimezone():%d/%m/%y}</span></div>
  <dl class="detalle__datos">{"".join(_celda(*d) for d in datos)}</dl>
  <p class="nota">Arriba del todo es estar en récord; cuanto más baja, más lejos
    estaba de lo máximo que había valido hasta entonces. Con lo que tienes hoy.</p>
</div>"""
    return _tarjeta("Lejos del récord", cuerpo, 2, "ancha", clave="bajo")


def _comparadas(p: Panel) -> str:
    """Lo vigilado y lo tuyo desde un mismo punto, como /comparar."""
    if len(p.comparadas) < 2:
        return ""
    desde = min(s[0][0] for _, s in p.comparadas)
    hasta = max(s[-1][0] for _, s in p.comparadas)
    valores = [v for _, s in p.comparadas for _, v in s]
    escala = (min(valores), max(valores))
    colores = colores_comparar([c for c, _ in p.comparadas], p.reparto)
    lineas, leyenda = [], []
    for coin_id, serie in p.comparadas:
        color = colores[coin_id]
        c = "otras" if color is None else color + 1
        puntos = muestrear(serie, PUNTOS_GRAFICA)
        cambio_ = puntos[-1][1] - 100
        # Con más decimales: al quitar la que más se mueve, las otras se estiran.
        d = trazo_en_tiempo(puntos, desde, hasta, ANCHO, ALTO, escala, 3)
        lineas.append(
            f'<path class="comparar__linea" data-linea="{escape(coin_id)}" '
            f'style="--c:var(--reparto-{c})" vector-effect="non-scaling-stroke" '
            f'd="{d}"/>'
        )
        leyenda.append(
            f'<li data-linea="{escape(coin_id)}" tabindex="0" role="button" '
            f'aria-pressed="true" title="Quitar o poner su línea" '
            f'style="--c:var(--reparto-{c})"><span>{_nombre(coin_id)}</span>'
            f'<b class="num--{_tono(cambio_)}">{_pct(cambio_)}</b></li>'
        )
    # La raya del 100: por encima, ha subido desde el principio del tramo.
    cien = ""
    if escala[0] < 100 < escala[1]:
        y = ALTO * (1 - (100 - escala[0]) / (escala[1] - escala[0]))
        cien = (
            f'<path class="comparar__cien" d="M0,{y:.1f} L{ANCHO},{y:.1f}" '
            'vector-effect="non-scaling-stroke"/>'
        )
    cuerpo = f"""
<div class="comparar">
  <svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" role="img"
       aria-label="Cómo le ha ido a cada una desde el principio del tramo">
    {cien}{"".join(reversed(lineas))}
  </svg>
  <div class="grafica__fechas">
    <span>{_dia_del_punto(desde, _es_largo(desde, hasta))}</span>
    <span>{_dia_del_punto(hasta, _es_largo(desde, hasta))}</span></div>
  <ol class="comparar__leyenda" role="group"
      aria-label="Qué líneas se ven">{"".join(leyenda)}</ol>
  <p class="nota">Todas empiezan en el mismo punto, así un bitcoin y una de
    céntimos se pueden comparar. De la que mejor va a la que peor. Toca una para
    quitar su línea y ver mejor las demás.</p>
</div>"""
    titulo = f"Cómo les ha ido · {_tramo_corto(p.tramo)}"
    return _tarjeta(titulo, cuerpo, 2, "ancha", clave="comparar")


# Lo mismo que en /correlacion todas: de aquí para arriba, tenerlas todas reparte poco.
MUY_JUNTAS, POCO_JUNTAS = 0.7, 0.3


def _r(valor: float) -> str:
    return f"{valor:+.2f}".replace(".", ",")


def _corto(coin_id: str) -> str:
    return escape((de_id(coin_id) or _nombre(coin_id)).upper())


def _casilla_corr(una: str, otra: str, valor: float | None) -> str:
    if valor is None:
        return (
            '<span class="corr__c corr__c--sin" '
            f'title="{_nombre(una)} y {_nombre(otra)}: sin días en común"></span>'
        )
    lado = "junta" if valor >= 0 else "reves"
    # Hasta el 85 %: al 100 la casilla del 1 se come el número.
    fuerza = f"{abs(valor) * 85:.0f}%"
    fuerte = " corr__c--fuerte" if abs(valor) >= 0.6 else ""
    return (
        f'<span class="corr__c corr__c--{lado}{fuerte}" style="--f:{fuerza}" '
        f'title="{_nombre(una)} y {_nombre(otra)}: {_r(valor)}">'
        f"{_r(valor)}</span>"
    )


def _correlacion(p: Panel) -> str:
    """Todas contra todas, como /correlacion todas, en media cuadrícula."""
    m = p.correlacion
    if m is None:
        return ""
    n = len(m.ids)
    casillas = []
    for i, una in enumerate(m.ids):
        for j, otra in enumerate(m.ids):
            if j < i:
                casillas.append(_casilla_corr(otra, una, m.de(una, otra)))
            elif j == i:
                casillas.append(
                    f'<span class="corr__nombre" title="{_nombre(una)}">'
                    f"{_corto(una)}</span>"
                )
            else:
                casillas.append('<span class="corr__vacia"></span>')
    media = m.media
    if media >= MUY_JUNTAS:
        lectura = "Van casi como una sola: tenerlas todas reparte poco el riesgo."
    elif media >= POCO_JUNTAS:
        lectura = "Se mueven bastante juntas, pero no del todo."
    else:
        lectura = "Cada una va bastante a lo suyo: el riesgo está repartido."
    juntas, sueltas = m.con_valor[0], m.con_valor[-1]
    pareja = (
        f"<li>Más juntas: <b>{_nombre(juntas[0])} y {_nombre(juntas[1])}</b>, "
        f"{_r(juntas[2])}</li>"
    )
    if len(m.con_valor) > 1:
        pareja += (
            f"<li>Más por libre: <b>{_nombre(sueltas[0])} y "
            f"{_nombre(sueltas[1])}</b>, {_r(sueltas[2])}</li>"
        )
    cuerpo = f"""
<div class="corr">
  <div class="corr__rejilla" style="--n:{n}" role="img"
       aria-label="Lo que se mueven juntas, de dos en dos">{"".join(casillas)}</div>
  <div class="corr__lado">
    <p class="corr__media">De media <b>{_r(media)}</b></p>
    <p>{lectura}</p>
    <ul class="corr__parejas">{pareja}</ul>
    <p class="corr__escala"><span>al revés</span>
      <span class="corr__c corr__c--reves corr__c--fuerte" style="--f:85%"></span>
      <span class="corr__c corr__c--reves" style="--f:35%"></span>
      <span class="corr__c corr__c--junta" style="--f:0%"></span>
      <span class="corr__c corr__c--junta" style="--f:35%"></span>
      <span class="corr__c corr__c--junta corr__c--fuerte" style="--f:85%"></span>
      <span>juntas</span></p>
    <p class="nota">Con los cierres de los últimos 30 días, de -1 (van al revés) a
      +1 (van iguales). Como <code>/correlacion todas</code>.</p>
  </div>
</div>"""
    return _tarjeta("Si se mueven juntas", cuerpo, 2, "ancha", clave="correlacion")


def _boton_png(
    tramo: str, en_el_tramo: float | None, desde: datetime, hasta: datetime, btc: bool
) -> str:
    """Lo que necesita el JS para pintar la imagen. Solo %: es para mandarla."""
    tono = _tono(en_el_tramo)
    datos = {
        "titulo": f"Mi cartera · {TITULOS_TRAMO[tramo].lower()}",
        "cambio": _pct(en_el_tramo) if en_el_tramo is not None else "",
        "color": "--acento" if tono == "neutro" else f"--{tono}",
        "desde": f"{desde:%d/%m/%Y}",
        "hasta": f"{hasta:%d/%m/%Y}",
        "btc": "1" if btc else "",
        "archivo": f"cartera-{tramo}-{hasta:%Y-%m-%d}.png",
    }
    return _png(datos)


def _png_cripto(f: Fila, moneda: str, tramo: str, hoy: date) -> str:
    """El de una cripto. Sin tu precio medio ni tus avisos: es para mandarla."""
    hecho = cambio(f.larga[-1], f.larga[0])
    tono = _tono(hecho)
    return _png(
        {
            "titulo": f"{_nombre(f.coin_id)} · {tramo.split(' ', 1)[1]}",
            "cambio": _pct(hecho) if hecho is not None else "",
            "color": "--acento" if tono == "neutro" else f"--{tono}",
            "precio": _importe(f.larga[-1], moneda),
            "desde": f"{f.velas[0].inicio:%d/%m/%Y}" if f.velas else "",
            "hasta": f"{hoy:%d/%m/%Y}",
            "archivo": f"{f.coin_id}-{hoy:%Y-%m-%d}.png",
        }
    )


def _png(datos: dict[str, str]) -> str:
    atributos = " ".join(f'data-{k}="{escape(v)}"' for k, v in datos.items())
    return (
        f'<button class="png" type="button" title="Bajar la gráfica como imagen" '
        f'aria-label="Bajar la gráfica como imagen" {atributos}>'
        '⬇<span class="png__texto"> PNG</span></button>'
    )


DETALLE_ALTO = 120


def _celda(que: str, cifra: str, nota: str, tono: str) -> str:
    clase = f' class="num--{tono}"' if tono else ""
    debajo = f"<small>{nota}</small>" if nota else ""
    return f"<div><dt>{que}</dt><dd{clase}>{cifra}</dd>{debajo}</div>"


def _leyenda_movs(marcas: list[Marca]) -> str:
    tipos = {m.tipo for m in marcas}
    if not tipos:
        return ""
    compras = (
        '<span class="mov mov--compra"></span> compras ' if "compra" in tipos else ""
    )
    ventas = '<span class="mov mov--venta"></span> ventas' if "venta" in tipos else ""
    return f'<p class="detalle__marcas">{compras}{ventas}</p>'


def _marcas(marcas: list[Marca], escala: tuple[float, float], moneda: str) -> str:
    # Fuera del SVG: con preserveAspectRatio="none" los círculos saldrían ovalados.
    puntos = []
    for m in marcas:
        # El precio de la compra puede quedar un pelo fuera de la línea muestreada.
        y = min(max(_altura(m.precio, escala), 0), 100)
        que = "Compra" if m.tipo == "compra" else "Venta"
        texto = (
            f"{que} de {_cantidad(m.cantidad)} a {_importe(m.precio, moneda)}"
            f" · {m.cuando.astimezone():%d/%m}"
        )
        puntos.append(
            f'<span class="mov mov--{m.tipo}" style="left:{m.x * 100:.1f}%;'
            f'top:{y}%" title="{escape(texto)}"></span>'
        )
    return "".join(puntos)


ICONOS_RAYA = {
    "alerta": "🔔",
    "stop": "🛑",
    "atr": "📏",
    "soporte": "S",
    "resistencia": "R",
    "pivote": "P",
}
QUE_RAYA = {
    "alerta": "Alerta",
    "stop": "Stop",
    "atr": "Stop sugerido por el ATR",
    "soporte": "Soporte de los últimos 90 días, como /soporte",
    "resistencia": "Resistencia de los últimos 90 días, como /soporte",
    "pivote": "Pivote de hoy, con los precios de ayer, como /pivotes",
}


# Lo que ocupa de alto una cifra en la gráfica del detalle, que mide unos 120 px.
ALTO_CIFRA = 0.17


def _rayas(lista: list[Raya], moneda: str) -> tuple[str, str]:
    """(las líneas, para dentro del SVG; las cifras, fuera, que no se estiren)."""
    lineas, cifras = [], []
    puestas: list[float] = []
    for r in lista:
        clase = r.nivel or ("atr" if r.atr else "stop" if r.stop else "alerta")
        y = r.altura * DETALLE_ALTO
        if r.zona == "dentro":
            lineas.append(
                f'<line class="detalle__raya detalle__raya--{clase}" x1="0" '
                f'x2="{ANCHO}" y1="{y:.1f}" y2="{y:.1f}" '
                'vector-effect="non-scaling-stroke"/>'
            )
        flecha = {"arriba": "↑ ", "abajo": "↓ "}.get(r.zona, "")
        titulo = f"{QUE_RAYA[clase]} a {_importe(r.objetivo, moneda)}"
        if r.nota:
            titulo += f": {r.nota}"
        if r.zona != "dentro":
            titulo += ", fuera de lo que se ve"
        # Encima de su raya, salvo arriba del todo, que se saldría de la gráfica.
        lado = " raya--debajo" if r.altura < 0.2 else ""
        if r.nivel:
            # Van a la derecha, lejos de las tuyas. Si se pisan, queda la raya
            # sola: la cifra está en los datos de abajo.
            # Las de arriba del todo van debajo de su raya: cuenta dónde quedan.
            centro = r.altura + (ALTO_CIFRA if lado else -ALTO_CIFRA) / 2
            if any(abs(centro - c) < ALTO_CIFRA for c in puestas):
                continue
            puestas.append(centro)
            lado += " raya--derecha"
        cifras.append(
            f'<span class="raya raya--{clase}{lado}" '
            f'style="top:{r.altura * 100:.1f}%" title="{escape(titulo)}">'
            f"{flecha}{ICONOS_RAYA[clase]} {_importe(r.objetivo, moneda)}</span>"
        )
    return "".join(lineas), "".join(cifras)


VOLUMEN_ALTO = 32
# Desde aquí la barra se marca: el doble de lo normal ya es un día con noticia.
VOLUMEN_FUERTE = 2.0


def _volumen(v: Volumenes | None) -> str:
    if v is None:
        return ""
    paso = ANCHO / len(v.barras)
    barras = []
    for i, alto in enumerate(v.barras):
        if not alto:
            continue
        fuerte = v.veces_barra(i) >= VOLUMEN_FUERTE
        clase = " detalle__vol--fuerte" if fuerte else ""
        h = max(1.0, alto * VOLUMEN_ALTO)
        barras.append(
            f'<rect class="detalle__vol{clase}" x="{i * paso + 1:.1f}" '
            f'y="{VOLUMEN_ALTO - h:.1f}" width="{paso - 2:.1f}" height="{h:.1f}"/>'
        )
    return (
        f'<svg class="detalle__volumen" viewBox="0 0 {ANCHO} {VOLUMEN_ALTO}" '
        'preserveAspectRatio="none" role="img" aria-label="Lo negociado en el tramo">'
        f"{''.join(barras)}</svg>"
    )


RSI_ALTO = 40


def _rsi_detalle(lista: list[tuple[date, float]] | None) -> str:
    """El RSI de los últimos días, de 0 abajo a 100 arriba, con las dos zonas."""
    if not lista:
        return ""
    paso = ANCHO / (len(lista) - 1)

    def y(valor: float) -> float:
        return round(RSI_ALTO * (1 - valor / 100), 1)

    linea = "M" + " L".join(f"{i * paso:.1f},{y(v)}" for i, (_, v) in enumerate(lista))
    alto = y(rsi_.SOBRECOMPRA)
    bajo = y(rsi_.SOBREVENTA)
    dia, hoy = lista[-1]
    return f"""
  <div class="detalle__rsi">
    <svg viewBox="0 0 {ANCHO} {RSI_ALTO}" preserveAspectRatio="none" role="img"
         aria-label="El RSI de {len(lista)} días">
      <rect class="rsi__zona rsi__zona--caliente" x="0" y="0" width="{ANCHO}"
            height="{alto}"/>
      <rect class="rsi__zona rsi__zona--fria" x="0" y="{bajo}" width="{ANCHO}"
            height="{RSI_ALTO - bajo:.1f}"/>
      <path class="rsi__linea" d="{linea}" vector-effect="non-scaling-stroke"/>
    </svg>
    {_rsi(hoy)}<small>{len(lista)} días, hasta el {dia:%d/%m}</small>
  </div>"""


def _velas(velas: list[Vela], escala: tuple[float, float]) -> str:
    """Dentro del mismo SVG que la línea: así comparten escala y rayas."""
    paso = ANCHO / len(velas)
    cuerpos = []
    for i, v in enumerate(velas):
        x = (i + 0.5) * paso
        arriba = _altura(max(v.apertura, v.cierre), escala) * DETALLE_ALTO / 100
        abajo = _altura(min(v.apertura, v.cierre), escala) * DETALLE_ALTO / 100
        alto = _altura(v.alto, escala) * DETALLE_ALTO / 100
        bajo = _altura(v.bajo, escala) * DETALLE_ALTO / 100
        # Una vela plana no tendría cuerpo: le dejo una raya para que se vea.
        cuerpo = max(abajo - arriba, 0.8)
        tono = "sube" if v.sube else "baja"
        cuerpos.append(
            f'<g class="vela vela--{tono}" style="--i:{i}">'
            f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{alto:.1f}" y2="{bajo:.1f}" '
            'vector-effect="non-scaling-stroke"/>'
            f'<rect x="{x - paso * 0.3:.1f}" y="{arriba:.1f}" '
            f'width="{paso * 0.6:.1f}" height="{cuerpo:.1f}"/></g>'
        )
    return f'<g class="detalle__velas">{"".join(cuerpos)}</g>'


def _medias(
    lista: list[Media], escala: tuple[float, float], moneda: str
) -> tuple[str, str]:
    """(las líneas, para dentro del SVG; la leyenda con lo que valen)."""
    suelo, techo = escala
    lineas, leyenda = [], []
    for m in lista:
        paso = ANCHO / (len(m.puntos) - 1)
        tramos: list[list[str]] = [[]]
        for i, v in enumerate(m.puntos):
            # Lo que se sale no estira la gráfica: se corta y queda la cifra.
            if v is None or not suelo <= v <= techo:
                tramos.append([])
                continue
            y = _altura(v, escala) * DETALLE_ALTO / 100
            tramos[-1].append(f"{i * paso:.1f},{y:.1f}")
        visibles = [t for t in tramos if len(t) > 1]
        lineas += [
            f'<polyline class="detalle__media detalle__media--{m.dias}" '
            f'points="{" ".join(t)}" vector-effect="non-scaling-stroke"/>'
            for t in visibles
        ]
        cifra = "" if m.ahora is None else f" <b>{_importe(m.ahora, moneda)}</b>"
        fuera = "" if visibles else " (no cabe en la gráfica)"
        leyenda.append(
            f'<span class="media-de media-de--{m.dias}">media de {m.dias} días'
            f"{cifra}{fuera}</span>"
        )
    if not leyenda:
        return "", ""
    return "".join(lineas), f'<p class="detalle__medias">{"".join(leyenda)}</p>'


VISTAS = {"linea": "Línea", "velas": "Velas"}


def _vistas(velas: bool, medias: bool, png: str) -> str:
    grupos = _boton_velas() if velas else ""
    if medias:
        grupos += (
            '<div class="vistas"><button class="ver-medias" type="button" '
            'aria-pressed="true">Medias</button></div>'
        )
    return f'<div class="detalle__botones">{grupos}{png}</div>'


def _boton_velas() -> str:
    # El pulsado lo pone el JS: la vista se guarda en el navegador, no aquí.
    botones = "".join(
        f'<button class="vista" type="button" data-vista="{v}" '
        f'aria-pressed="{"true" if v == "linea" else "false"}">{nombre}</button>'
        for v, nombre in VISTAS.items()
    )
    return f'<div class="vistas" role="group" aria-label="Ver como">{botones}</div>'


# Cuáles son las de al lado lo sabe el JS, que depende del filtro y de las fijadas.
_VECINAS = """<div class="vecinas" hidden>
    <button class="vecina" type="button" data-paso="-1" hidden>‹ <span></span></button>
    <button class="vecina" type="button" data-paso="1" hidden><span></span> ›</button>
  </div>"""


def _raya_medio(pasos: list[PasoMedio], escala: tuple[float, float]) -> str:
    """Tu precio medio, con un escalón en cada compra que lo movió."""
    lineas: list[list[str]] = []
    antes = None
    for e in pasos:
        y = _altura(e.medio, escala) * DETALLE_ALTO / 100
        # Si lo vendiste todo y volviste a entrar, en medio no hay raya.
        if antes is None or antes.hasta != e.desde:
            lineas.append([])
        lineas[-1] += [
            f"{e.desde * ANCHO:.1f},{y:.1f}",
            f"{e.hasta * ANCHO:.1f},{y:.1f}",
        ]
        antes = e
    # Con polyline y no con path: los path de la gráfica son el precio y las medias,
    # y la imagen que se baja se ajusta a ellos.
    return "".join(
        f'<polyline class="detalle__medio" points="{" ".join(puntos)}" '
        'vector-effect="non-scaling-stroke"/>'
        for puntos in lineas
    )


def _antes_medio(pasos: list[PasoMedio] | None, moneda: str) -> str:
    if not pasos:
        return "la raya de la gráfica"
    if pasos[0].desde > 0:
        return "la raya, desde que entraste"
    return f"la raya; al empezar, {_importe(pasos[0].medio, moneda)}"


# La raya que sigue al ratón por la gráfica del detalle, con su precio.
MIRA = '<span class="mira" aria-hidden="true"><b></b></span>'
PISTA_ALERTA = (
    '<p class="detalle__pista">Toca la gráfica a la altura que quieras y se copia su '
    "<code>/alerta</code></p>"
)


def _para_alerta(coin_id: str, escala: tuple[float, float], moneda: str) -> str:
    simbolo = SIMBOLOS.get(moneda, moneda.upper() + " ")
    return (
        f' data-alerta="{escape(coin_id)}" data-suelo="{escala[0]!r}" '
        f'data-techo="{escala[1]!r}" data-simbolo="{escape(simbolo)}"'
    )


def _detalle(
    f: Fila,
    moneda: str,
    tramo: str,
    h: Hodl | None,
    hoy: date,
    marcas: list[Marca] | None = None,
    alertas: list[Alerta] | None = None,
    stop: float | None = None,
    niveles: Niveles | None = None,
    volumen: Volumenes | None = None,
    rsi: list[tuple[date, float]] | None = None,
    donde: str = "d",
    medias: list[Media] | None = None,
    pasos: list[PasoMedio] | None = None,
) -> str:
    """Lo que se abre debajo de la fila al pulsarla."""
    id_ = f"{donde}-{escape(f.coin_id)}"
    medio = f.medio
    marcas = marcas or []
    if len(f.larga) >= 2:
        escala = escala_detalle(f.larga, medio, f.velas, pasos)
        linea = trazo(f.larga, ANCHO, DETALLE_ALTO, escala)
        raya = _raya_medio(pasos or [], escala)
        if medio and not raya:
            y = _altura(medio, escala) * DETALLE_ALTO / 100
            raya = (
                f'<line class="detalle__medio" x1="0" x2="{ANCHO}" y1="{y:.1f}" '
                f'y2="{y:.1f}" vector-effect="non-scaling-stroke"/>'
            )
        todas = rayas(alertas or [], f.coin_id, escala)
        sugerida = raya_atr(stop, escala)
        if sugerida:
            todas.append(sugerida)
        todas += rayas_niveles(niveles, escala)
        lineas, cifras = _rayas(todas, moneda)
        raya += lineas
        leyenda = _leyenda_movs(marcas)
        lineas_medias, de_medias = _medias(medias or [], escala, moneda)
        png = _png_cripto(f, moneda, tramo, hoy)
        botones = _vistas(bool(f.velas), bool(medias), png)
        # Con todos los precios iguales no hay alturas entre las que elegir.
        zona, mira, pista = "", "", ""
        if escala[1] > escala[0]:
            zona = _para_alerta(f.coin_id, escala, moneda)
            mira, pista = MIRA, PISTA_ALERTA
        grafica = f"""
  <div class="detalle__zona"{zona}>
  <svg class="detalle__grafica detalle__grafica--{_tono(f.larga[-1] - f.larga[0])}"
       viewBox="0 0 {ANCHO} {DETALLE_ALTO}" preserveAspectRatio="none" role="img"
       aria-label="El precio de {_nombre(f.coin_id)} {tramo}">
    {raya}
    <path d="{linea}" vector-effect="non-scaling-stroke"/>
    {_velas(f.velas, escala) if f.velas else ""}{lineas_medias}
  </svg>
  {_marcas(marcas, escala, moneda)}{cifras}{mira}
  </div>{_volumen(volumen)}{_rsi_detalle(rsi)}{pista}{botones}{de_medias}{leyenda}"""
    else:
        grafica = '<p class="vacio">Aún no hay precios de este tramo.</p>'

    # (qué es, la cifra, una nota debajo, el tono)
    datos: list[tuple[str, str, str, str]] = []
    if medio:
        frente = cambio(f.precio, medio)
        datos += [
            (
                "Tu precio medio",
                _copiable(medio, moneda),
                _antes_medio(pasos, moneda),
                "",
            ),
            ("Ahora, frente a él", _pct(frente), "", _tono(frente)),
        ]
    if f.larga:
        datos += [
            ("Máximo", _copiable(max(f.larga), moneda), tramo, ""),
            ("Mínimo", _copiable(min(f.larga), moneda), tramo, ""),
        ]
    if stop:
        datos.append(
            (
                "Stop sugerido",
                _copiable(stop, moneda),
                "dos veces el ATR, como /atr",
                "",
            )
        )
    if niveles and niveles.soporte:
        datos.append(("Soporte", _copiable(niveles.soporte, moneda), "90 días", ""))
    if niveles and niveles.resistencia:
        datos.append(
            ("Resistencia", _copiable(niveles.resistencia, moneda), "90 días", "")
        )
    if niveles and niveles.pivote:
        datos.append(("Pivote", _copiable(niveles.pivote, moneda), "de hoy", ""))
    if volumen:
        veces = f"{volumen.veces:.1f}".replace(".", ",")
        datos.append(
            (
                "Volumen 24 h",
                SIMBOLOS.get(moneda, moneda.upper() + " ") + grande(volumen.ahora),
                f"×{veces} lo normal del tramo",
                "aviso" if volumen.veces >= VOLUMEN_FUERTE else "",
            )
        )
    if f.invertido is not None:
        datos.append(("Metiste", _dinero(f.invertido, moneda), "", ""))
    if h is not None:
        datos.append(_sin_vender(h, hoy))
    celdas = "".join(_celda(*d) for d in datos)
    return f"""
<li class="detalle-cripto" id="{id_}" hidden>
  {_VECINAS}{grafica}
  <dl class="detalle__datos">{celdas}</dl>
</li>"""


def _su_detalle(p: Panel, f: Fila, hoy: date, donde: str = "d") -> str:
    tramo = TITULOS_TRAMO[p.tramo].replace("Los", "en los").replace("Las", "en las")
    return _detalle(
        f,
        p.moneda,
        tramo.lower(),
        p.hodl.get(f.coin_id),
        hoy,
        p.marcas.get(f.coin_id),
        p.alertas,
        p.stops_atr.get(f.coin_id),
        p.niveles.get(f.coin_id),
        p.volumenes.get(f.coin_id),
        p.rsi_cartera.get(f.coin_id),
        donde,
        p.medias.get(f.coin_id),
        p.pasos_medio.get(f.coin_id),
    )


def _sin_vender(h: Hodl, hoy: date) -> tuple[str, str, str, str]:
    dias = h.dias(hoy)
    # Si ya la tenías en el .env antes de apuntar compras, llevas más de lo que sale.
    cifra = f"{'más de ' if h.minimo else ''}{dias} {'día' if dias == 1 else 'días'}"
    desde = "la venta" if h.venta else "la compra"
    return (
        "Sin vender",
        cifra,
        f"desde {desde} del {h.desde.astimezone():%d/%m/%y}",
        "",
    )


def _fila(f: Fila, moneda: str) -> str:
    tono = _tono(f.porcentaje)
    ganancia = (
        f'<span class="num num--{tono} ganancia">{_dinero(f.ganancia, moneda)}'
        f"<small>{_pct(f.porcentaje)}</small></span>"
        if f.ganancia is not None
        else '<span class="num num--neutro ganancia">—<small>sin coste</small></span>'
    )
    id_ = f"d-{escape(f.coin_id)}"
    return f"""
<li class="fila fila--abre" data-abre="{id_}"
    data-busca="{escape(busca(f.coin_id))}" data-pk="c-{escape(f.coin_id)}"
    data-cotiza="{f.precio}">
  <div class="fila__nombre">
    <strong>{_enlace(f.coin_id)}{_boton_abrir(f.coin_id, id_)}</strong>
    <small><span class="dinero">{_cantidad(f.cantidad)}</span> ·
      {_copiable(f.precio, moneda)}</small>
  </div>
  {_mini(f.linea, _tono(f.cambio_24h), _medio_mini(f, moneda))}
  <span class="num" data-k="v-{escape(f.coin_id)}">{_dinero(f.valor, moneda)}
    <small class="num--{_tono(f.cambio_24h)}">{_pct(f.cambio_24h)} 24 h</small></span>
  {ganancia}
  <div class="peso">
    <div class="peso__barra"><span style="width:{f.peso:.1f}%"></span></div>
    <small>{_pct(f.peso, signo=False)} del total</small>
  </div>
</li>"""


def _fila_total(p: Panel) -> str:
    invertido = (
        f"<small>invertido {_dinero(p.invertido, p.moneda)}</small>"
        if p.invertido is not None
        else ""
    )
    tono = _tono(p.porcentaje)
    ganancia = (
        f'<span class="num num--{tono} ganancia">{_dinero(p.ganancia, p.moneda)}'
        f"<small>{_pct(p.porcentaje)}</small></span>"
        if p.ganancia is not None
        else '<span class="num num--neutro ganancia">—</span>'
    )
    return f"""
<li class="fila fila--total">
  <div class="fila__nombre"><strong>Total</strong>{invertido}</div>
  <span class="mini"></span>
  <span class="num">{_dinero(p.total, p.moneda)}
    <small class="num--{_tono(p.cambio_24h)}">{_pct(p.cambio_24h)} 24 h</small></span>
  {ganancia}
</li>"""


NOMBRES_ORDEN = {
    "valor": "Valor",
    "24h": "24 h",
    "ganancia": "Ganancia",
    "tuyo": "Tu orden",
    "rsi": "RSI",
    "nombre": "Nombre",
}


def _ordenes(elegido: str, ordenes: tuple = ORDENES, que: str = "orden") -> str:
    """que es el parámetro de la dirección: orden en la cartera, vigilo en lo otro."""
    botones = "".join(
        f'<button class="orden" type="button" data-{que}="{o}" '
        f'aria-pressed="{"true" if o == elegido else "false"}">'
        f"{NOMBRES_ORDEN[o]}</button>"
        for o in ordenes
    )
    return f'<div class="ordenes" role="group" aria-label="Ordenar por">{botones}</div>'


# Una cartera con dos monedas, a trazo: la del vacío de la cartera.
DIBUJO_VACIO = (
    '<svg class="vacia__dibujo" viewBox="0 0 120 90" aria-hidden="true">'
    '<rect x="14" y="26" width="84" height="54" rx="10"/>'
    '<path d="M14 40 H98 M76 53 h22 v14 h-22 a7 7 0 0 1 0 -14 Z"/>'
    '<circle class="vacia__moneda" cx="58" cy="18" r="11"/>'
    '<circle class="vacia__moneda vacia__moneda--2" cx="86" cy="12" r="8"/>'
    "</svg>"
)


def _cartera_vacia(p: Panel) -> str:
    if p.faltan:
        # Hay cartera, pero el bot aún no ha guardado precios de ninguna.
        nombres = ", ".join(_nombre(c) for c in p.faltan)
        texto = (
            f"<p>Tienes {nombres}, pero el bot aún no ha guardado su precio. "
            "En cuanto lo haga, saldrá aquí.</p>"
        )
    else:
        texto = (
            "<p>Aquí verás lo que vale cada cripto, lo que ganas y su gráfica. "
            "Para empezar, escríbele al bot:</p>"
            '<ul class="vacia__pasos">'
            "<li><code>/compra bitcoin 0.01 600</code><span>lo que compraste y "
            "lo que pagaste</span></li>"
            "<li><code>/venta bitcoin 0.005 350</code><span>cuando vendas, y lo "
            "que te dieron</span></li>"
            "<li><code>/importar</code><span>y le mandas el CSV de Binance, "
            "Kraken o Coinbase</span></li>"
            "</ul>"
        )
    cuerpo = f'<div class="vacia">{DIBUJO_VACIO}<div>{texto}</div></div>'
    return _tarjeta("Lo que tienes", cuerpo, 2, "ancha", clave="cartera")


def _cartera(p: Panel, hoy: date) -> str:
    if not p.filas:
        return _cartera_vacia(p)
    filas = "".join(_fila(f, p.moneda) + _su_detalle(p, f, hoy) for f in p.filas)
    # Con una sola cripto el total sería la misma fila repetida.
    if len(p.filas) > 1:
        filas += _fila_total(p)
    faltan = ""
    if p.faltan:
        nombres = ", ".join(_nombre(c) for c in p.faltan)
        faltan = f'<p class="nota">Sin precio guardado todavía: {nombres}.</p>'
    cuerpo = f'<ul class="lista lista--cartera">{filas}</ul>{faltan}{_sitios(p)}'
    # Con una sola no hay nada que ordenar.
    junto = _ordenes(p.orden) if len(p.filas) > 1 else ""
    titulo = f"Lo que tienes{_cuenta(len(p.filas))}"
    return _tarjeta(titulo, cuerpo, 2, "ancha", junto, "cartera")


def _ficha_pieza(f: Fila, z: Pieza, moneda: str) -> str:
    """Lo que sale en la burbuja al pasar por encima. En un template, que dentro de
    la pieza no se ve ni lo lee nadie."""
    filas = [
        ("Precio", _importe(f.precio, moneda)),
        ("Lo que tienes", _dinero(f.valor, moneda)),
        ("Pesa", _pct(z.peso, signo=False)),
    ]
    if f.cambio_24h is not None:
        filas.append(
            (
                "En 24 h",
                f'<span class="num--{_tono(f.cambio_24h)}">{_pct(f.cambio_24h)}</span>',
            )
        )
    if f.ganancia is not None and f.porcentaje is not None:
        filas.append(
            (
                "Ganas" if f.ganancia >= 0 else "Pierdes",
                f'<span class="num--{_tono(f.ganancia)}">'
                f"{_dinero(abs(f.ganancia), moneda)} · {_pct(f.porcentaje)}</span>",
            )
        )
    linea = _mini(f.linea, _tono(f.cambio_24h)) if len(f.linea) > 1 else ""
    datos = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in filas)
    return (
        f"<template><strong>{_nombre(f.coin_id)}</strong>{linea}"
        f"<dl>{datos}</dl></template>"
    )


def _pieza(i: int, z: Pieza, ficha: str = "") -> str:
    otras = z.coin_id == OTRAS
    nombre = "Otras" if otras else _nombre(z.coin_id)
    corto = nombre if otras else escape((de_id(z.coin_id) or nombre).upper())
    pct = _pct(z.cambio_24h) if z.cambio_24h is not None else "—"
    titulo = f"{nombre}: {_pct(z.peso, signo=False)} de la cartera, {pct} en 24 h"
    gana = "—"
    if z.gana is not None:
        gana = _pct(z.gana)
        titulo += f", {gana} desde que compraste"
    estilo = (
        f"--x:{z.x:.3f}%;--y:{z.y:.3f}%;--w:{z.ancho:.3f}%;--h:{z.alto:.3f}%;--i:{i}"
    )
    tinte = f'data-gano="{nivel(z.gana, NIVELES_GANO)}"'
    dentro = (
        f'<span class="pieza__dentro"><span class="pieza__nombre" '
        f'data-corto="{corto}">{nombre}</span>'
        f'<span class="pieza__pct si-hoy">{pct}</span>'
        f'<span class="pieza__pct si-gano">{gana}</span></span>'
    )
    clase = f"pieza pieza--{nivel(z.cambio_24h)}"
    # Otras no tiene fila a la que ir: se queda en un cuadro sin botón.
    if otras:
        return (
            f'<span class="{clase}" style="{estilo}" {tinte} '
            f'title="{titulo}">{dentro}</span>'
        )
    return (
        f'<button class="{clase}" type="button" style="{estilo}" {tinte} '
        f'title="{titulo}" data-abre="d-{escape(z.coin_id)}" '
        f'aria-label="{titulo}">{dentro}{ficha}</button>'
    )


# El pulsado lo pone el JS, que es quien se acuerda.
_TINTES = (
    '<div class="ordenes" role="group" aria-label="De qué va el color">'
    '<button class="tinte" type="button" data-tinte="hoy" '
    'aria-pressed="true">24 h</button>'
    '<button class="tinte" type="button" data-tinte="gano" '
    'aria-pressed="false">Lo que gano</button></div>'
)


def _mosaico(p: Panel) -> str:
    piezas = mosaico(p.filas)
    if not piezas:
        return ""
    suyas = {f.coin_id: f for f in p.filas}
    fichas = [
        _ficha_pieza(suyas[z.coin_id], z, p.moneda) if z.coin_id in suyas else ""
        for z in piezas
    ]
    # Sin lo que costó ninguna, el otro color saldría todo gris.
    junto = _TINTES if any(z.gana is not None for z in piezas) else ""
    cuerpo = f"""
<p class="nota">Cada una ocupa lo que pesa en tu cartera, y el color es
  <span class="si-hoy">cómo va en 24 h</span><span class="si-gano">lo que ganas o
  pierdes con ella desde que compraste</span>. Tócala para ver su detalle.</p>
<div class="mosaico" role="group" aria-label="Tu cartera en un mosaico">
  {"".join(_pieza(i, z, fichas[i]) for i, z in enumerate(piezas))}
</div>"""
    return _tarjeta("Cómo va cada una", cuerpo, 2, "ancha", junto, "mosaico")


# Lo sin apuntar va sin icono: el ❔ en claro casi no se ve, y el punto ya lo dice.
ICONOS_SITIO = {"exchange": "🏦 ", "monedero": "🔐 ", "otro": "📦 ", "nada": ""}


def _sitio(s: Sitio, moneda: str) -> str:
    criptos = ", ".join(_nombre(c) for c in s.criptos)
    return (
        f'<li class="sitio sitio--{s.tipo}">'
        f'<span class="sitio__punto" aria-hidden="true"></span>'
        f"<span>{ICONOS_SITIO[s.tipo]}{escape(s.nombre)}"
        f"<small>{criptos}</small></span>"
        f'<span class="sitio__cifras"><b>{_pct(s.peso, signo=False)}</b>'
        f"{_dinero(s.valor, moneda)}</span></li>"
    )


def _sitios(p: Panel) -> str:
    """Dónde está lo que tienes, con lo apuntado en /herencia."""
    if not p.sitios:
        return ""
    trozos = "".join(
        f'<span class="sitios__trozo sitio--{s.tipo}" '
        f'style="--peso:{s.peso:.2f}" title="{escape(s.nombre)}"></span>'
        for s in p.sitios
    )
    fuera = en_exchanges(p.sitios)
    resumen = (
        f"{_pct(fuera, signo=False)} en exchanges" if fuera else "nada en exchanges"
    )
    falta = ""
    if any(s.tipo == "nada" for s in p.sitios):
        falta = (
            '<p class="nota">Lo de las demás se apunta con '
            "<code>/herencia btc Ledger</code>.</p>"
        )
    return f"""
  <div class="sitios">
    <p class="sitios__titulo">Dónde está <span>· {resumen}</span></p>
    <div class="sitios__barra" role="img"
         aria-label="Lo que hay en cada sitio">{trozos}</div>
    <ul>{"".join(_sitio(s, p.moneda) for s in p.sitios)}</ul>{falta}
  </div>"""


def _rsi(valor: float | None) -> str:
    if valor is None:
        return ""
    zona = zona_rsi(valor)
    texto = {"caliente": " · sobrecompra", "fria": " · sobreventa"}.get(zona, "")
    clase = f"pastilla pastilla--{zona or 'neutro'} pastilla--rsi"
    return f'<span class="{clase}">RSI {valor:.0f}{texto}</span>'


def _racha_cripto(v: Vigilada) -> str:
    r = v.racha
    if r is None:
        return ""
    lado = "subiendo" if r.sube else "bajando"
    # Si llega hasta el primer día guardado, puede venir de antes.
    cuantos = f"{'' if r.entera else 'al menos '}{r.dias} días"
    return (
        f'<span class="pastilla pastilla--{"sube" if r.sube else "baja"} '
        f'pastilla--rsi" title="Como /racha: desde el cierre del '
        f'{r.desde:%d/%m}">{"🔥" if r.sube else "🧊"} {cuantos} {lado} · '
        f"{_pct(r.cambio)}</span>"
    )


# El ámbar va con el naranja de los avisos: un amarillo no se lee en claro.
LUCES = {
    "verde": ("sube", "🟢 luz verde"),
    "ambar": ("caliente", "🟡 luz ámbar"),
    "rojo": ("baja", "🔴 luz roja"),
}


def _semaforo(v: Vigilada) -> str:
    s = v.semaforo
    if s is None:
        return ""
    clase, texto = LUCES[s.luz]
    favor = sum(x.valor > 0 for x in s.votos)
    contra = sum(x.valor < 0 for x in s.votos)
    motivos = " · ".join(x.nombre for x in s.votos)
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" '
        f'title="Como /semaforo, sin el funding: {favor} a favor y {contra} en '
        f'contra ({escape(motivos)})">{texto}</span>'
    )


# El azul de Elder es el "ni una cosa ni otra": va en gris, como lo neutro.
IMPULSOS = {
    "verde": ("sube", "🟩 impulso verde"),
    "rojo": ("baja", "🟥 impulso rojo"),
    "azul": ("neutro", "🟦 impulso azul"),
}


def _impulso(v: Vigilada) -> str:
    i = v.impulso
    if i is None:
        return ""
    clase, texto = IMPULSOS[i.hoy]
    dias = "desde hoy" if i.racha == 1 else f"{i.racha} días así"
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" '
        f'title="Como /impulso: la media de 13 días y el MACD, {dias}">{texto}</span>'
    )


def _supertrend(v: Vigilada, moneda: str) -> str:
    s = v.supertrend
    if s is None:
        return ""
    flecha, lado = ("↗", "sube") if s.sube else ("↘", "baja")
    # La distancia sale con signo: por debajo del precio es negativa.
    return (
        f'<span class="pastilla pastilla--{lado} pastilla--rsi" '
        f'title="Como /supertrend: se daría la vuelta a {_importe(s.linea, moneda)}'
        f', a un {_pct(abs(s.distancia), signo=False)}">{flecha} supertrend</span>'
    )


def _lateral(v: Vigilada) -> str:
    lat = v.lateral
    if lat is None:
        return ""
    if lat.zona == "lado":
        clase, texto = "neutro", "↔ de lado"
    else:
        clase = "sube" if lat.hacia == "sube" else "baja"
        texto = "📏 con tendencia"
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" '
        f'title="Como /lateral: choppiness de {lat.valor:.0f} en '
        f'{lateral_.PERIODO} días">'
        f"{texto}</span>"
    )


def _td(v: Vigilada) -> str:
    t = v.td
    if t is None:
        return ""
    flecha, hacia = ("↓", "a la baja") if t.lado == "baja" else ("↑", "al alza")
    if t.cuenta == td_.NUEVE:
        # Nueve a la baja es posible suelo: la pastilla va del color de lo que viene.
        clase = "sube" if t.lado == "baja" else "baja"
        texto = f"🔢 TD 9 {flecha}"
        suelo = "posible suelo" if t.lado == "baja" else "posible techo"
        dice = f"Como /td: hoy ha completado el nueve {hacia}, {suelo}"
    else:
        clase = "neutro"
        texto = f"🔢 TD {t.cuenta}/{td_.NUEVE} {flecha}"
        falta = td_.NUEVE - t.cuenta
        dice = (
            f"Como /td: {t.cuenta} cierres seguidos {hacia} contra el de cuatro "
            f"días antes; le {'falta 1' if falta == 1 else f'faltan {falta}'} "
            "para el nueve"
        )
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" title="{dice}">'
        f"{texto}</span>"
    )


def _maximo(v: Vigilada, moneda: str) -> str:
    m = v.maximo
    if m is None:
        return ""
    cuando = m.cuando.astimezone()
    dice = (
        f"Lo más alto de los últimos {m.dias} días: {_importe(m.precio, moneda)} "
        f"el {cuando:%d/%m}"
    )
    if m.en_el:
        texto, clase = f"🏔️ en máximos de {m.dias} días", "sube"
    else:
        texto, clase = f"🏔️ a {_pct(-m.lejos)} del máximo", "neutro"
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" title="{dice}">'
        f"{texto}</span>"
    )


def _pico_volumen(v: Vigilada, moneda: str) -> str:
    p = v.volumen
    if p is None:
        return ""
    simbolo = SIMBOLOS.get(moneda, moneda.upper() + " ")
    veces = f"{p.veces:.1f}".replace(".", ",")
    dice = (
        f"Se han negociado {simbolo}{grande(p.actual)} en 24 h, {veces} veces lo "
        f"normal de 30 días ({simbolo}{grande(p.normal)}). Suele haber noticia detrás"
    )
    return (
        f'<span class="pastilla pastilla--caliente pastilla--rsi" title="{dice}">'
        f"📢 volumen ×{veces}</span>"
    )


def _macd(v: Vigilada) -> str:
    m = v.macd
    if m is None or m.cruce_hace is None:
        return ""
    cuando = {0: "hoy", 1: "ayer"}.get(m.cruce_hace, f"hace {m.cruce_hace} días")
    corto = {0: "hoy", 1: "ayer"}.get(m.cruce_hace, f"hace {m.cruce_hace} d")
    if m.arriba:
        flecha, clase = "↗", "sube"
        dice = f"Como /macd: {cuando} ha pasado por encima de su señal, coge empuje"
    else:
        flecha, clase = "↘", "baja"
        dice = f"Como /macd: {cuando} ha caído por debajo de su señal, pierde empuje"
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" title="{dice}">'
        f"MACD {flecha} {corto}</span>"
    )


def _divergencia(v: Vigilada) -> str:
    p = v.divergencia
    if p is None:
        return ""
    a, b = p.antes, p.ahora
    if p.maximos:
        texto, clase = "⚠️ divergencia bajista", "baja"
        dice = (
            f"Como /divergencia: el {b.dia:%d/%m} hizo un máximo más alto que el del "
            f"{a.dia:%d/%m}, pero el RSI bajó de {round(a.rsi)} a {round(b.rsi)}: "
            "le falta fuerza a la subida"
        )
    else:
        texto, clase = "⚠️ divergencia alcista", "sube"
        dice = (
            f"Como /divergencia: el {b.dia:%d/%m} hizo un mínimo más bajo que el del "
            f"{a.dia:%d/%m}, pero el RSI subió de {round(a.rsi)} a {round(b.rsi)}: "
            "a la bajada le falta fuerza"
        )
    if v.divergencia_abierta:
        dice += ". El pico es de hace nada y aún puede moverse"
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" title="{dice}">'
        f"{texto}</span>"
    )


# Las que, según venía, apuntan a subida o a bajada. El doji no se moja.
VELAS_SUBE = {"martillo", "martillo_invertido", "envolvente_alza"}
VELAS_BAJA = {"colgado", "fugaz", "envolvente_baja"}


def _vela(v: Vigilada) -> str:
    if v.vela is None or v.vela.clave not in PATRONES:
        return ""
    emoji, nombre, lectura = PATRONES[v.vela.clave]
    clase = (
        "sube"
        if v.vela.clave in VELAS_SUBE
        else "baja"
        if v.vela.clave in VELAS_BAJA
        else "neutro"
    )
    lectura = lectura[0].upper() + lectura[1:]
    dice = f"Como /patron: la vela de ayer, {nombre.lower()}. {lectura}"
    return (
        f'<span class="pastilla pastilla--{clase} pastilla--rsi" title="{dice}">'
        f"{emoji} {nombre.lower()} ayer</span>"
    )


def _quieta(v: Vigilada) -> str:
    c = v.calma
    if c is None:
        return ""
    rango, normal = (f"{x:.1f}".replace(".", ",") for x in (c.rango, c.normal))
    dice = (
        f"Como /tormenta: en 7 días se ha movido un {rango} %, y en una semana normal, "
        f"un {normal} %. Suele ir antes de un movimiento fuerte, sin decir hacia dónde"
    )
    return (
        f'<span class="pastilla pastilla--neutro pastilla--rsi" title="{dice}">'
        "🤫 muy quieta</span>"
    )


def _bollinger(v: Vigilada, moneda: str) -> str:
    b = v.bandas
    if b is None:
        return ""
    if b.zona == "encima":
        tono, texto = "caliente", "🔥 sobre la banda"
        dice = (
            f"por encima de la banda alta ({_importe(b.alta, moneda)}): muy estirada. "
            "Suele volver hacia la media, aunque en una subida fuerte puede seguir ahí"
        )
    else:
        tono, texto = "fria", "🧊 bajo la banda"
        dice = (
            f"por debajo de la banda baja ({_importe(b.baja, moneda)}): muy aplastada. "
            "Suele rebotar hacia la media, aunque en una caída fuerte puede seguir ahí"
        )
    return (
        f'<span class="pastilla pastilla--{tono} pastilla--rsi" '
        f'title="Como /bollinger: está {dice}">{texto}</span>'
    )


def _insignias(v: Vigilada, moneda: str) -> str:
    dentro = (
        _semaforo(v)
        + _impulso(v)
        + _supertrend(v, moneda)
        + _lateral(v)
        + _td(v)
        + _maximo(v, moneda)
        + _pico_volumen(v, moneda)
        + _macd(v)
        + _divergencia(v)
        + _vela(v)
        + _quieta(v)
        + _bollinger(v, moneda)
        + _rsi(v.rsi)
        + _racha_cripto(v)
    )
    return f'<span class="fila__pastillas">{dentro}</span>' if dentro else ""


def _proximo(v: Vigilada, moneda: str) -> str:
    lados = []
    if v.arriba is not None:
        lados.append(f"<span>↑ {_importe(v.arriba, moneda)}</span>")
    if v.abajo is not None:
        lados.append(f"<span>↓ {_importe(v.abajo, moneda)}</span>")
    if not lados:
        return ""
    return f'<small class="proximo">avisa en {" · ".join(lados)}</small>'


def _boton_abrir(coin_id: str, id_: str) -> str:
    return f"""<button class="abrir" type="button"
      aria-expanded="false" aria-controls="{id_}"
      aria-label="Ver el detalle de {_nombre(coin_id)}"></button>"""


def _boton_estrella(coin_id: str) -> str:
    nombre = _nombre(coin_id)
    return (
        f'<button class="estrella" type="button" data-estrella="{escape(coin_id)}" '
        f'aria-pressed="false" aria-label="Fijar {nombre} arriba" '
        'title="Fijarla arriba">★</button>'
    )


def _rango_dia(v: Vigilada, moneda: str) -> str:
    r = v.rango
    if r is None:
        return ""
    texto = (
        f"En 24 h, entre {_importe(r.minimo, moneda)} y {_importe(r.maximo, moneda)}"
    )
    return (
        f'<span class="rango-dia" role="img" title="{texto}" '
        f'aria-label="{texto}; ahora, al {r.donde * 100:.0f} % del camino">'
        f'<i class="rango-dia__punto rango-dia__punto--{_tono(v.cambio_24h)}" '
        f'style="--donde:{r.donde * 100:.1f}%"></i></span>'
    )


def _vigilada(
    v: Vigilada,
    moneda: str,
    marca: str = "",
    abre: bool = False,
    sale: str = "",
    fijable: bool = False,
) -> str:
    """sale son los filtros con los que se queda en la lista."""
    tono = _tono(v.cambio_24h)
    precio = "" if v.precio is None else f' data-cotiza="{v.precio}"'
    id_ = f"dv-{escape(v.coin_id)}"
    clase, boton = "fila fila--corta", ""
    if abre:
        clase += f' fila--abre" data-abre="{id_}'
        boton = _boton_abrir(v.coin_id, id_)
    if fijable:
        boton += _boton_estrella(v.coin_id)
    return f"""
<li class="{clase}" data-busca="{escape(busca(v.coin_id))}"
    data-pk="v-{escape(v.coin_id)}"{precio}{f' data-sale="{sale}"' if sale else ""}>
  <div class="fila__nombre">
    <strong>{_enlace(v.coin_id)}{boton}{marca}</strong>
    <small>{escape(describir(v.watch, moneda))}</small>
    {_proximo(v, moneda)}
    {_insignias(v, moneda)}
  </div>
  {_mini(v.linea, tono)}
  <span class="num" data-k="p-{escape(v.coin_id)}">{_copiable(v.precio, moneda)}
    <small class="num--{tono}">{_pct(v.cambio_24h)}</small>
    {_rango_dia(v, moneda)}</span>
</li>"""


NOMBRES_FILTRO = {
    "todas": "Todas",
    "suben": "Suben",
    "bajan": "Bajan",
    "faltan": "No las tengo",
    "alza": "Al subir",
    "baja": "Al bajar",
    "paradas": "Paradas",
}


def _filtros(filtros: dict[str, set], lista: str) -> str:
    """lista es de quién son: cada una se acuerda del suyo."""
    # El pulsado lo pone el JS, que es quien se acuerda.
    botones = "".join(
        f'<button class="filtro" type="button" data-filtro="{cual}" '
        f'aria-pressed="{"true" if cual == "todas" else "false"}">'
        f"{NOMBRES_FILTRO[cual]} <small>{len(cuales)}</small></button>"
        for cual, cuales in filtros.items()
    )
    return (
        f'<div class="filtros" data-lista="{lista}" role="group" '
        'aria-label="Cuáles ver">' + botones + "</div>"
    )


def _vigiladas(p: Panel, hoy: date) -> str:
    if not p.vigiladas:
        cuerpo = '<p class="vacio">No vigilas ninguna. Prueba con /vigilar btc 5%</p>'
    else:
        alta, baja = extremos_24h(p.vigiladas)
        marcas = {
            alta: ' <span class="pastilla pastilla--sube pastilla--marca">'
            "▲ la que más sube</span>",
            baja: ' <span class="pastilla pastilla--baja pastilla--marca">'
            "▼ la que más baja</span>",
        }
        # Las que tienes salen igual que en la cartera, con lo tuyo.
        conocidas = p.sin_tener | {f.coin_id: f for f in p.filas}
        filtros = filtros_vigiladas(p.vigiladas, {f.coin_id for f in p.filas})
        filas = ""
        for v in ordenar_vigiladas(p.vigiladas, p.orden_vigilo):
            f = conocidas.get(v.coin_id)
            sale = " ".join(k for k, ids in filtros.items() if v.coin_id in ids)
            marca = marcas.get(v.coin_id, "")
            varias = len(p.vigiladas) > 1
            filas += _vigilada(v, p.moneda, marca, f is not None, sale, varias)
            if f:
                filas += _su_detalle(p, f, hoy, "dv")
        cuerpo = f'<ul class="lista lista--vigilo">{filas}</ul>'
        if filtros:
            nada = '<p class="vacio filtro__nada" hidden>Ahora mismo, ninguna.</p>'
            cuerpo = _filtros(filtros, "vigilo") + cuerpo + nada
    titulo = f"Lo que vigilo{_cuenta(len(p.vigiladas))}"
    junto = ""
    if len(p.vigiladas) > 1:
        junto = _ordenes(p.orden_vigilo, ORDENES_VIGILO, "vigilo")
    return _tarjeta(titulo, cuerpo, 3, junto=junto, clave="vigilo")


def _cercania(a: Alerta) -> str:
    if a.cercania is None:
        return ""
    # La cifra ya está al lado: para un lector de pantalla sería repetirla.
    return (
        '<span class="cercania" aria-hidden="true" title="Llena, a punto de saltar; '
        f'vacía, le falta un {LEJOS_ALERTA} % o más">'
        f'<span style="width:{a.cercania:.1f}%"></span></span>'
    )


def _alerta(a: Alerta, moneda: str, cerca: bool = False, sale: str = "") -> str:
    flecha = "↑" if a.sube else "↓"
    nombre = "Tu cartera" if a.coin_id == "cartera" else _nombre(a.coin_id)
    # Sin rojo ni verde: que falte un 5 % no es ni bueno ni malo.
    if a.pausada:
        vuelve = f"con /reanudar {a.id}"
        if a.pausada_hasta:
            vuelve = f"el {a.pausada_hasta.astimezone():%d/%m a las %H:%M}"
        falta = (
            '<span class="num num--neutro">En pausa'
            f"<small>vuelve {vuelve}</small></span>"
        )
    elif a.dormida:
        falta = (
            '<span class="num num--neutro">Ya avisó'
            "<small>vuelve a vigilar al alejarse</small></span>"
        )
    elif a.alcanzada:
        falta = (
            '<span class="num num--listo">Ya está'
            "<small>sale en el próximo aviso</small></span>"
        )
    elif a.falta is not None:
        falta = (
            f'<span class="num">{_pct(abs(a.falta), signo=False)}'
            f"<small>le falta {'subir' if a.sube else 'bajar'}</small></span>"
        )
    else:
        falta = '<span class="num num--neutro">—<small>sin precio</small></span>'

    nota = f"<small>📝 {escape(a.nota)}</small>" if a.nota else ""
    siempre = (
        ' <span class="siempre" title="Avisa cada vez">🔁</span>' if a.repite else ""
    )
    clase = "fila fila--alerta fila--cerca" if cerca else "fila fila--alerta"
    aviso = ' · <span class="cerca">la más cerca</span>' if cerca else ""
    return f"""
<li class="{clase}" data-busca="{escape(busca(a.coin_id))}"{
        f' data-sale="{sale}"' if sale else ""
    }>
  <div class="fila__nombre">
    <strong>{nombre} <span class="flecha">{flecha}</span>
      {_importe(a.objetivo, moneda)}{siempre}</strong>
    <small>#{a.id} · ahora {_importe(a.precio, moneda)}{aviso}</small>{nota}
  </div>
  {falta}
  {_cercania(a)}
</li>"""


def _avisado(u: Ultimo, moneda: str, ahora: datetime) -> str:
    a = u.aviso
    flecha = "🔺 Subió" if a.sube else "🔻 Bajó"
    cuando = a.cuando.astimezone()
    if u.desde_entonces is None:
        movido = '<span class="num num--neutro">—<small>sin precio</small></span>'
    else:
        movido = (
            f'<span class="num num--{_tono(u.desde_entonces)}">'
            f"{_pct(u.desde_entonces)}<small>desde entonces</small></span>"
        )
    return f"""
<li class="fila fila--alerta" data-busca="{escape(busca(u.coin_id))}">
  <div class="fila__nombre">
    <strong>{_nombre(u.coin_id)}</strong>
    <small>{flecha} a {_importe(a.precio, moneda)} · <time
      datetime="{cuando.isoformat()}" title="{cuando:%d/%m/%Y %H:%M}">\
{hace(a.cuando, ahora)}</time></small>
  </div>
  {movido}
</li>"""


def _avisados(p: Panel, ahora: datetime) -> str:
    lista = ultimos_avisos(p)
    if not lista:
        return ""
    filas = "".join(_avisado(u, p.moneda, ahora) for u in lista)
    return (
        '<h3 class="avisados">Lo último que te avisé</h3>'
        f'<ul class="lista">{filas}</ul>'
    )


def _alertas(p: Panel, ahora: datetime) -> str:
    if not p.alertas:
        cuerpo = (
            '<p class="vacio">No tienes alertas puestas. '
            "Con /alerta btc 70000 te aviso una vez al llegar.</p>"
        )
    else:
        # Ya vienen ordenadas por lo que les falta. Las que ya han llegado tienen
        # su propio "Ya está", y con una sola no hay nada que comparar.
        pendientes = [
            a
            for a in p.alertas
            if a.falta is not None and not (a.alcanzada or a.dormida or a.pausada)
        ]
        cerca = pendientes[0] if len(p.alertas) > 1 and pendientes else None
        filtros = filtros_alertas(p.alertas)
        filas = ""
        for a in p.alertas:
            sale = " ".join(k for k, ids in filtros.items() if a.id in ids)
            filas += _alerta(a, p.moneda, a is cerca, sale)
        cuerpo = f'<ul class="lista">{filas}</ul>'
        if filtros:
            cuerpo = _filtros(filtros, "alertas") + cuerpo
    titulo = f"Alertas pendientes{_cuenta(len(p.alertas))}"
    return _tarjeta(titulo, cuerpo + _avisados(p, ahora), 4, clave="alertas")


def _reciente(r: Reciente, moneda: str) -> str:
    compra = r.tipo == "compra"
    # En una venta, que luego baje es acertar: el color va al revés.
    tono = _tono(r.cambio if compra else -(r.cambio or 0))
    lado = "desde la compra" if compra else "desde que vendiste"
    cambio_ = (
        f'<span class="num num--{tono}">{_pct(r.cambio)}<small>{lado}</small></span>'
        if r.cambio is not None
        else '<span class="num num--neutro">—<small>sin precio</small></span>'
    )
    nota = f"<small>📝 {escape(r.nota)}</small>" if r.nota else ""
    return f"""
<li class="fila fila--alerta">
  <div class="fila__nombre">
    <strong><span class="tipo tipo--{r.tipo}">{"▲" if compra else "▼"}</span>
      {"Compra" if compra else "Venta"} de {_nombre(r.coin_id)}</strong>
    <small><span class="dinero">{_cantidad(r.cantidad)}</span> a
      {_importe(r.precio, moneda)} · {r.cuando.astimezone():%d/%m}</small>{nota}
  </div>
  {cambio_}
</li>"""


DE_TIPO = {
    "compra": ("▲", "Compra", "desde la compra"),
    "venta": ("▼", "Venta", "desde que vendiste"),
    "recompensa": ("✦", "Recompensa", "desde que llegó"),
    "traspaso": ("⇢", "Traspaso", ""),
}


def _apunte(a: Apunte, moneda: str) -> str:
    signo, nombre, lado = DE_TIPO.get(a.tipo, ("•", a.tipo.title(), "desde entonces"))
    # En una venta, que luego baje es acertar, como en _reciente.
    tono = _tono(a.cambio if a.tipo != "venta" else -(a.cambio or 0))
    if a.cambio is None:
        tono, lado = "neutro", "" if a.tipo == "traspaso" else "sin precio"
    cuando = a.cuando.astimezone()
    por = f" por {_dinero(a.coste, moneda)}" if a.coste else ""
    cada = ""
    if a.coste and a.cantidad:
        cada = f" · a {_importe(a.coste / a.cantidad, moneda)}"
    nota = f"<small>📝 {escape(a.nota)}</small>" if a.nota else ""
    return f"""
<li class="fila fila--alerta" data-tipo="{escape(a.tipo)}"
    data-cripto="{escape(a.coin_id)}" data-ano="{cuando.year}"
    data-coste="{a.coste or 0}" data-nota="{escape(a.nota or "")}">
  <div class="fila__nombre">
    <strong><span class="tipo tipo--{escape(a.tipo)}">{signo}</span>
      {nombre} de {_nombre(a.coin_id)}</strong>
    <small><span class="dinero">{_cantidad(a.cantidad)}</span>{por}{cada}</small>
    <small>{cuando:%d/%m/%Y} · #{a.id}</small>{nota}
  </div>
  <span class="num num--{tono}">{_pct(a.cambio)}<small>{lado}</small></span>
</li>"""


def _opciones(que: str, todas: str, opciones: list[tuple[str, str]]) -> str:
    """Un desplegable para filtrar. Con una sola opción no hay nada que elegir."""
    if len(opciones) < 2:
        return ""
    lista = "".join(
        f'<option value="{escape(valor)}">{escape(texto)}</option>'
        for valor, texto in opciones
    )
    nombre = "año" if que == "ano" else que
    return (
        f'<select data-filtro="{que}" aria-label="Filtrar por {nombre}">'
        f'<option value="">{todas}</option>{lista}</select>'
    )


def movimientos(lista: list[Apunte], moneda: str) -> str:
    """Lo de dentro del diálogo de movimientos. Se pide al abrirlo: con años de
    compras pesaría demasiado en el refresco de cada minuto."""
    criptos = sorted({a.coin_id for a in lista})
    tipos = [t for t in DE_TIPO if any(a.tipo == t for a in lista)]
    años = sorted({a.cuando.astimezone().year for a in lista}, reverse=True)
    filtros = (
        _opciones(
            "cripto", "Todas", [(c, c.replace("-", " ").title()) for c in criptos]
        )
        + _opciones("tipo", "Todo", [(t, DE_TIPO[t][1] + "s") for t in tipos])
        + _opciones("ano", "Siempre", [(str(a), str(a)) for a in años])
    )
    if any(a.nota for a in lista):
        filtros += (
            '<input type="search" data-filtro="nota" placeholder="En la nota"'
            ' aria-label="Buscar en la nota" autocomplete="off" spellcheck="false">'
        )
    simbolo = escape(SIMBOLOS.get(moneda, moneda.upper() + " "))
    filas = "".join(_apunte(a, moneda) for a in lista)
    return f"""
<div class="todos__filtros">{filtros}</div>
<p class="todos__cuenta" aria-live="polite" data-simbolo="{simbolo}"></p>
<ul class="lista todos__lista" tabindex="0" aria-label="Tus movimientos">{filas}</ul>"""


def _limite(p: Panel) -> str:
    li = p.limite
    if li is None:
        return ""
    if li.pasado:
        tono, queda = "baja", f"te has pasado {_dinero(-li.falta, p.moneda)}"
    elif li.cerca:
        tono, queda = "aviso", f"te quedan {_dinero(li.falta, p.moneda)}"
    else:
        tono, queda = "sube", f"te quedan {_dinero(li.falta, p.moneda)}"
    # Con cero, _importe saca cuatro decimales como a los precios pequeños.
    lleva = "nada" if not li.gastado else _dinero(li.gastado, p.moneda)
    return f"""
<div class="limite limite--{tono}">
  <p><strong>Compras de este mes</strong>
    <span>{lleva} de {_dinero(li.limite, p.moneda)}</span></p>
  <span class="limite__barra"><span style="width:{min(li.hecho, 100):.1f}%">
  </span></span>
  <small>{queda}</small>
</div>"""


def _comisiones(p: Panel, año: int) -> str:
    c = p.comisiones
    if c is None:
        return ""
    sobre = (
        f", el {_pct(c.porcentaje, signo=False)} de lo que has movido"
        if c.porcentaje is not None
        else ""
    )
    return (
        f'<p class="nota comisiones">🧾 En {año} llevas '
        f"<b>{_dinero(c.total, p.moneda)}</b> en comisiones{sobre}.</p>"
    )


def _recompensas(p: Panel, año: int) -> str:
    if p.recompensas is None:
        return ""
    return (
        f'<p class="nota comisiones">🪙 En {año} te han llegado '
        f"<b>{_dinero(p.recompensas, p.moneda)}</b> en recompensas, lo que valían "
        "al llegar. También cuentan para la Renta.</p>"
    )


def _hacienda(p: Panel, año: int) -> str:
    h = p.hacienda
    if h is None:
        return ""
    menos = ""
    if h.restado:
        menos = f", menos {_dinero(h.restado, p.moneda)} que perdiste otros años"
    if h.ganancia > 0:
        cuenta = (
            f"<b>+{_dinero(h.ganancia, p.moneda)}</b> de ganancia{menos}: a Hacienda "
            f"le tocarían unos <b>{_dinero(h.total, p.moneda)}</b>"
        )
    else:
        cuenta = f"<b>{_dinero(h.ganancia, p.moneda)}</b>: por ahora no le tocaría nada"
    sin = f" Sin contar {h.sin_datos} sin lo que cobraste." if h.sin_datos else ""
    return (
        f'<p class="nota comisiones">🏛️ Con lo vendido en {año} llevas '
        f"{cuenta}.{sin}</p>"
    )


def _recientes(p: Panel, año: int) -> str:
    # Sin movimientos ni límite no la saco: el que no usa /compra no la echa de menos.
    if not p.recientes and p.limite is None:
        return ""
    filas = "".join(_reciente(r, p.moneda) for r in p.recientes)
    lista = f'<ul class="lista">{filas}</ul>' if filas else ""
    if p.recientes:
        # El href lo completa el JS al pulsar: tiene que llevar la clave o la sesión.
        csv = (
            '<a class="descargar" href="movimientos.csv" download '
            'title="Todas tus compras y ventas, para Excel">⬇ CSV</a>'
        )
        ver = ""
        if p.movimientos > len(p.recientes):
            ver = (
                '<p class="ver-todos"><button class="descargar" type="button">'
                f"Ver los {p.movimientos}</button></p>"
            )
        cuerpo = (
            _limite(p)
            + lista
            + ver
            + _comisiones(p, año)
            + _recompensas(p, año)
            + _hacienda(p, año)
        )
        return _tarjeta(
            "Tus últimos movimientos", cuerpo, 5, junto=csv, clave="movimientos"
        )
    # Solo con el límite es muy corta: que no se estire a lo alto de las fechas.
    return _tarjeta("Tus compras", _limite(p), 5, "corta", clave="movimientos")


def _falta(dia: date, hoy: date) -> str:
    dias = (dia - hoy).days
    if dias <= 1:
        return f'<span class="num num--listo">{"Hoy" if dias <= 0 else "Mañana"}</span>'
    return f'<span class="num">{dias}<small>días</small></span>'


def _barra_ciclo(hecho: float) -> str:
    return (
        '<span class="cercania" aria-hidden="true">'
        f'<span style="width:{hecho:.1f}%"></span></span>'
    )


def _ciclo(h: halving.Halving) -> str:
    """Para cuando hay cosas antes y el halving no entra en la lista."""
    dias = "falta 1 día" if h.faltan == 1 else f"faltan {h.faltan} días"
    return f"""
<div class="ciclo">
  <p><b>⛏️ Ciclo del halving</b> <span>{h.hecho:.0f} %</span></p>
  {_barra_ciclo(h.hecho)}
  <p class="nota">Del {h.anterior:%d/%m/%Y} al {h.siguiente:%d/%m/%Y}, más o menos:
    {dias}, como <code>/halving</code>.</p>
</div>"""


def _fechas(p: Panel, hoy: date) -> str:
    if not p.fechas:
        return ""
    h = halving.calcular(hoy)
    filas, esta = "", False
    for f in p.fechas:
        cuanto = barra = ""
        if f.clave == "halving":
            esta = True
            cuanto = f" · va el {h.hecho:.0f} % del ciclo"
            barra = _barra_ciclo(h.hecho)
        filas += f"""
<li class="fila fila--alerta">
  <div class="fila__nombre">
    <strong><span class="fecha__emoji" aria-hidden="true">{f.emoji}</span>
      {escape(f.que)}</strong>
    <small>{f.dia:%d/%m/%Y}{cuanto}</small>
  </div>
  {_falta(f.dia, hoy)}{barra}
</li>"""
    # Sin movimientos al lado se quedaría sola a media anchura.
    clase = "" if p.recientes or p.limite else "ancha"
    lista = f'<ul class="lista">{filas}</ul>{"" if esta else _ciclo(h)}'
    # Como el del CSV: la clave o la sesión se la pone el JS al pulsar.
    ics = (
        '<a class="descargar" href="fechas.ics" download '
        'title="Para añadirlas a tu calendario">⬇ Calendario</a>'
    )
    return _tarjeta("Próximas fechas", lista, 6, clase, ics, "fechas")


def _una_tesis(e: EnCurso, moneda: str) -> str:
    t = e.tesis
    if e.faltan == 0:
        cuando = "te pregunto hoy"
    else:
        cuando = f"faltan {e.faltan} {'día' if e.faltan == 1 else 'días'}"
    cambio = ""
    if e.cambio is not None:
        cambio = (
            f'<span class="pastilla pastilla--{_tono(e.cambio)}">'
            f"{_pct(e.cambio)}</span>"
        )
    return f"""
<li class="tesis">
  <div class="tesis__cabeza"><strong>{_nombre(t.coin_id)}</strong>{cambio}</div>
  <q>{escape(t.texto)}</q>
  <small>a {_importe(t.precio, moneda)} el {t.cuando.astimezone():%d/%m} · \
{cuando}</small>
  <span class="tesis__plazo" style="--hecho:{e.hecho:.3f}"
        title="{e.hecho * 100:.0f} % del plazo"><span></span></span>
</li>"""


def _tesis(p: Panel) -> str:
    """Las /tesis que esperan: por qué compraste y cómo va desde entonces."""
    if not p.tesis:
        return ""
    aciertos, juzgadas = p.aciertos
    junto = ""
    if juzgadas:
        junto = (
            f'<span class="tesis__marcador">Aciertas {aciertos} de {juzgadas}</span>'
        )
    lista = "".join(_una_tesis(e, p.moneda) for e in p.tesis)
    cuerpo = f'<ul class="tesis__lista">{lista}</ul>'
    # Con la de /prediccion al lado van a medias; sola, a todo lo ancho.
    clase = "" if _hay_prediccion(p) else "ancha"
    return _tarjeta(
        f"Tus tesis{_cuenta(len(p.tesis))}", cuerpo, 6, clase, junto, "tesis"
    )


def _hay_prediccion(p: Panel) -> bool:
    return bool(p.predicciones or p.marcador)


def _queda(hasta: datetime, ahora: datetime) -> str:
    falta = hasta - ahora
    # Ya ha llegado el domingo y el bot aún no la ha mirado.
    if falta.total_seconds() <= 0:
        return "se cierra ya"
    # Días enteros: el domingo que viene son 7 aunque sobren unas horas.
    if falta.days >= 1:
        return f"quedan {falta.days} días" if falta.days > 1 else "queda 1 día"
    horas = max(1, round(falta.total_seconds() / 3600))
    return f"quedan {horas} h" if horas > 1 else "queda 1 h"


def _apuesta(e: EnJuego, moneda: str, ahora: datetime) -> str:
    p = e.prediccion
    va = ""
    if e.va_bien is not None:
        va = (
            '<p class="apuesta__va apuesta__va--bien">De momento va hacia donde '
            "dijiste</p>"
            if e.va_bien
            else '<p class="apuesta__va apuesta__va--mal">De momento va al revés</p>'
        )
    cierra = f"el {p.cierre.astimezone():%d/%m a las %H:%M} · {_queda(p.cierre, ahora)}"
    return f"""
<li class="apuesta">
  <div class="apuesta__cabeza"><strong>{_nombre(p.coin_id)}</strong>
    <small>{cierra}</small>
  </div>
  <dl class="apuesta__cifras">
    <div><dt>Dijiste</dt><dd>{_importe(p.predicho, moneda)}</dd></div>
    <div><dt>Ahora</dt><dd>{_importe(e.ahora, moneda)}</dd></div>
    <div><dt>Le falta</dt><dd class="num--{_tono(e.falta)}">{_pct(e.falta)}</dd></div>
  </dl>{va}
</li>"""


def _prediccion(p: Panel, ahora: datetime) -> str:
    """La de /prediccion de esta semana, cómo quedó la última y tu marcador."""
    if not _hay_prediccion(p):
        return ""
    partes = []
    if p.predicciones:
        lista = "".join(_apuesta(e, p.moneda, ahora) for e in p.predicciones)
        partes.append(f'<ul class="apuestas">{lista}</ul>')
    else:
        partes.append(
            '<p class="nota">Esta semana no has dicho nada. Apúntala con '
            f"<code>{escape(EJEMPLO_PREDICCION)}</code>.</p>"
        )
    u = p.ultima_prediccion
    if u is not None:
        marca = "✅" if u.acierta_lado else "❌"
        partes.append(
            f'<p class="apuesta__ultima">{marca} La última, de {_nombre(u.coin_id)}: '
            f"dijiste {_importe(u.predicho, p.moneda)} y quedó en "
            f"{_importe(u.real, p.moneda)}, te fuiste un {_pct(u.error, signo=False)}"
            "</p>"
        )
    junto = ""
    m = p.marcador
    if m is not None:
        junto = (
            f'<span class="tesis__marcador">Aciertas hacia dónde va {m.lado} de '
            f"{m.total}</span>"
        )
        partes.append(
            f'<p class="nota">Te vas un {_pct(m.error_medio, signo=False)} de media '
            f"y le ganas a decir «se queda igual» en {m.al_quieto} de {m.total}."
            "</p>"
        )
    clase = "" if p.tesis else "ancha"
    return _tarjeta("Tu predicción", "".join(partes), 6, clase, junto, "prediccion")


def _titulo(p: Panel) -> str:
    if p.total is None:
        return "Tu cartera · CryptoPriceTracker"
    titulo = _importe(p.total, p.moneda)
    if p.cambio_24h is not None:
        titulo += f" · {_pct(p.cambio_24h)}"
    return escape(titulo)


# Los mismos que --sube, --baja, --acento y --aviso del modo claro. No llegan las
# variables CSS: el icono es una imagen aparte.
ICONO_COLOR = {
    "sube": "#0f9f6e",
    "baja": "#e0445a",
    "neutro": "#6d4aff",
    "parado": "#d48a00",
}
ICONO_TRAZO = {
    "sube": "M7 22 L13 15 L18 19 L25 10",
    "baja": "M7 10 L13 17 L18 13 L25 22",
    "neutro": "M7 16 H25",
    # Una exclamación: el punto es una raya de nada con la punta redonda.
    "parado": "M16 8 V18 M16 24 V24.01",
}


def _icono(p: Panel, parado: bool) -> str:
    # Parado manda: un verde de hace cinco días engaña más que no saber nada.
    tono = "parado" if parado else _tono(p.cambio_24h)
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
        f"<rect width='32' height='32' rx='8' fill='{ICONO_COLOR[tono]}'/>"
        f"<path d='{ICONO_TRAZO[tono]}' fill='none' stroke='white' "
        "stroke-width='3.5' stroke-linecap='round' stroke-linejoin='round'/></svg>"
    )
    return "data:image/svg+xml," + quote(svg)


def _cuenta(n: int) -> str:
    # Con cero no: la tarjeta ya lo dice con su texto de vacío.
    return f' <span class="h2__cuenta">{n}</span>' if n else ""


def _plegable(clave: str, titulo: str) -> str:
    """El título como botón para plegar la tarjeta. Vacía la clave, solo el texto."""
    if not clave:
        return titulo
    return (
        f'<button class="plegar" type="button" aria-expanded="true" '
        f'aria-controls="t-{clave}">{titulo}</button>'
    )


# Fuera del título: el clic en él pliega, y el asa es para arrastrar.
ASA = (
    '<button class="asa" type="button" aria-label="Mover la tarjeta" '
    'title="Arrástrala para cambiarla de sitio (o flechas)"></button>'
)


def _tarjeta(
    titulo: str,
    cuerpo: str,
    orden: int,
    clase: str = "",
    junto: str = "",
    clave: str = "",
) -> str:
    """junto va a la derecha del título, como los botones del tramo. Con clave,
    se puede plegar y el panel se acuerda."""
    extra = f" tarjeta--{clase}" if clase else ""
    marca = f' id="t-{clave}" data-tarjeta="{clave}"' if clave else ""
    asa = ASA if clave else ""
    titulo = _plegable(clave, titulo)
    cabeza = (
        f'<div class="tarjeta__cabeza"><h2>{titulo}</h2>{junto}</div>'
        if junto
        else f"<h2>{titulo}</h2>"
    )
    return f"""
<section class="tarjeta seccion{extra}" style="--i:{orden}"{marca}>
  {asa}{cabeza}
  {cuerpo}
</section>"""


# Por debajo de esto el día cuenta como plano: un 0,01 % en verde parece un fallo.
IGUAL = 0.05
# Hasta dónde llega cada intensidad de color, en % de lo que se movió el día.
NIVELES = (1, 3, 6)
# Lo mismo para lo que ganas en total, que en meses se va mucho más lejos.
NIVELES_GANO = (10, 30, 75)


def nivel(cambio: float | None, niveles: tuple[int, ...] = NIVELES) -> str:
    """La clase de la casilla: sube-1 a sube-4, baja-1 a baja-4, igual o vacía."""
    if cambio is None:
        return "vacia"
    if abs(cambio) < IGUAL:
        return "igual"
    fuerza = 1 + sum(abs(cambio) >= n for n in niveles)
    return f"{'sube' if cambio > 0 else 'baja'}-{fuerza}"


def _hecho(m: Movimiento, moneda: str) -> list[str]:
    """[signo, tipo, qué, cuánto]. El cuánto va aparte: con el 👁 se tapa."""
    signo, nombre, _ = DE_TIPO.get(m.tipo, ("•", m.tipo.title(), ""))
    cuanto = _cantidad(m.cantidad)
    if m.coste:
        cuanto += f" por {_importe(m.coste, moneda)}"
    return [signo, m.tipo, f"{nombre} de {m.coin_id.replace('-', ' ').title()}", cuanto]


def _casilla(
    d: Dia, hoy: date, moneda: str, hechos: list[Movimiento] | None = None
) -> str:
    if d.dia > hoy:
        return '<span class="cal__dia cal__dia--futuro"></span>'
    # Sin la cifra en euros: el 👁 no llega a los title y esto se ve con el ratón.
    cuando = f"{DIAS[d.dia.weekday()]} {d.dia:%d/%m}"
    texto = f"{cuando}: {_pct(d.cambio)}" if d.cambio is not None else cuando
    if d.cambio is None:
        texto += ": sin dato" if d.valor is None else ": primer día"
    clase = f"cal__dia cal__dia--{nivel(d.cambio)}"
    if d.dia == hoy:
        clase += " cal__dia--hoy"
    suyos = ""
    if hechos:
        clase += " cal__dia--con"
        n = len(hechos)
        texto += " · 1 movimiento" if n == 1 else f" · {n} movimientos"
        lista = json.dumps([_hecho(m, moneda) for m in hechos], ensure_ascii=False)
        suyos = f' data-hechos="{escape(lista)}"'
    if d.valor is None and not hechos:
        return f'<span class="{clase}" title="{texto}"></span>'
    # Al tocarla se ve abajo con la cifra, que el JS tapa si toca: en el móvil
    # no hay title que valga.
    cambio_ = _pct(d.cambio) if d.cambio is not None else "primer día"
    if d.valor is None:
        cambio_ = "sin dato"
    valor = _importe(d.valor, moneda) if d.valor is not None else ""
    return (
        f'<span class="{clase}" title="{texto}" data-dia="{cuando}" '
        f'data-valor="{escape(valor)}" data-cambio="{cambio_}" '
        f'data-tono="{_tono(d.cambio)}"{suyos}></span>'
    )


def _color(sube: bool) -> str:
    """El nombre del color, que cambia si eliges los colores para daltónicos."""
    normal, otro = ("verde", "azul") if sube else ("rojo", "naranja")
    return (
        f'<span class="si-normal">{normal}</span>'
        f'<span class="si-daltonico">{otro}</span>'
    )


def _racha(dias: list[Dia]) -> str:
    ahora, larga = rachas(dias, IGUAL)
    partes = []
    # Un día solo no es una racha.
    if ahora is not None and ahora.dias >= 2:
        color = _color(ahora.sube)
        partes.append(
            f'{"🔥" if ahora.sube else "🧊"} Lleva <b class="num--'
            f'{"sube" if ahora.sube else "baja"}">{ahora.dias} días seguidos en '
            f"{color}</b>"
        )
    if larga is not None and larga.dias >= 2 and larga != ahora:
        partes.append(
            f"🏆 la mejor racha, {larga.dias} en {_color(True)}, "
            f"del {larga.desde:%d/%m} "
            f"al {larga.hasta:%d/%m}"
        )
    if not partes:
        return ""
    return f'<p class="cal__racha">{" · ".join(partes)}</p>'


def _meses(dias: list[Dia], hoy: date) -> str:
    lista = meses(dias)
    # Con uno solo no hay mes a mes: es lo mismo que el calendario.
    if len(lista) < 2:
        return ""
    casillas = []
    for m in lista:
        nombre = MESES[m.mes.month - 1]
        if m.desde:
            cuando = f"Desde el {m.desde:%d/%m/%Y}, el primer día con precio"
        else:
            cuando = (
                f"{nombre.capitalize()} de {m.mes.year}, desde el cierre del anterior"
            )
        if (m.mes.year, m.mes.month) == (hoy.year, hoy.month):
            cuando += ", hasta hoy"
        cifra = f"{m.cambio:+.1f}".replace(".", ",") + " %"
        casillas.append(
            f'<li class="pastilla pastilla--{_tono(m.cambio)}" title="{cuando}">'
            f"<span>{nombre[:3]}</span>{cifra}</li>"
        )
    return (
        '<div class="meses"><span class="meses__titulo">Mes a mes</span>'
        f"<ul>{''.join(casillas)}</ul></div>"
    )


def _calendario(p: Panel, hoy: date) -> str:
    if not p.calendario:
        return ""
    semanas = len(p.calendario) // 7
    meses = "".join(
        f'<span style="grid-column:{i // 7 + 1}">{MESES[d.dia.month - 1][:3]}</span>'
        for i, d in enumerate(p.calendario)
        if d.dia.day == 1 or i == 0
    )
    casillas = "".join(
        _casilla(d, hoy, p.moneda, p.por_dia.get(d.dia)) for d in p.calendario
    )
    con_punto = ""
    if any(d.dia in p.por_dia for d in p.calendario):
        con_punto = " Los del punto son los que apuntaste algo: tócalos para verlo."
    con_dato = [d for d in p.calendario if d.cambio is not None]
    resumen = (
        '<p class="cal__resumen">Aún no hay dos días seguidos con el precio de '
        "todas tus criptos: en cuanto los haya, se irán coloreando.</p>"
    )
    if con_dato:
        verdes = sum(d.cambio >= IGUAL for d in con_dato)
        rojos = sum(d.cambio <= -IGUAL for d in con_dato)
        mejor = max(con_dato, key=lambda d: d.cambio)
        peor = min(con_dato, key=lambda d: d.cambio)
        resumen = (
            f'<p class="cal__resumen"><span class="num--sube">{verdes} en '
            f"{_color(True)}</span>"
            f' · <span class="num--baja">{rojos} en {_color(False)}</span>'
            f" · mejor el {mejor.dia:%d/%m}, {_pct(mejor.cambio)}"
            f" · peor el {peor.dia:%d/%m}, {_pct(peor.cambio)}</p>"
        )
    resumen = f"<div>{resumen}{_racha(p.calendario)}</div>"
    primero = next(d.dia for d in p.calendario if d.valor is not None)
    titulo = "Tu año, día a día" if (hoy - primero).days > 300 else "Día a día"
    cuerpo = f"""
<p class="nota cal__intro">Lo que hace cada día tu cartera de hoy, desde el
  {primero:%d/%m/%Y}. Cuanto más intenso, más se movió.{con_punto}</p>
<div class="cal__scroll">
  <div class="cal" style="--semanas:{semanas}">
    <div class="cal__meses">{meses}</div>
    <div class="cal__semana"><span>L</span><span></span><span>X</span><span></span>
      <span>V</span><span></span><span></span></div>
    <div class="cal__rejilla">{casillas}</div>
  </div>
</div>
{_meses(p.calendario, hoy)}
<div class="cal__dato" aria-live="polite" hidden></div>
<div class="cal__pie">
  {resumen}
  <p class="cal__escala"><span>baja</span>
    <span class="cal__dia cal__dia--baja-4"></span>
    <span class="cal__dia cal__dia--baja-2"></span>
    <span class="cal__dia cal__dia--igual"></span>
    <span class="cal__dia cal__dia--sube-2"></span>
    <span class="cal__dia cal__dia--sube-4"></span><span>sube</span></p>
</div>"""
    return _tarjeta(titulo, cuerpo, 2, "ancha", clave="calendario")


def _punto(i: int) -> str:
    return "0 %" if i == 0 else f"{i:+d} %"


def _tramo_barra(i: int, ultima: bool, desde: int) -> str:
    """'entre +1 % y +2 %', o 'más de +9 %' en la del borde, que junta lo de fuera."""
    if i <= -TOPE_HISTOGRAMA and i == desde:
        return f"menos de {_punto(i + 1)}"
    if i >= TOPE_HISTOGRAMA - 1 and ultima:
        return f"más de {_punto(i)}"
    return f"entre {_punto(i)} y {_punto(i + 1)}"


def _histograma(p: Panel) -> str:
    h = histograma(p.calendario, p.cambio_24h)
    if h is None:
        return ""
    tope = max(h.barras)
    hoy = h.barra(h.hoy) if h.hoy is not None else None
    barras = []
    for k, n in enumerate(h.barras):
        i = h.desde + k
        lado = "sube" if i >= 0 else "baja"
        # Más intenso cuanto más lejos del cero, como en el calendario.
        fuerza = min(100, 35 + 13 * (i if i >= 0 else -i - 1))
        marca = " histo__barra--hoy" if k == hoy else ""
        dias = "1 día" if n == 1 else f"{n} días"
        titulo = f"{_tramo_barra(i, k == len(h.barras) - 1, h.desde)}: {dias}"
        etiqueta = f"{i:+d}".replace("+0", "0")
        barras.append(
            f'<li class="histo__barra histo__barra--{lado}{marca}" '
            f'style="--alto:{n / tope:.3f};--f:{fuerza}%;--i:{k}" title="{titulo}">'
            f'<span class="histo__columna"></span><small>{etiqueta}</small></li>'
        )
    mediana = _pct(h.mediana, signo=False)
    lectura = ""
    if h.menos_que_hoy is not None:
        q = h.menos_que_hoy
        como = (
            "un día de los movidos"
            if q >= 90
            else "un día tranquilo"
            if q < 50
            else "un día normal"
        )
        lectura = (
            f'<p class="histo__hoy">Hoy, <b class="num--{_tono(h.hoy)}">'
            f"{_pct(h.hoy)}</b>: se ha movido más que el {q:.0f} % de los días, "
            f"{como}.</p>"
        )
    cuerpo = f"""
{lectura}
<ol class="histo" aria-label="Cuántos días se ha movido tu cartera cada %">
  {"".join(barras)}
</ol>
<p class="nota">La mitad de los días tu cartera se mueve menos de un {mediana}, para
  arriba o para abajo. Con los {h.dias} días del calendario; cada barra es un
  punto, y lo que pasa de ±{TOPE_HISTOGRAMA} % va en la del borde.</p>"""
    return _tarjeta("Cómo son tus días", cuerpo, 2, "ancha", clave="histograma")


# El deslizador va de ×0,2 a ×5: con una escala lineal, de -80 % a +400 %, casi
# todo el recorrido sería para subidas y las bajadas quedarían en un rincón.
SIM_TOPE = 5


def datos_simulador(p: Panel) -> dict:
    """Lo que necesita el JS del simulador, ya calculado aquí."""
    datos = {
        "simbolo": SIMBOLOS.get(p.moneda, p.moneda.upper() + " "),
        "tope": SIM_TOPE,
        "monedas": [
            {
                "id": f.coin_id,
                "cantidad": f.cantidad,
                "precio": f.precio,
                "beta": p.arrastre.get(f.coin_id, 1.0),
            }
            for f in p.filas
        ],
        "invertido": p.invertido,
        # Hacienda va en euros: en otra moneda la cuenta no valdría.
        "tramos": None,
    }
    if p.moneda == "eur":
        # El último tramo no tiene techo, y infinito no cabe en JSON.
        datos["tramos"] = [
            [None if hasta == float("inf") else hasta, tipo]
            for hasta, tipo in impuestos.TRAMOS
        ]
    return datos


def datos_visita(p: Panel) -> dict:
    """Lo que guarda el navegador al irte, para comparar al volver."""
    return {
        "moneda": p.moneda,
        "simbolo": SIMBOLOS.get(p.moneda, p.moneda.upper() + " "),
        "c": {f.coin_id: [f.cantidad, f.precio] for f in p.filas},
    }


def _hace_un_año(p: Panel) -> str:
    e = p.hace_un_año
    if e is None or e.cambio is None or not e.total.valor:
        return ""
    cambio = e.cambio / e.total.valor * 100
    texto = (
        f"📅 Tal día como hoy en {e.fecha.year}, "
        f"{'lo que tienes' if p.hace_un_año_supuesto else 'lo que tenías'} valía "
        f"<b>{_dinero(e.total.valor, p.moneda)}</b>; hoy, "
        f'<b class="{_tono(cambio)}">{_pct(cambio)}</b>'
    )
    # Si has metido o sacado dinero, el % solo no dice si ha sido el precio.
    if e.puesto and abs(e.puesto) >= 1:
        verbo = "metido" if e.puesto > 0 else "sacado"
        texto += f", y has {verbo} {_dinero(abs(e.puesto), p.moneda)} desde entonces"
    return f'<p class="hace-un-año">{texto}</p>'


def _visita(p: Panel) -> str:
    # Vacía a propósito: lo de la última vez solo lo sabe el navegador.
    datos = escape(json.dumps(datos_visita(p)))
    return f'<p class="visita" data-visita="{datos}" aria-live="polite" hidden></p>'


def _simulador(p: Panel) -> str:
    if not p.filas:
        return ""

    def fila(id_: str, nombre: str, detalle: str) -> str:
        return f"""
<div class="sim__fila">
  <label for="sim-{escape(id_)}">
    <strong>{nombre}</strong><small>{detalle}</small>
  </label>
  <input type="range" id="sim-{escape(id_)}" data-id="{escape(id_)}"
         min="-1" max="1" step="0.01" value="0">
  <span class="sim__pct num">0 %</span>
  <span class="sim__precio num" data-precio="{escape(id_)}"></span>
</div>"""

    filas = fila("*", "Todas a la vez", "mueve todos los precios igual")
    filas += fila(
        "arrastre",
        "Si se mueve bitcoin",
        "las demás le siguen según su beta de 90 días, como /escenario",
    )
    filas += "".join(
        fila(f.coin_id, _nombre(f.coin_id), f"hoy {_importe(f.precio, p.moneda)}")
        for f in p.filas
    )
    datos = escape(json.dumps(datos_simulador(p)))
    hacienda = (
        """
  <div><small>Si lo vendieras todo, a Hacienda</small>
    <strong class="sim__hacienda num">—</strong>
    <small class="sim__tipo"></small></div>"""
        if p.moneda == "eur" and p.invertido is not None
        else ""
    )
    ganancia = (
        """
  <div><small>Ganancia desde que compraste</small>
    <strong class="sim__ganancia num">—</strong>
    <small class="sim__gpct"></small></div>"""
        if p.invertido is not None
        else ""
    )
    cuerpo = f"""
<p class="nota sim__intro">Mueve los precios y mira qué sería de tu cartera.
  Es solo una cuenta: no cambia nada.</p>
<div class="sim__filas">{filas}</div>
<div class="sim__resultado">
  <div><small>Tu cartera valdría</small>
    <strong class="sim__total num">—</strong><small class="sim__dif"></small></div>
  {ganancia}{hacienda}
</div>
<button class="sim__volver" type="button" hidden>Volver a los precios de hoy</button>"""
    return f"""
<section class="tarjeta seccion tarjeta--ancha simulador" style="--i:5"
         data-sim="{datos}" id="t-simulador" data-tarjeta="simulador">
  {ASA}<h2>{_plegable("simulador", "¿Y si…?")}</h2>
  {cuerpo}
</section>"""


def datos_proxima(p: Panel) -> dict:
    """Con lo que abre la calculadora; las cuentas las hace el JS."""
    return {
        "simbolo": SIMBOLOS.get(p.moneda, p.moneda.upper() + " "),
        "migaja": rebalanceo_.MIGAJA,
        "monedas": [
            {"valor": h.valor, "objetivo": h.objetivo, "precio": h.precio}
            for h in p.huecos
        ],
    }


def _proxima(p: Panel) -> str:
    if not p.huecos:
        return ""
    datos = escape(json.dumps(datos_proxima(p)))
    filas = "".join(
        f'<li class="proxima__fila"><span>{_nombre(h.coin_id)}</span>'
        '<b class="num"></b>'
        '<span class="proxima__barra" aria-hidden="true"><span></span><span></span>'
        "<i></i></span><small></small></li>"
        for h in p.huecos
    )
    cuerpo = f"""
<label class="plan__mando"><span>Voy a meter
    <b class="plan__ver num" data-proxima-ver></b></span>
  <input type="range" data-proxima-dinero min="10" max="2000" step="10"
         value="200" aria-label="Lo que vas a meter"></label>
<ul class="proxima">{filas}</ul>
<p class="proxima__dice" aria-live="polite"></p>
<p class="nota">Como <code>/aportar</code>: hacia tu <code>/ideal</code> (la rayita)
  sin vender nada, así que nada para Hacienda. Sin comisiones.</p>"""
    return f"""
<section class="tarjeta seccion" style="--i:5" data-proxima="{datos}"
         id="t-proxima" data-tarjeta="proxima">
  {ASA}<h2>{_plegable("proxima", "Tu próxima compra")}</h2>
  {cuerpo}
</section>"""


def monedas_conversor(p: Panel) -> list[tuple[str, float]]:
    """Las tuyas y luego las que vigilas, con su precio y sin repetir."""
    precios: dict[str, float] = {}
    for f in [*p.filas, *p.vigiladas]:
        if f.precio:
            precios.setdefault(f.coin_id, f.precio)
    return list(precios.items())


def _conversor(p: Panel) -> str:
    monedas = monedas_conversor(p)
    if not monedas:
        return ""
    opciones = "".join(
        f'<option value="{escape(c)}" data-cuesta="{precio!r}">{_nombre(c)}</option>'
        for c, precio in monedas
    )
    simbolo = escape(SIMBOLOS.get(p.moneda, p.moneda.upper()))
    campo = 'type="text" inputmode="decimal" autocomplete="off" class="plan__meta num"'
    cuerpo = f"""
<div class="conversor__campos">
  <label class="plan__mando"><span>En {simbolo}</span>
    <input {campo} data-conv="dinero" value="100"></label>
  <span class="conversor__igual" aria-hidden="true">=</span>
  <label class="plan__mando"><span>En cripto</span>
    <input {campo} data-conv="cantidad"></label>
  <label class="plan__mando conversor__cual"><span>Cuál</span>
    <select class="plan__meta" data-conv="cual">{opciones}</select></label>
</div>
<p class="conversor__dice" aria-live="polite"></p>
<p class="nota">Como <code>/convertir</code>, con el último precio del panel y sin
  comisiones. Escribe en el lado que quieras.</p>"""
    return f"""
<section class="tarjeta seccion conversor" style="--i:5"
         data-conversor="{simbolo}" id="t-conversor" data-tarjeta="conversor">
  {ASA}<h2>{_plegable("conversor", "Conversor")}</h2>
  {cuerpo}
</section>"""


def datos_plan(p: Panel) -> dict:
    """Con lo que abre la calculadora; las cuentas las hace el JS."""
    return {
        "simbolo": SIMBOLOS.get(p.moneda, p.moneda.upper() + " "),
        "inicio": p.total or 0,
        "meta": meta_plan(p.total, p.meta),
        "max_meses": plan_.MAX_AÑOS * plan_.POR_AÑO["mensual"],
    }


def _plan(p: Panel) -> str:
    if not p.filas:
        return ""
    d = datos_plan(p)
    datos = escape(json.dumps(d))
    cuerpo = f"""
<div class="plan__mandos">
  <label class="plan__mando"><span>Quiero llegar a</span>
    <input type="number" class="plan__meta num" data-plan-campo="meta" min="1"
           step="any" inputmode="decimal" value="{d["meta"]:g}"></label>
  <label class="plan__mando"><span>Meto cada mes
    <b class="plan__ver num" data-plan-ver="aporte"></b></span>
    <input type="range" data-plan-campo="aporte" min="0" max="2000" step="10"
           value="100"></label>
  <label class="plan__mando"><span>Creo que dará al año
    <b class="plan__ver num" data-plan-ver="anual"></b></span>
    <input type="range" data-plan-campo="anual" min="0" max="30" step="1"
           value="0"></label>
</div>
<p class="plan__dice" aria-live="polite"></p>
<div class="plan__barra" aria-hidden="true">
  <span class="plan__trozo plan__trozo--tienes"></span>
  <span class="plan__trozo plan__trozo--metes"></span>
  <span class="plan__trozo plan__trozo--rinde"></span>
</div>
<ul class="plan__leyenda">
  <li class="plan__leyenda--tienes">Lo que ya tienes <b class="num"></b></li>
  <li class="plan__leyenda--metes">Lo que meterás <b class="num"></b></li>
  <li class="plan__leyenda--rinde">Lo que pone lo que da <b class="num"></b></li>
</ul>
<p class="nota">Como <code>/plan</code>, metiendo lo mismo cada mes. Es solo una
  cuenta: lo que dé al año lo pones tú.</p>"""
    return f"""
<section class="tarjeta seccion plan" style="--i:5" data-plan="{datos}"
         id="t-plan" data-tarjeta="plan">
  {ASA}<h2>{_plegable("plan", "¿Cuándo llegas?")}</h2>
  {cuerpo}
</section>"""


def _hito(h: Hito, moneda: str) -> tuple[str, str, str]:
    """(emoji, titular, lo de debajo)"""
    de = _nombre(h.coin_id) if h.coin_id else ""
    cuanto = _dinero(h.dinero, moneda) if h.dinero else ""
    por = f"por {cuanto}" if cuanto else ""
    if h.que == "primera":
        return "🌱", f"Tu primera compra: {de}", por
    if h.que == "grande":
        return "🐋", f"Tu compra más grande: {de}", por
    if h.que == "venta":
        return "👋", f"Tu primera venta: {de}", por
    if h.que == "recompensa":
        valian = f"valía {cuanto}" if cuanto else ""
        return "🪙", f"Tu primera recompensa: {de}", valian
    if h.que == "numero":
        return "🔁", f"Tu compra número {h.numero}: {de}", por
    if h.que == "nueva":
        return "✨", f"Entra {de} en tu cartera", por
    return "🏔️", "Lo más que ha valido tu cartera", cuanto


def _hitos(p: Panel, hoy: date) -> str:
    if not p.hitos:
        return ""
    filas = []
    for h in p.hitos:
        icono, titular, debajo = _hito(h, p.moneda)
        dia = h.cuando.astimezone().date()
        if h.cambio is not None:
            debajo += (
                f'{" · " if debajo else ""}<span class="num--{_tono(h.cambio)}">'
                f"{_pct(h.cambio)}</span> desde entonces"
            )
        filas.append(
            f'<li class="hito"><span class="hito__icono" aria-hidden="true">{icono}'
            f'</span><div><time datetime="{dia}">{dia.day} de {MESES[dia.month - 1]} '
            f"de {dia.year}</time><strong>{titular}</strong>"
            f"<small>{debajo}</small></div></li>"
        )
    dias = (hoy - p.hitos[0].cuando.astimezone().date()).days
    van = "Hoy" if dias < 1 else f"Hoy, {cuanto_plan(dias)} después"
    vale = f"vale {_dinero(p.total, p.moneda)}" if p.total else ""
    filas.append(
        '<li class="hito hito--hoy"><span class="hito__icono" aria-hidden="true">📍'
        f"</span><div><strong>{van}</strong><small>{vale}</small></div></li>"
    )
    cuerpo = f'<ol class="hitos">{"".join(filas)}</ol>'
    return _tarjeta("Tu historia", cuerpo, 5, clave="historia")


def datos_dura(p: Panel) -> dict:
    """Los topes del deslizador van con lo que tienes: 10 € al mes no dicen nada
    con 100.000, ni 2.000 con 5.000."""
    # Como mucho lo que te la dejaría en diez meses, y abre con cinco años.
    escalon = 10 ** math.floor(math.log10(p.total / 10))
    if p.total / 10 < escalon * 2:
        escalon /= 10
    tope = math.ceil(p.total / 10 / escalon) * escalon
    paso = escalon / 20
    return {
        "simbolo": SIMBOLOS.get(p.moneda, p.moneda.upper() + " "),
        "inicio": p.total,
        "max_meses": plan_.MAX_AÑOS * plan_.POR_AÑO["mensual"],
        "tope": tope,
        "paso": paso,
        "saca": max(1, round(p.total / 60 / paso)) * paso,
    }


def _dura(p: Panel) -> str:
    # Con menos no hay de dónde ir sacando.
    if not p.total or p.total < 100:
        return ""
    d = datos_dura(p)
    datos = escape(json.dumps(d))
    cuerpo = f"""
<div class="plan__mandos">
  <label class="plan__mando"><span>Saco cada mes
    <b class="plan__ver num" data-dura-ver="saca"></b></span>
    <input type="range" data-dura-campo="saca" min="{d["paso"]:g}"
           max="{d["tope"]:g}" step="{d["paso"]:g}" value="{d["saca"]:g}"></label>
  <label class="plan__mando"><span>Creo que dará al año
    <b class="plan__ver num" data-dura-ver="anual"></b></span>
    <input type="range" data-dura-campo="anual" min="-20" max="20" step="1"
           value="0"></label>
</div>
<p class="plan__dice" aria-live="polite"></p>
<div class="dura__zona" aria-hidden="true">
  <svg viewBox="0 0 {ANCHO} 100" preserveAspectRatio="none">
    <path class="dura__area"/>
    <path class="dura__linea" vector-effect="non-scaling-stroke"/></svg>
  <p class="dura__pie"><span>hoy</span><span></span></p>
</div>
<p class="dura__mas"></p>
<p class="nota">Como <code>/retirar</code>: lo que te queda cada mes. No descuenta
  lo que se lleva Hacienda al vender, y lo que dé al año lo pones tú.</p>"""
    return f"""
<section class="tarjeta seccion" style="--i:5" data-dura="{datos}"
         id="t-dura" data-tarjeta="dura">
  {ASA}<h2>{_plegable("dura", "¿Cuánto te dura?")}</h2>
  {cuerpo}
</section>"""


# Fuera de <main>: el refresco de cada minuto lo cerraría.
ATAJOS = """
<dialog class="atajos" aria-labelledby="atajos-titulo">
  <h2 id="atajos-titulo">Atajos de teclado</h2>
  <dl>
    <dt><kbd>R</kbd></dt><dd>Actualizar ahora</dd>
    <dt><kbd>O</kbd></dt><dd>Ocultar o enseñar las cifras</dd>
    <dt><kbd>B</kbd></dt><dd>El total en bitcoin, o como siempre</dd>
    <dt><kbd>T</kbd></dt><dd>Claro, oscuro o el del sistema</dd>
    <dt><kbd>D</kbd></dt><dd>Colores para daltónicos</dd>
    <dt><kbd>C</kbd></dt><dd>Más junto, para verlo de un vistazo</dd>
    <dt><kbd>E</kbd></dt><dd>Elegir qué tarjetas salen</dd>
    <dt><kbd>P</kbd></dt><dd>Modo tele: el total y la gráfica en grande</dd>
    <dt><kbd>1</kbd> a <kbd>4</kbd></dt><dd>La gráfica de 24 h, 7, 30 o 90 días
      (con <kbd>5</kbd>, la del año, si la hay)</dd>
    <dt><kbd>J</kbd> <kbd>K</kbd></dt><dd>La tarjeta siguiente o la anterior</dd>
    <dt><kbd>A</kbd></dt><dd>Plegar o desplegar todas las tarjetas</dd>
    <dt><kbd>/</kbd></dt><dd>Buscar una cripto, una tarjeta o algo que
      hacer («oscuro», «imprimir»…)</dd>
    <dt><kbd>?</kbd></dt><dd>Esta ayuda</dd>
    <dt>↔</dt><dd>Arrastrar por la gráfica: lo que cambió entre dos puntos</dd>
    <dt><kbd>Ctrl</kbd> + rueda</dt><dd>Acercar la gráfica (en el móvil, pellizcando);
      con doble clic, entera</dd>
    <dt><kbd>Esc</kbd></dt><dd>Cerrarla, dejar de buscar o salir del modo tele</dd>
  </dl>
</dialog>"""

# La lista la pone el JS al abrirlo, con las tarjetas que haya en ese momento.
ELEGIR = """
<dialog class="atajos elige" aria-labelledby="elige-titulo">
  <h2 id="elige-titulo">Qué tarjetas salen</h2>
  <ul class="elige__lista"></ul>
  <p class="elige__pie">
    <button class="elige__todas descargar" type="button">Enseñar todas</button>
    <button class="elige__listo descargar" type="button">Listo</button>
  </p>
</dialog>"""

# Para que el móvil y el ordenador se vean igual sin tener que tocarlo todo dos veces.
LLEVAR = """
<dialog class="atajos llevar" aria-labelledby="llevar-titulo" tabindex="-1">
  <h2 id="llevar-titulo">Llevar tus ajustes</h2>
  <p>El orden de las tarjetas, las que has quitado, los colores, el tema… Copia el
    código aquí y pégalo en el otro sitio. No lleva nada de tu cartera ni la clave
    del panel.</p>
  <label>Los de aquí
    <textarea class="llevar__codigo" rows="3" readonly spellcheck="false"></textarea>
  </label>
  <button class="llevar__copiar descargar" type="button">Copiar</button>
  <label>Los de otro sitio
    <textarea class="llevar__pegar" rows="3" spellcheck="false" autocomplete="off"
              autocapitalize="off" placeholder="Pega aquí el código"></textarea>
  </label>
  <p class="llevar__dice" role="status"></p>
  <p class="elige__pie">
    <button class="llevar__cerrar descargar" type="button">Cerrar</button>
    <button class="llevar__poner descargar" type="button">Ponerlos aquí</button>
  </p>
</dialog>"""

# Lo de dentro se pide al abrirlo, con movimientos.html.
TODOS = """
<dialog class="atajos todos" aria-labelledby="todos-titulo">
  <p class="todos__cabeza">
    <strong id="todos-titulo">Tus movimientos</strong>
    <button class="todos__cerrar descargar" type="button">Cerrar</button>
  </p>
  <div class="todos__dentro"></div>
</dialog>"""

# También fuera de <main>, para que el refresco no borre lo que estás escribiendo.
BUSCADOR = """
<div class="buscador" role="search" hidden>
  <input type="search" placeholder="Una cripto, una tarjeta u «oscuro»"
         aria-label="Buscar una cripto, una tarjeta o algo que hacer"
         autocomplete="off" spellcheck="false" enterkeyhint="search">
  <span class="buscador__cuenta" aria-live="polite"></span>
  <div class="buscador__tarjetas" role="group" aria-label="Ir o hacer"
       hidden></div>
</div>"""


def _desde(p: Panel, hoy: date) -> str:
    if p.desde is None:
        return ""
    dias = (hoy - p.desde).days
    if dias < 1:
        return '<p class="pie__desde">🌱 Invirtiendo desde hoy</p>'
    cuantos = f"{dias:,}".replace(",", ".") + (" día" if dias == 1 else " días")
    return (
        f'<p class="pie__desde">🌱 Invirtiendo desde el {p.desde:%d/%m/%Y}: '
        f"<b>{cuantos}</b></p>"
    )


COPOS = 26


def _nieve(hoy: date) -> str:
    """Va fuera de <main>: así el refresco no la corta a medio caer."""
    if not nieva(hoy):
        return ""
    azar = random.Random(hoy.year)
    copos = []
    for _ in range(COPOS):
        dura = azar.uniform(11, 24)
        # Con el retraso en negativo, al abrir ya está nevando.
        copos.append(
            f'<span style="--x:{azar.uniform(0, 100):.1f}vw;'
            f"--mide:{azar.uniform(3, 8):.1f}px;--dura:{dura:.1f}s;"
            f"--espera:-{azar.uniform(0, dura):.1f}s;"
            f'--deriva:{azar.uniform(-8, 8):.1f}vw"></span>'
        )
    return f'<div class="nieve" aria-hidden="true">{"".join(copos)}</div>'


TRACAS = 7
CHISPAS = 14
# Los colores de la paleta, así cambian con ella y con el modo daltónico.
COLORES_FUEGOS = ("--acento", "--sube", "--aviso", "--baja", "--chispa-oro")


def _fuegos(hoy: date) -> str:
    """Como la nieve, fuera de <main>."""
    if not hay_fuegos(hoy):
        return ""
    azar = random.Random(hoy.toordinal())
    tracas = []
    for i in range(TRACAS):
        dura = azar.uniform(4.5, 7)
        # Repartidas por el ciclo: al azar salían cuatro juntas y luego nada.
        espera = dura * (i + azar.uniform(0, 0.6)) / TRACAS
        radio = azar.uniform(50, 110)
        chispas = "".join(
            f'<b style="--ang:{360 / CHISPAS * j:.0f}deg"></b>' for j in range(CHISPAS)
        )
        x, y = azar.uniform(8, 92), azar.uniform(10, 50)
        color = COLORES_FUEGOS[i % len(COLORES_FUEGOS)]
        tracas.append(
            f'<i style="--x:{x:.1f}vw;--y:{y:.1f}vh;'
            f"--dura:{dura:.1f}s;--espera:-{espera:.1f}s;"
            f'--radio:{radio:.0f}px;--chispa:var({color})">{chispas}</i>'
        )
    return f'<div class="fuegos" aria-hidden="true">{"".join(tracas)}</div>'


def _cuenta_atras(ahora: datetime) -> str:
    hasta = cuenta_atras(ahora)
    if hasta is None:
        return ""
    falta = int((hasta - ahora).total_seconds())
    reloj = f"{falta // 3600:02d}:{falta % 3600 // 60:02d}:{falta % 60:02d}"
    # El JS lo pone al segundo; esto es por si va sin JS o tarda en arrancar.
    return (
        f'<p class="cuenta" data-hasta="{hasta.timestamp() * 1000:.0f}" '
        f'data-nuevo="{hasta.year}">🎆 Faltan <b class="cuenta__reloj">{reloj}</b> '
        f"para {hasta.year}</p>"
    )


def _boton_nieve(hoy: date) -> str:
    if not nieva(hoy):
        return ""
    # El mismo botón quita las dos cosas: nadie quiere uno para cada una.
    nombre = "nieve y fuegos" if hay_fuegos(hoy) else "nieve"
    return (
        '<span class="con-nieve"> · <button class="quitar-nieve" type="button" '
        f'aria-pressed="true">{nombre}</button></span>'
    )


def pagina(p: Panel, ahora: datetime, parado: bool) -> str:
    tarjetas = "".join(
        [
            _anual(p),
            _grafica(p),
            _cartera(p, ahora.astimezone().date()),
            _mosaico(p),
            _calendario(p, ahora.astimezone().date()),
            _histograma(p),
            _abanico(p),
            _riesgo(p),
            _meneo(p),
            _banco(p),
            _contra_btc(p),
            _inflacion(p),
            _equilibrio(p),
            _gratis(p),
            _fantasma(p),
            _salirse(p),
            _lotes(p),
            _ahorrar(p, ahora.astimezone().date()),
            _metido(p),
            _juntado(p),
            _compras(p),
            _podio(p),
            _vendido(p),
            _kelly(p),
            _emociones(p),
            _bajo_record(p, ahora.astimezone().date()),
            _apilada(p),
            _cascada(p),
            _comparadas(p),
            _correlacion(p),
            _mapa_horas(p, ahora),
            _semana(p, ahora.astimezone().date()),
            _grafica_dominio(p),
            _miedo(p),
            _vigiladas(p, ahora.astimezone().date()),
            _alertas(p, ahora),
            _recientes(p, ahora.astimezone().year),
            _hitos(p, ahora.astimezone().date()),
            _fechas(p, ahora.astimezone().date()),
            _tesis(p),
            _prediccion(p, ahora),
            _simulador(p),
            _conversor(p),
            _proxima(p),
            _plan(p),
            _dura(p),
        ]
    )
    arriba = _fija(p) + _cinta(p) + _cabecera(p, ahora, parado)
    contenido = arriba + _apartados(tarjetas) + tarjetas
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#f4f1fb" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0d0b16" media="(prefers-color-scheme: dark)">
<title>{_titulo(p)}</title>
<link rel="icon" href="{_icono(p, parado)}">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icono-180.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Cartera">
<script>{ANTES}</script>
<style>{CSS}</style>
</head>
<body{_fondo(p)}>
<a class="saltar" href="#t-grafica">Saltar a las tarjetas</a>
<div class="leido" aria-hidden="true"><span></span></div>
{DEGRADADOS}
<main class="panel">{contenido}</main>
{_nieve(ahora.astimezone().date())}
{_fuegos(ahora.astimezone().date())}
<footer class="pie">
  {_cuenta_atras(ahora)}
  {_desde(p, ahora.astimezone().date())}
  CryptoPriceTracker {escape(version.numero() or "")} · se actualiza sola cada minuto ·
  <a href="https://www.coingecko.com">Price data by CoinGecko</a>
  <span class="pie__botones">
  <span class="pie__atajos"> · <button class="ver-atajos" type="button">atajos
    <kbd>?</kbd></button></span> ·
  <button class="colores" type="button" aria-pressed="false">colores para
    daltónicos</button> ·
  <button class="letra" type="button" aria-pressed="false">letra más
    grande</button>{_boton_nieve(ahora.astimezone().date())}
  · <button class="taparse-solo" type="button" aria-pressed="false"
    title="Si pasas {MINUTOS_SOLO} minutos sin tocar nada, las cifras se tapan">taparse
    solo</button>
  · <button class="plegar-todas" type="button">plegar todas</button>
  · <button class="imprimir" type="button">imprimir o guardar en PDF</button>
  · <button class="llevar-ajustes" type="button">llevar tus ajustes</button>
  <span class="de-siempre" hidden> · <button type="button">orden
    de siempre</button></span></span>
  {_botones_paleta()}
</footer>
{ATAJOS}
{ELEGIR}
{LLEVAR}
{TODOS}
{_historias(p, ahora.astimezone().date())}
{BUSCADOR}
<button class="salir-tele" type="button" title="Salir (Esc)">✕ Salir</button>
<div class="tirar" aria-hidden="true"><span>↻</span></div>
<button class="arriba" type="button" aria-label="Volver arriba" title="Volver arriba"
        tabindex="-1">↑</button>
{_saltos(p)}
<script>{JS}</script>
</body>
</html>"""


# Ruido de SVG en una data URL, para la capa de grano del fondo.
GRANO = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' "
    "height='160'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' "
    "baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E"
    "%3Crect width='100%25' height='100%25' filter='url(%23g)'/%3E%3C/svg%3E"
)

CSS = """
:root {
  --fondo: #f4f1fb;
  --mancha-1: #c9b6ff;
  --mancha-2: #9fe3d1;
  --mancha-3: #ffc9a8;
  --texto: #1d1830;
  --suave: #6c6684;
  --cristal: rgba(255, 255, 255, 0.55);
  --borde: rgba(255, 255, 255, 0.7);
  --luz: rgba(255, 255, 255, 0.9);
  --brillo: rgba(109, 74, 255, 0.95);
  --linea-fila: rgba(29, 24, 48, 0.08);
  --acento: #6d4aff;
  --sube: #0f9f6e;
  --sube-fondo: rgba(15, 159, 110, 0.12);
  --baja: #e0445a;
  --baja-fondo: rgba(224, 68, 90, 0.12);
  --neutro-fondo: rgba(108, 102, 132, 0.12);
  --aviso: #d48a00;
  --aviso-fondo: rgba(212, 138, 0, 0.13);
  --acento-fondo: rgba(109, 74, 255, 0.12);
  /* Los de /reparto, comprobados para daltonismo; el gris es «Otras». */
  --reparto-1: #2a78d6;
  --reparto-2: #eb6834;
  --reparto-3: #1baf7a;
  --reparto-4: #eda100;
  --reparto-5: #e87ba4;
  --reparto-6: #008300;
  --reparto-otras: #94a3b8;
  /* Azul y ámbar, como en /historico ... medias. */
  --media-corta: var(--reparto-1);
  --media-larga: var(--reparto-4);
  --sombra: 0 10px 40px -12px rgba(52, 32, 120, 0.25);
  --radio: 22px;
  --radio-chico: 999px;
  /* Cajas dentro de una tarjeta: el de pastilla las dejaría ovaladas. */
  --radio-medio: 14px;
  --suave-curva: cubic-bezier(0.22, 1, 0.36, 1);
  --muelle: cubic-bezier(0.34, 1.56, 0.64, 1);
  --rapido: 180ms;
  --lento: 700ms;
}

__OSCURO__

/* Azul y naranja en vez de verde y rojo: con daltonismo rojo-verde, que es el
   más común, se distinguen bien. Por encima del tema, para que valga en los dos. */
:root[data-colores="daltonico"] {
  --sube: #2a78d6;
  --sube-fondo: rgba(42, 120, 214, 0.13);
  --baja: #d9730d;
  --baja-fondo: rgba(217, 115, 13, 0.14);
}
@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"])[data-colores="daltonico"] {
    --sube: #5fa8ff;
    --sube-fondo: rgba(95, 168, 255, 0.15);
    --baja: #ffa24d;
    --baja-fondo: rgba(255, 162, 77, 0.15);
  }
}
:root[data-tema="oscuro"][data-colores="daltonico"] {
  --sube: #5fa8ff;
  --sube-fondo: rgba(95, 168, 255, 0.15);
  --baja: #ffa24d;
  --baja-fondo: rgba(255, 162, 77, 0.15);
}
.si-daltonico { display: none; }
:root[data-colores="daltonico"] .si-normal { display: none; }
:root[data-colores="daltonico"] .si-daltonico { display: inline; }

* { box-sizing: border-box; }

html { -webkit-text-size-adjust: 100%; }

/* La barra de bajar y lo que seleccionas, del color del panel: la gris de
   siempre era lo único que no cambiaba con las bolitas. Se hereda, así que
   vale también para el calendario y lo demás que se desplaza por dentro. */
html {
  --barra: color-mix(in srgb, var(--acento) 45%, transparent);
  scrollbar-color: var(--barra) transparent;
  scrollbar-width: thin;
}
/* Safari no entiende lo de arriba. */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
  border: 3px solid transparent;
  border-radius: 10px;
  background: var(--barra) padding-box;
}
::-webkit-scrollbar-thumb:hover { background-color: var(--acento); }
::selection {
  background: color-mix(in srgb, var(--acento) 32%, transparent);
  color: inherit;
}

body {
  margin: 0;
  min-height: 100vh;
  font: 15px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  color: var(--texto);
  /* Aquí y no en :root: con el miedo, --mancha-1 cambia en el body. */
  --mancha-dia: var(--mancha-2);
  --mancha-hora: var(--mancha-3);
  --manchas:
    radial-gradient(40vw 40vw at 8% 0%, var(--mancha-1), transparent 70%),
    radial-gradient(35vw 35vw at 100% 30%, var(--mancha-dia), transparent 70%),
    radial-gradient(45vw 45vw at 30% 110%, var(--mancha-hora), transparent 70%);
  background-color: var(--fondo);
  background-image: var(--manchas);
  background-attachment: fixed;
}

/* Con el índice de miedo, la mancha de arriba toma su color. */
body.con-animo { --mancha-1: hsl(var(--animo) 85% 80%); }
@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) body.con-animo {
    --mancha-1: hsl(var(--animo) 55% 25%);
  }
}
:root[data-tema="oscuro"] body.con-animo { --mancha-1: hsl(var(--animo) 55% 25%); }

/* Y la de la derecha, con cómo va hoy tu cartera. Sobre el fondo y no mezclada
   con la de la paleta: el rojo con el verde azulado de siempre salía gris. Con
   otra variable y no con --mancha-2, que en el body sería un bucle. --dia va
   registrada para que, al refrescar, pase de un tono a otro poco a poco. */
@property --dia {
  syntax: "<number>";
  inherits: true;
  initial-value: 0;
}
body {
  --dia-desde: 25%;
  --dia-paso: 0.3%;
  transition: --dia 2s var(--suave-curva);
}
/* Sobre el negro hace falta más para que se note. */
@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) body { --dia-desde: 30%; --dia-paso: 0.3%; }
}
:root[data-tema="oscuro"] body { --dia-desde: 30%; --dia-paso: 0.3%; }
body.dia-sube, body.dia-baja {
  --dia-cuanto: calc(var(--dia-desde) + var(--dia) * var(--dia-paso));
  --mancha-dia: color-mix(in oklab, var(--dia-color) var(--dia-cuanto), var(--fondo));
}
body.dia-sube { --dia-color: var(--sube); }
body.dia-baja { --dia-color: var(--baja); }

/* Y la de abajo, con la hora. De día se queda la de la paleta. */
:root[data-hora] { --hora-cuanto: 62%; }
@media (prefers-color-scheme: dark) {
  :root[data-hora]:not([data-tema="claro"]) { --hora-cuanto: 42%; }
}
:root[data-hora][data-tema="oscuro"] { --hora-cuanto: 42%; }
:root[data-hora] body {
  --mancha-hora:
    color-mix(in oklab, var(--hora-color) var(--hora-cuanto), var(--fondo));
}
:root[data-hora="amanecer"] { --hora-color: #ff8fae; }
:root[data-hora="atardecer"] { --hora-color: #ff7f3f; }
:root[data-hora="noche"] { --hora-color: #5b7cff; }

.animo {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 14px 0 0;
  color: var(--suave);
  font-size: 13px;
}
.animo__punto {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: hsl(var(--animo) 75% 48%);
}
.animo__punto--btc { background: var(--aviso); }
.animo + .animo { margin-top: 6px; }

/* El grano: sin él, el degradado parece de plantilla. */
body::after {
  content: "";
  position: fixed;
  inset: 0;
  pointer-events: none;
  opacity: 0.05;
  background-image: url("__GRANO__");
}

.panel {
  max-width: 1080px;
  margin: 0 auto;
  padding: 32px 16px 8px;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}

.cabecera, .tarjeta--grafica, .tarjeta--ancha { grid-column: 1 / -1; }

/* En un monitor grande, tres columnas: las anchas ocupan dos y las pequeñas suben a
   llenar el hueco de al lado. */
@media (min-width: 1500px) {
  .panel:not(.panel--enlace) {
    max-width: 1600px;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    grid-auto-flow: dense;
  }
  .panel:not(.panel--enlace) > .tarjeta--ancha { grid-column: span 2; }
}

.tarjeta, .cabecera {
  position: relative;
  padding: 22px 24px;
  border-radius: var(--radio);
  background: var(--cristal);
  border: 1px solid var(--borde);
  box-shadow: var(--sombra);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter: blur(20px) saturate(180%);
}

/* La línea de luz de arriba, como un borde de vidrio. */
.tarjeta::before, .cabecera::before {
  content: "";
  position: absolute;
  top: 0;
  left: 24px;
  right: 24px;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--luz), transparent);
}

/* Un brillo en el borde que sigue al ratón. En el móvil no hay ratón que seguir. */
@media (hover: hover) and (pointer: fine) {
  .tarjeta::after, .cabecera::after {
    content: "";
    position: absolute;
    inset: -1px;
    padding: 1.5px;
    border-radius: inherit;
    background: radial-gradient(
      200px circle at var(--mx, -999px) var(--my, -999px),
      var(--brillo),
      transparent 80%
    );
    /* Solo el marco: el relleno de dentro se recorta. */
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
    -webkit-mask-composite: xor;
    mask-composite: exclude;
    opacity: 0;
    pointer-events: none;
    transition: opacity var(--rapido) var(--suave-curva);
  }
  .tarjeta:hover::after, .cabecera:hover::after { opacity: 1; }
}

.seccion {
  animation: entra var(--lento) var(--suave-curva) both;
  animation-delay: calc(var(--i) * 70ms);
}

/* Al refrescar no se repite la entrada, solo late lo que cambia. */
.recargado .seccion { animation: none; }

@keyframes entra {
  from { opacity: 0; transform: translateY(14px) scale(0.99); }
}

/* Las que al abrir quedan por debajo entran al llegar a ellas, al ritmo del dedo.
   Lo marca el JS solo si el navegador sabe hacerlo; si no, entran como todas. */
.tarjeta.seccion.asoma {
  animation: asoma linear both;
  animation-timeline: view();
  animation-range: entry 5% entry 55%;
}
@keyframes asoma {
  from { opacity: 0; transform: translateY(40px) scale(0.97); }
}

h2 {
  margin: 0 0 14px;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--suave);
}
.h2__cambio { font-weight: 700; }
/* Que no quede una palabra sola en la última línea, que en el móvil pasaba mucho. */
h2, .estado__texto, .plan__dice, .banco__dice, .visita { text-wrap: balance; }
p, li, dd, small { text-wrap: pretty; }
.tarjeta__cabeza {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.tarjeta__cabeza h2 { margin: 0; }
/* Una rayita arriba en el centro, como la de las hojas del móvil. */
.asa {
  position: absolute;
  top: 4px;
  left: 50%;
  width: 44px;
  height: 14px;
  margin-left: -22px;
  padding: 0;
  border: 0;
  border-radius: var(--radio-chico);
  background: none;
  cursor: grab;
  opacity: 0;
  touch-action: none;
  transition: opacity var(--rapido);
}
.asa::before {
  content: "";
  position: absolute;
  inset: 5px 8px;
  border-radius: var(--radio-chico);
  background: var(--suave);
  opacity: 0.5;
}
.tarjeta:hover > .asa, .asa:focus-visible, .arrastrando > .asa { opacity: 1; }
.asa:focus-visible { outline: 2px solid var(--acento); outline-offset: 1px; }
/* Sin ratón no hay hover: que se vea un poco siempre. */
@media (hover: none) { .asa { opacity: 0.6; } }
.arrastrando {
  z-index: 2;
  outline: 2px solid var(--acento);
  outline-offset: -1px;
}
.arrastrando, .arrastrando .asa { cursor: grabbing; }
.plegar {
  text-align: left;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin: -4px -6px;
  padding: 4px 6px;
  border: 0;
  border-radius: 8px;
  background: none;
  color: inherit;
  font: inherit;
  letter-spacing: inherit;
  text-transform: inherit;
  cursor: pointer;
}
.plegar::before {
  content: var(--icono, none);
  flex: none;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  margin-right: 3px;
  border-radius: 9px;
  background: var(--neutro-fondo);
  font-size: 14px;
  line-height: 1;
  letter-spacing: 0;
}
/* Con el texto de la barra vacío, el lector de pantalla no dice «maletín». */
@supports (content: "x" / "") {
  .plegar::before { content: var(--icono, none) / ""; }
}
.plegar::after {
  content: "";
  width: 6px;
  height: 6px;
  margin: -3px 0 0 2px;
  border: solid currentColor;
  border-width: 0 1.5px 1.5px 0;
  transform: rotate(45deg);
  opacity: 0.6;
  transition: transform var(--rapido) var(--suave-curva);
}
.plegar[aria-expanded="false"]::after { margin-top: 1px; transform: rotate(-45deg); }
.plegar:hover { color: var(--texto); }
.plegar:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.tramos, .ordenes, .vistas, .filtros {
  display: inline-flex;
  padding: 3px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--cristal);
}
.tramo, .orden, .tinte, .vista, .ver-medias, .filtro {
  padding: 3px 10px;
  border: 0;
  border-radius: var(--radio-chico);
  background: none;
  color: var(--suave);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  cursor: pointer;
  transition: background var(--rapido) var(--suave-curva),
    color var(--rapido) var(--suave-curva);
}
.tramo:hover, .orden:hover, .tinte:hover, .vista:hover, .ver-medias:hover,
.filtro:hover { color: var(--texto); }
.tramo[aria-pressed="true"], .orden[aria-pressed="true"], .tinte[aria-pressed="true"],
.vista[aria-pressed="true"], .ver-medias[aria-pressed="true"],
.filtro[aria-pressed="true"] {
  background: var(--acento);
  color: var(--fondo);
  animation: aparece 300ms var(--muelle);
}
.tramo:focus-visible, .orden:focus-visible, .tinte:focus-visible, .vista:focus-visible,
.ver-medias:focus-visible, .filtro:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
.filtros { flex-wrap: wrap; margin-bottom: 8px; }
.apartados {
  grid-column: 1 / -1;
  position: relative;
  display: flex;
  justify-content: center;
  justify-content: safe center;
  gap: 8px;
  /* El hueco de los lados es para que el contorno del foco no se corte. */
  margin: 0 -16px;
  padding: 3px 16px;
  overflow-x: auto;
  scrollbar-width: none;
}
.apartados::-webkit-scrollbar { display: none; }
.apartado {
  flex: none;
  padding: 8px 16px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--cristal);
  color: var(--suave);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  transition: background var(--rapido) var(--suave-curva),
    color var(--rapido) var(--suave-curva),
    transform var(--rapido) var(--muelle);
}
.apartado[hidden] { display: none; }
.apartado:hover { color: var(--texto); }
.apartado:active { transform: scale(0.96); }
.apartado[aria-pressed="true"] {
  border-color: transparent;
  background: var(--acento);
  color: var(--fondo);
}
.apartado:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.filtro small { margin-left: 2px; font-size: 11px; opacity: 0.7; }
.h2__cuenta {
  display: inline-block;
  min-width: 1.6em;
  margin-left: 4px;
  padding: 1px 6px;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
  font-size: 11px;
  letter-spacing: 0;
  text-align: center;
  vertical-align: 1px;
}

.cabecera__fila {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.cabecera__lado, .botones { display: inline-flex; align-items: center; gap: 10px; }
.ojo, .copiar, .campana, .tema, .lupa,
.compacto, .elegir, .tele {
  display: inline-grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--cristal);
  color: var(--texto);
  font-size: 16px;
  cursor: pointer;
  transition: transform var(--rapido) var(--muelle);
}
.campana[hidden] { display: none; }
.ojo:hover, .copiar:hover, .campana:hover, .tema:hover, .lupa:hover,
.compacto:hover, .elegir:hover, .tele:hover {
  transform: scale(1.08);
}
.ojo:active, .copiar:active, .campana:active, .tema:active, .lupa:active,
.compacto:active, .elegir:active, .tele:active {
  transform: scale(0.94);
}
.temblor { animation: temblor 400ms var(--suave-curva); }
@keyframes temblor {
  20%, 60% { transform: translateX(-3px); }
  40%, 80% { transform: translateX(3px); }
}
.ojo:focus-visible, .copiar:focus-visible, .campana:focus-visible,
.tema:focus-visible, .lupa:focus-visible, .compacto:focus-visible,
.elegir:focus-visible, .tele:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
/* Hasta que el JS pone los puntos, que no se vea la cifra ni un instante. */
.oculto .dinero:not([data-v]) { visibility: hidden; }
.marca { font-weight: 700; letter-spacing: -0.01em; }

.estado {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  margin: -4px 0 -4px -8px;
  border: 0;
  border-radius: var(--radio-chico);
  background: none;
  font: inherit;
  font-size: 13px;
  text-align: left;
  color: var(--suave);
  cursor: pointer;
  transition: background var(--rapido) var(--suave-curva);
}
.estado:hover { background: var(--neutro-fondo); }
.estado:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.estado.estado--cargando { opacity: 0.6; cursor: progress; }
.estado.estado--cargando .estado__punto { animation: pulso 0.6s ease-out infinite; }

.estado__punto {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--sube);
  box-shadow: 0 0 0 0 var(--sube);
  animation: pulso 2.4s ease-out infinite;
}

.estado--parado .estado__punto { background: var(--aviso); animation: none; }

/* Lo que falta para el siguiente refresco: se vacía en un minuto y se vuelve a
   llenar al refrescar. El JS mueve --queda de 1 a 0. */
@property --queda {
  syntax: "<number>";
  inherits: true;
  initial-value: 1;
}
.estado__anillo {
  --queda: 1;
  position: relative;
  display: inline-grid;
  place-items: center;
  width: 16px;
  height: 16px;
  flex: none;
  transition: --queda 1s linear;
}
.estado__anillo::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(
    var(--sube) calc(var(--queda) * 360deg), var(--linea-fila) 0
  );
  -webkit-mask: radial-gradient(circle, transparent 5.5px, #000 6px);
  mask: radial-gradient(circle, transparent 5.5px, #000 6px);
  opacity: 0.55;
}
.estado--parado .estado__anillo::before {
  background: conic-gradient(
    var(--aviso) calc(var(--queda) * 360deg), var(--linea-fila) 0
  );
}
.estado__texto time { cursor: help; }
.estado__hora { display: none; }
@media (hover: none) {
  .estado__hora { display: inline; }
}
.estado--parado .estado__texto { color: var(--aviso); font-weight: 600; }

@keyframes pulso {
  70% { box-shadow: 0 0 0 7px transparent; }
}

.etiqueta { margin: 26px 0 2px; color: var(--suave); }

.total {
  margin: 0;
  font-size: clamp(36px, 7vw, 56px);
  font-weight: 750;
  letter-spacing: -0.03em;
  line-height: 1.1;
}

.total--vacio { color: var(--suave); }
/* Los céntimos, pequeños y apagados: lo que se lee de un vistazo son los euros. */
.total__cent {
  font-size: 0.55em;
  font-weight: 650;
  letter-spacing: 0;
  color: color-mix(in srgb, currentColor 55%, transparent);
}

.total__cambia {
  display: inline-flex;
  align-items: center;
  gap: 0.22em;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  letter-spacing: inherit;
  text-align: left;
  cursor: pointer;
}
.total__cambia:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 4px;
  border-radius: 8px;
}
.total__moneda {
  display: inline-grid;
  place-items: center;
  width: 1.9em;
  height: 1.9em;
  border-radius: 50%;
  background: var(--neutro-fondo);
  color: var(--suave);
  font-size: max(12px, 0.3em);
  font-weight: 650;
  letter-spacing: 0;
  transition: color var(--rapido), background var(--rapido);
}
.total__cambia:hover .total__moneda {
  background: var(--acento);
  color: #fff;
}

.cabecera__cuerpo {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px 32px;
  flex-wrap: wrap;
}
.anillo { display: flex; align-items: center; gap: 18px; }
.anillo svg { width: 112px; height: 112px; flex: none; }
.anillo circle {
  fill: none;
  stroke: var(--c);
  stroke-width: 6;
  animation: trozo var(--lento) var(--suave-curva) both 200ms;
}
@keyframes trozo { from { stroke-dasharray: 0 100; } }
.recargado .anillo circle { animation: none; }
.anillo__dibujo { position: relative; flex: none; }
.anillo__centro {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: var(--c, var(--texto));
  font-size: 14px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  opacity: 0;
  transform: scale(0.85);
  transition: opacity var(--rapido), transform var(--rapido) var(--muelle);
  pointer-events: none;
}
.anillo--viendo .anillo__centro { opacity: 1; transform: none; }
/* Con el aro de /ideal por dentro el hueco es más chico. */
.anillo--ideal .anillo__centro { font-size: 11px; }
.anillo [data-trozo] {
  transition: opacity var(--rapido), stroke-width var(--rapido) var(--suave-curva);
}
.anillo circle[data-trozo] { cursor: pointer; }
.anillo--viendo [data-trozo]:not(.anillo__activo) { opacity: 0.3; }
.anillo circle.anillo__activo { stroke-width: 8; }
.anillo__leyenda li { border-radius: 6px; cursor: default; }
.anillo__leyenda li:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
.anillo__leyenda {
  display: grid;
  gap: 4px;
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 13px;
}
.anillo__leyenda li {
  display: grid;
  grid-template-columns: 10px auto auto;
  align-items: center;
  gap: 8px;
}
.anillo__leyenda li::before {
  content: "";
  width: 10px;
  height: 10px;
  border-radius: 3px;
  background: var(--c);
}
.anillo__leyenda span { color: var(--suave); }
.anillo__leyenda b {
  font-variant-numeric: tabular-nums;
  text-align: right;
  white-space: nowrap;
}
.anillo .anillo__ideal { stroke-width: 2.4; }
.anillo--ideal .anillo__leyenda li { grid-template-columns: 10px auto auto auto; }
/* Centrado con el bloque de abajo, el anillo se quedaba colgando. */
.anillo:has(.mover) { align-items: flex-start; }
.mover {
  margin-top: 10px;
  padding: 8px 12px;
  border-radius: 14px;
  background: var(--aviso-fondo);
  font-size: 12.5px;
}
.mover small { color: var(--suave); }
.mover ul { display: grid; gap: 2px; margin: 4px 0 0; padding: 0; list-style: none; }
.mover b { font-variant-numeric: tabular-nums; }
.mover li { animation: aparece 450ms var(--muelle) both 500ms; }
.anillo__leyenda i {
  font-style: normal;
  font-variant-numeric: tabular-nums;
  text-align: right;
  white-space: nowrap;
  color: var(--suave);
}
.anillo__leyenda .anillo__fuera { color: var(--aviso); font-weight: 600; }
/* No tiene trozo fuera, solo en el aro de dentro: el cuadro va hueco. */
.anillo__leyenda .anillo__falta::before {
  background: none;
  box-shadow: inset 0 0 0 2px var(--c);
}
.aportes { flex: 1 1 260px; max-width: 420px; }
.aportes__titulo {
  margin: 0 0 8px;
  font-size: 12px;
  color: var(--suave);
}
.aportes ul { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; }
.aporte {
  display: grid;
  grid-template-columns: 84px 1fr auto;
  align-items: center;
  gap: 10px;
  font-size: 13px;
}
.aporte > span:first-child {
  color: var(--suave);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.aporte b { font-variant-numeric: tabular-nums; text-align: right; min-width: 84px; }
.aporte__barra {
  position: relative;
  height: 8px;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
}
/* La raya del cero: a un lado lo que gana, al otro lo que pierde. */
.aporte__barra::before {
  content: "";
  position: absolute;
  left: 50%;
  top: -3px;
  bottom: -3px;
  width: 1px;
  background: var(--suave);
  opacity: 0.5;
}
.aporte__barra span {
  position: absolute;
  top: 0;
  bottom: 0;
  width: calc(var(--ancho) * 50%);
  animation: aporte var(--lento) var(--suave-curva) both 300ms;
}
.aporte--sube .aporte__barra span {
  left: 50%;
  border-radius: 0 var(--radio-chico) var(--radio-chico) 0;
  background: var(--sube);
  transform-origin: left;
}
.aporte--baja .aporte__barra span {
  right: 50%;
  border-radius: var(--radio-chico) 0 0 var(--radio-chico);
  background: var(--baja);
  transform-origin: right;
}
@keyframes aporte { from { transform: scaleX(0); } }
.tesis__lista {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.tesis {
  display: grid;
  gap: 6px;
  padding: 12px 14px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-medio);
  background: var(--cristal);
  animation: aparece 450ms var(--muelle) both;
}
.tesis__cabeza {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.tesis q {
  font-size: 14px;
  line-height: 1.4;
  quotes: "«" "»";
  /* Tres líneas como mucho: es para acordarte, no para leerla entera. */
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.tesis small {
  color: var(--suave);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.tesis__plazo {
  height: 4px;
  overflow: hidden;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
}
.tesis__plazo span {
  display: block;
  height: 100%;
  width: calc(var(--hecho) * 100%);
  border-radius: inherit;
  background: var(--acento);
  transform-origin: left;
  animation: aporte var(--lento) var(--suave-curva) both 300ms;
}
.apuestas { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
.apuesta {
  display: grid;
  gap: 8px;
  padding: 12px 14px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-medio);
  background: var(--cristal);
}
.apuesta__cabeza {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 4px 10px;
}
.apuesta__cabeza small { color: var(--suave); font-size: 12px; }
.apuesta__cifras {
  display: grid;
  /* En el móvil no caben tres precios en fila: pasan a dos. */
  grid-template-columns: repeat(auto-fit, minmax(118px, 1fr));
  gap: 8px;
  margin: 0;
}
.apuesta__cifras dt { color: var(--suave); font-size: 11px; }
.apuesta__cifras dd {
  margin: 2px 0 0;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.apuesta__va { margin: 0; font-size: 12px; font-weight: 600; }
.apuesta__va--bien { color: var(--sube); }
.apuesta__va--mal { color: var(--baja); }
.apuesta__ultima { margin: 12px 0 0; font-size: 13px; }
.tesis__marcador {
  color: var(--suave);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.sitios { margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--borde); }
.sitios__titulo { margin: 0 0 10px; font-size: 12px; color: var(--suave); }
.sitios__titulo span { font-variant-numeric: tabular-nums; }
.sitios__barra {
  display: flex;
  gap: 3px;
  height: 10px;
  margin-bottom: 12px;
  overflow: hidden;
  border-radius: var(--radio-chico);
}
.sitios__trozo {
  flex: var(--peso) 1 0;
  min-width: 4px;
  background: var(--sitio);
  transform-origin: left;
  animation: aporte var(--lento) var(--suave-curva) both 300ms;
}
.sitios ul {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 8px 18px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.sitio {
  display: grid;
  grid-template-columns: 10px 1fr auto;
  align-items: center;
  gap: 4px 10px;
  font-size: 13px;
}
.sitio > span:nth-child(2) { min-width: 0; }
.sitio small {
  display: block;
  overflow: hidden;
  color: var(--suave);
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sitio__cifras {
  display: grid;
  justify-items: end;
  font-variant-numeric: tabular-nums;
}
.sitio__cifras .dinero { color: var(--suave); font-size: 11px; }
.sitios code { white-space: nowrap; }
.sitio__punto {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--sitio);
}
.sitio--exchange { --sitio: var(--aviso); }
.sitio--monedero { --sitio: var(--acento); }
.sitio--otro { --sitio: var(--reparto-3); }
.sitio--nada { --sitio: var(--neutro-fondo); }
.anillo__nota {
  display: block;
  margin-top: 6px;
  font-size: 11px;
  color: var(--suave);
}

.detalle {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  margin: 12px 0 0;
}

.detalle__nota { color: var(--suave); font-size: 13px; margin-right: 8px; }
.detalle__par { display: inline-flex; align-items: center; gap: 10px; }

.visita {
  margin: 12px 0 0;
  color: var(--suave);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  animation: aparece 450ms var(--muelle) both 250ms;
}
.visita b { font-weight: 600; white-space: nowrap; }
.hace-un-año {
  margin: 8px 0 0;
  color: var(--suave);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  text-wrap: balance;
}
.hace-un-año b { font-weight: 600; white-space: nowrap; }
.hace-un-año .sube { color: var(--sube); }
.hace-un-año .baja { color: var(--baja); }
.recargado .visita { animation: none; }
.fila__visita {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 7px;
  border-radius: 99px;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  background: var(--linea-fila);
  white-space: nowrap;
}

.record { margin: 14px 0 0; max-width: 340px; }
.record__texto {
  margin: 0 0 6px;
  color: var(--suave);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.record__barra {
  display: block;
  height: 4px;
  border-radius: 99px;
  background: var(--linea-fila);
  overflow: hidden;
}
.record__barra span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--acento), var(--sube));
  transform-origin: left;
  animation: crece 900ms var(--suave-curva) both 300ms;
}
@keyframes crece { from { transform: scaleX(0); } }
.recargado .record__barra span { animation: none; }
.record--meta { margin-top: 10px; }
.record__peor { margin: 8px 0 0; max-width: 400px; }
.record__peor b { font-weight: 600; }
.record--meta .record__barra span {
  background: linear-gradient(90deg, var(--aviso), var(--sube));
}

.tarjeta--corta { align-self: start; }
.limite { padding: 4px 0 14px; border-bottom: 1px solid var(--linea-fila); }
.limite:last-child { border-bottom: 0; padding-bottom: 0; }
.limite p {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin: 0 0 8px;
  font-variant-numeric: tabular-nums;
}
.limite p span { font-weight: 600; }
.limite small {
  display: block;
  margin-top: 6px;
  color: var(--suave);
  font-size: 12.5px;
}
.limite__barra {
  display: block;
  height: 6px;
  border-radius: 99px;
  background: var(--linea-fila);
  overflow: hidden;
}
.limite__barra span {
  display: block;
  height: 100%;
  border-radius: inherit;
  transform-origin: left;
  animation: crece 900ms var(--suave-curva) both 300ms;
}
.limite--sube .limite__barra span { background: var(--sube); }
.limite--aviso .limite__barra span { background: var(--aviso); }
.limite--baja .limite__barra span { background: var(--baja); }
.limite--baja small { color: var(--baja); }
.recargado .limite__barra span { animation: none; }

.pastilla {
  padding: 4px 11px;
  border-radius: var(--radio-chico);
  font-weight: 600;
  font-size: 14px;
  /* El espacio antes del % es normal y la partía: el % se iba solo abajo. */
  white-space: nowrap;
}

.pastilla--sube { color: var(--sube); background: var(--sube-fondo); }
.pastilla--baja { color: var(--baja); background: var(--baja-fondo); }
.pastilla--neutro { color: var(--suave); background: var(--neutro-fondo); }
.pastilla--caliente { color: var(--aviso); background: var(--aviso-fondo); }
.pastilla--fria { color: var(--acento); background: var(--acento-fondo); }
.pastilla--marca {
  margin-left: 6px;
  padding: 1px 7px;
  font-size: 10.5px;
  font-weight: 650;
  white-space: nowrap;
  vertical-align: 1px;
}
.fila__pastillas {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 6px;
  margin-top: 4px;
}
.pastilla--rsi {
  padding: 1px 8px;
  font-size: 11px;
}

.total, .num, .pastilla, .pico__cifra, .grafica__fechas, .fila small {
  font-variant-numeric: tabular-nums;
}

/* Hueco arriba y abajo para el máximo y el mínimo: si no, pisan la línea. */
.grafica__zona { position: relative; padding: 26px 0; }
.grafica svg { display: block; width: 100%; height: 200px; overflow: visible; }
.grafica__linea {
  fill: none;
  stroke-width: 2.5;
  stroke-linejoin: round;
  stroke-linecap: round;
}
.grafica--sube .grafica__linea { stroke: var(--sube); }
.grafica--baja .grafica__linea { stroke: var(--baja); }
.grafica--neutro .grafica__linea { stroke: var(--acento); }
.grafica__area { fill: url(#relleno); }
/* Mientras la línea cambia de tramo, las cifras de los picos aún no cuadran. */
.grafica__picos { transition: opacity var(--rapido) var(--suave-curva); }
.cambiando .grafica__picos { opacity: 0; }
.grafica--sube .grafica__luz { stop-color: var(--sube); stop-opacity: 0.28; }
.grafica--baja .grafica__luz { stop-color: var(--baja); stop-opacity: 0.28; }
.grafica--neutro .grafica__luz { stop-color: var(--acento); stop-opacity: 0.28; }
.grafica__sombra { stop-color: var(--fondo); stop-opacity: 0; }
.grafica--dos .grafica__linea { stroke: url(#dos-linea); }
.grafica--dos .grafica__area { fill: url(#dos-relleno); }
.dos--sube { stop-color: var(--sube); }
.dos--baja { stop-color: var(--baja); }
.dos--lejos { stop-opacity: 0.32; }
.dos--cerca { stop-opacity: 0.06; }

.grafica__picos {
  position: absolute;
  inset: 26px 0;
  pointer-events: none;
}

.pico {
  position: absolute;
  top: 0;
  width: 9px;
  height: 9px;
  margin: -4.5px 0 0 -4.5px;
  border-radius: 50%;
  background: var(--texto);
  box-shadow: 0 0 0 3px var(--cristal);
  animation: aparece 500ms var(--muelle) both 400ms;
}
.grafica__botones { display: inline-flex; gap: 6px; white-space: nowrap; }
/* En el móvil no caben los dos con todo su texto: la flecha ya se entiende. */
@media (max-width: 480px) {
  .png__texto { display: none; }
}
.repetir, .png, .entera {
  padding: 4px 12px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--cristal);
  color: var(--texto);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: transform var(--rapido) var(--muelle);
}
.repetir:hover, .png:hover, .entera:hover {
  color: var(--acento);
  transform: scale(1.04);
}
.repetir:focus-visible, .png:focus-visible, .entera:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}

.grafica__btc {
  fill: none;
  stroke: var(--aviso);
  stroke-width: 1.5;
  stroke-dasharray: 5 5;
  opacity: 0.75;
}
/* La de antes, floja y por detrás: está para comparar, no para leerla. */
.grafica__antes {
  fill: none;
  stroke: var(--suave);
  stroke-width: 1.5;
  stroke-linejoin: round;
  opacity: 0.45;
}
.cambiando .grafica__antes { opacity: 0; }
.grafica__leyenda {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 18px;
  margin: 12px 0 0;
  font-size: 12.5px;
  color: var(--suave);
}
.leyenda::before {
  content: "";
  display: inline-block;
  width: 16px;
  margin-right: 6px;
  vertical-align: middle;
  border-top: 2px solid var(--acento);
}
.grafica--sube .leyenda--tuya::before { border-top-color: var(--sube); }
.grafica--baja .leyenda--tuya::before { border-top-color: var(--baja); }
.leyenda--antes::before { border-top: 2px solid var(--suave); opacity: 0.6; }
.leyenda--btc::before { border-top: 2px dashed var(--aviso); }
.leyenda--metido::before { border-top: 2px dotted var(--suave); }
/* Lo metido: el hueco entre esta raya y la línea es lo que ganas o pierdes. */
.grafica__metido {
  stroke: var(--suave);
  stroke-width: 1.5;
  stroke-dasharray: 1 5;
  stroke-linecap: round;
  opacity: 0.8;
}
.metido {
  position: absolute;
  right: 0;
  transform: translateY(-120%);
  padding: 1px 8px;
  border-radius: var(--radio-chico);
  background: var(--cristal);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  color: var(--suave);
  font-size: 11px;
  white-space: nowrap;
  animation: metido 600ms var(--suave-curva) both 500ms;
}
@keyframes metido { from { opacity: 0; } }
.recargado .metido { animation: none; }
.repitiendo .metido { opacity: 0; }

.grafica__zona { touch-action: pan-y; }
/* Acercada, las capas se ensanchan y se corren a la izquierda: lo que va en %
   dentro de ellas (picos, cursor, compras) sigue en su sitio sin tocarlo. */
.grafica__zona.acercada { overflow-x: clip; }
.acercada > svg {
  width: calc(var(--zoom) * 100%);
  margin-left: calc(var(--desde) * var(--zoom) * -100%);
}
.acercada > .grafica__picos {
  right: auto;
  left: calc(var(--desde) * var(--zoom) * -100%);
  width: calc(var(--zoom) * 100%);
}
/* El de lo metido va pegado a la derecha de la capa, que ya no se ve. */
.acercada .metido { display: none; }
.grafica__zona[data-medir] {
  cursor: crosshair;
  -webkit-user-select: none;
  user-select: none;
}
/* Lo que mides arrastrando de un punto a otro. */
.medida {
  position: absolute;
  top: -14px;
  bottom: 0;
  border: 1px solid var(--tono);
  border-width: 0 1px;
  background: color-mix(in srgb, var(--tono) 14%, transparent);
  --tono: var(--acento);
}
.medida[hidden] { display: none; }
.medida--sube { --tono: var(--sube); }
.medida--baja { --tono: var(--baja); }
.medida__texto {
  position: absolute;
  bottom: -24px;
  left: 50%;
  transform: translateX(calc(var(--x) * -1));
  padding: 2px 8px;
  border-radius: 8px;
  background: var(--cristal);
  color: var(--texto);
  font-size: 12px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.medida__texto b { color: var(--tono); }
.midiendo .pico { opacity: 0.25; }
.midiendo .pico__cifra { opacity: 0; }
.cursor, .cursor__punto, .cursor__texto {
  position: absolute;
  opacity: 0;
  transition: opacity var(--rapido) var(--suave-curva);
}
.cursor { top: -14px; bottom: 0; border-left: 1px dashed var(--suave); }
.cursor__punto {
  width: 9px;
  height: 9px;
  margin: -4.5px 0 0 -4.5px;
  border-radius: 50%;
  background: var(--acento);
  box-shadow: 0 0 0 3px var(--cristal);
}
.cursor__texto {
  top: -26px;
  transform: translateX(calc(var(--x) * -1));
  padding: 2px 8px;
  border-radius: 8px;
  background: var(--cristal);
  font-size: 12px;
  font-weight: 600;
  white-space: pre;
  text-align: center;
  font-variant-numeric: tabular-nums;
}
.cursor__texto--dos { top: -44px; }
.viendo .cursor, .viendo .cursor__punto, .viendo .cursor__texto { opacity: 1; }
/* Mientras miras un punto, las cifras del máximo y el mínimo estorban. */
.viendo .pico { opacity: 0.25; }
.viendo .pico__cifra { opacity: 0; }
/* Repitiendo, el máximo y el mínimo destriparían cómo acaba. */
.repitiendo .pico { opacity: 0; }

.pico__cifra {
  position: absolute;
  left: 50%;
  bottom: 14px;
  transform: translateX(calc(var(--x) * -1));
  padding: 2px 8px;
  border-radius: 8px;
  background: var(--cristal);
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}
.pico--abajo .pico__cifra { bottom: auto; top: 14px; }

.grafica__fechas {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
  font-size: 12px;
  color: var(--suave);
}

.lista { list-style: none; margin: 0; padding: 0; }

.fila {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) 100px minmax(0, 1fr) minmax(0, 1fr) 110px;
  align-items: center;
  gap: 16px;
  padding: 12px 0;
  border-top: 1px solid var(--linea-fila);
  animation: aparece 500ms var(--muelle) both;
}

.recargado .fila { animation: none; }

.fila:first-child, .fila--primera { border-top: 0; }

.fila--total { border-top: 2px solid var(--linea-fila); }
.fila--total strong { font-weight: 750; }
/* Ancho fijo para el precio: con auto cada fila medía distinto y las rayas no
   quedaban en línea. 8.5em da para $1.000.000,00. */
.fila--cerca {
  margin: 0 -12px;
  padding-left: 12px;
  padding-right: 12px;
  border-radius: 14px;
  background: var(--neutro-fondo);
  box-shadow: inset 3px 0 var(--acento);
}
.fila--cerca + .fila { border-top-color: transparent; }
.fila--alerta { row-gap: 8px; }
.cercania {
  grid-column: 1 / -1;
  height: 4px;
  border-radius: 99px;
  background: var(--linea-fila);
  overflow: hidden;
}
.cercania span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--acento);
  transform-origin: left;
  animation: crece 900ms var(--suave-curva) both 300ms;
}
.recargado .cercania span { animation: none; }
.cerca { color: var(--acento); font-weight: 600; white-space: nowrap; }
.ciclo { padding-top: 14px; border-top: 1px solid var(--linea-fila); }
.ciclo p { margin: 0; }
.ciclo p:first-child { display: flex; justify-content: space-between; }
.ciclo .cercania { display: block; margin: 8px 0; }
.apilada svg {
  display: block;
  width: 100%;
  height: 150px;
  border-radius: var(--radio-medio);
  overflow: hidden;
  animation: destapa 1.2s var(--suave-curva) both;
}
.recargado .apilada svg { animation: none; }
/* Lejos del récord: el cero arriba y hacia abajo lo que faltaba. */
.bajo__zona { position: relative; }
.bajo svg {
  display: block;
  width: 100%;
  height: 120px;
  border-top: 1px solid var(--borde);
  animation: destapa 1.2s var(--suave-curva) both;
}
.recargado .bajo svg { animation: none; }
.bajo__area { fill: var(--baja); fill-opacity: 0.18; }
.bajo__linea {
  fill: none;
  stroke: var(--baja);
  stroke-width: 1.5;
  stroke-linejoin: round;
}
.bajo__peor {
  position: absolute;
  width: 9px;
  height: 9px;
  margin: -4.5px 0 0 -4.5px;
  border-radius: 50%;
  background: var(--baja);
  box-shadow: 0 0 0 3px var(--cristal);
  cursor: help;
}
.bajo .detalle__datos { margin-top: 14px; }
@keyframes destapa {
  from { clip-path: inset(0 100% 0 0); }
  to { clip-path: inset(0 0 0 0); }
}
.apilada__capa {
  fill: var(--c);
  fill-opacity: 0.82;
  stroke: var(--luz);
  stroke-width: 1;
  vector-effect: non-scaling-stroke;
  transition: fill-opacity var(--rapido) var(--suave-curva);
}
.apilada__capa:hover { fill-opacity: 1; }
.apilada__leyenda {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 22px;
  margin: 14px 0 0;
  padding: 0;
  list-style: none;
  font-variant-numeric: tabular-nums;
}
.apilada__leyenda li { display: flex; align-items: baseline; gap: 8px; }
.apilada__leyenda li::before {
  content: "";
  width: 10px;
  height: 10px;
  border-radius: 3px;
  background: var(--c);
  align-self: center;
}
.apilada__leyenda b { font-weight: 650; }
.apilada__leyenda small { font-size: 12.5px; }
.comparar svg {
  display: block;
  width: 100%;
  height: 170px;
  overflow: visible;
  animation: destapa-linea 1.4s var(--suave-curva) both;
}
.recargado .comparar svg { animation: none; }
/* Con margen: si no, el trazo de arriba y de abajo se queda cortado a la mitad. */
@keyframes destapa-linea {
  from { clip-path: inset(-8px 100% -8px -8px); }
  to { clip-path: inset(-8px -8px -8px -8px); }
}
.comparar__linea {
  fill: none;
  stroke: var(--c);
  stroke-width: 2.25;
  stroke-linejoin: round;
  stroke-linecap: round;
  transition: opacity var(--rapido) var(--suave-curva),
    stroke-width var(--rapido) var(--suave-curva),
    transform var(--lento) var(--suave-curva);
}
.comparar .comparar__linea--quitada { opacity: 0; }
.comparar__cien {
  transition: transform var(--lento) var(--suave-curva);
  stroke: var(--suave);
  stroke-opacity: 0.45;
  stroke-dasharray: 4 5;
}
.comparar[data-activa] .comparar__linea { opacity: 0.18; }
.comparar[data-activa] .comparar__linea.activa { opacity: 1; stroke-width: 3.5; }
.comparar__leyenda {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 10px;
  margin: 14px 0 0;
  padding: 0;
  list-style: none;
  font-variant-numeric: tabular-nums;
}
.comparar__leyenda li {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px 5px 10px;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
  cursor: pointer;
  transition: background var(--rapido) var(--suave-curva);
}
.comparar__leyenda li[aria-pressed="false"] { opacity: 0.5; }
.comparar__leyenda li[aria-pressed="false"] span { text-decoration: line-through; }
.comparar__leyenda li::before {
  content: "";
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--c);
}
.comparar__leyenda li:hover, .comparar__leyenda li:focus-visible {
  background: var(--acento-fondo);
  outline: none;
}
.comparar__leyenda b { font-weight: 650; }
.avisados {
  margin: 22px 0 2px;
  padding-top: 14px;
  border-top: 1px dashed var(--linea-fila);
  color: var(--suave);
  font-size: 12.5px;
  font-weight: 650;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.fila--corta { grid-template-columns: minmax(0, 1fr) 80px 8.5em; }
.fila--alerta { grid-template-columns: minmax(0, 1fr) auto; }
.fila--abre { cursor: pointer; }
.abrir {
  display: inline-grid;
  place-items: center;
  width: 22px;
  height: 22px;
  margin-left: 6px;
  padding: 0;
  border: 0;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
  color: var(--suave);
  vertical-align: -3px;
  cursor: pointer;
  transition: transform var(--rapido) var(--muelle), color var(--rapido);
}
.abrir::before { content: "▾"; font-size: 13px; line-height: 1; }
.abrir[aria-expanded="true"] { transform: rotate(180deg); color: var(--acento); }
.fila--abre:hover .abrir { color: var(--acento); }
.abrir:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.precio-copia {
  padding: 0;
  border: 0;
  border-radius: 4px;
  background: none;
  color: inherit;
  font: inherit;
  font-variant-numeric: inherit;
  letter-spacing: inherit;
  cursor: copy;
  transition: color var(--rapido);
}
.precio-copia:hover { color: var(--acento); }
/* Subrayado y no contorno: en la cartera su línea recorta lo que se sale. */
.precio-copia:focus-visible {
  outline: none;
  color: var(--acento);
  text-decoration: underline 2px;
  text-underline-offset: 2px;
}
.estrella {
  width: 22px;
  height: 22px;
  margin-left: 4px;
  padding: 0;
  border: 0;
  border-radius: var(--radio-chico);
  background: none;
  color: var(--suave);
  font-size: 14px;
  line-height: 1;
  opacity: 0.45;
  cursor: pointer;
  transition: opacity var(--rapido), color var(--rapido),
    transform var(--rapido) var(--muelle);
}
.estrella:hover { opacity: 1; }
.estrella:active { transform: scale(1.25); }
.estrella[aria-pressed="true"] { color: var(--aviso); opacity: 1; }
.estrella:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.detalle-cripto {
  padding: 4px 0 18px;
  animation: aparece 450ms var(--muelle) both;
}
.detalle-cripto[hidden] { display: none; }
.vecinas { display: flex; justify-content: space-between; margin-bottom: 10px; }
.vecinas[hidden], .vecina[hidden] { display: none; }
.vecina {
  padding: 5px 12px;
  border: 0;
  border-radius: 999px;
  background: var(--neutro-fondo);
  color: var(--suave);
  font: inherit;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: color var(--rapido);
}
/* La siguiente siempre a la derecha, aunque no haya anterior. */
.vecina[data-paso="1"] { margin-left: auto; }
.vecina:hover { color: var(--acento); }
.vecina:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.detalle__grafica { display: block; width: 100%; height: 120px; overflow: visible; }
.detalle__grafica path { fill: none; stroke-width: 2; stroke-linejoin: round; }
.detalle__grafica--sube path { stroke: var(--sube); }
.detalle__grafica--baja path { stroke: var(--baja); }
.detalle__grafica--neutro path { stroke: var(--acento); }
.detalle__medio {
  fill: none;
  stroke: var(--suave);
  stroke-width: 1;
  stroke-dasharray: 5 4;
}
.detalle__zona { position: relative; }
.detalle__zona[data-alerta] { cursor: copy; }
.mira {
  position: absolute;
  left: 0;
  right: 0;
  border-top: 1px dashed var(--acento);
  opacity: 0;
  pointer-events: none;
  transition: opacity var(--rapido) var(--suave-curva);
}
.mira--ve { opacity: 1; }
/* En medio: a los lados están las cifras del stop, el soporte y las alertas. */
.mira b {
  position: absolute;
  left: 50%;
  padding: 2px 8px;
  border-radius: var(--radio-chico);
  background: var(--acento);
  color: var(--fondo);
  font-size: 11.5px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  transform: translate(-50%, -50%);
}
.detalle__pista { margin: 8px 0 0; color: var(--suave); font-size: 12px; }
.detalle__raya { stroke-width: 1; stroke-dasharray: 2 4; }
.detalle__raya--alerta { stroke: var(--acento); }
.detalle__raya--stop { stroke: var(--aviso); }
/* La sugerida, más floja que la tuya: es una idea, no algo que hayas puesto. */
.detalle__raya--atr { stroke: var(--suave); stroke-dasharray: 6 4; opacity: 0.7; }
.detalle__velas { display: none; }
[data-vista="velas"] .detalle__velas { display: inline; }
[data-vista="velas"] .detalle__grafica path { display: none; }
.vela line { stroke-width: 1; }
.vela--sube line { stroke: var(--sube); }
.vela--sube rect { fill: var(--sube); }
.vela--baja line { stroke: var(--baja); }
.vela--baja rect { fill: var(--baja); }
/* Crecen desde su centro, una detrás de otra, de izquierda a derecha. */
.cambia-vista .vela {
  transform-box: fill-box;
  transform-origin: center;
  animation: vela 420ms var(--muelle) both;
  animation-delay: calc(var(--i) * 6ms);
}
@keyframes vela { from { transform: scaleY(0); opacity: 0; } }
.detalle__botones { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.detalle__media { fill: none; stroke-width: 1.5; stroke-linejoin: round; }
.detalle__media--7 { stroke: var(--media-corta); }
.detalle__media--30 { stroke: var(--media-larga); }
.detalle__medias {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  margin: 8px 0 0;
  color: var(--suave);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.media-de::before {
  content: "";
  display: inline-block;
  width: 16px;
  margin-right: 6px;
  border-top: 2px solid var(--media-corta);
  vertical-align: 4px;
}
.media-de--30::before { border-color: var(--media-larga); }
.media-de b { color: var(--texto); font-weight: 650; }
[data-medias="no"] .detalle__media, [data-medias="no"] .detalle__medias {
  display: none;
}
/* A la izquierda: a la derecha tapaba el precio de ahora. */
.raya {
  position: absolute;
  left: 0;
  margin-top: -2px;
  transform: translateY(-100%);
  padding: 1px 7px;
  border-radius: var(--radio-chico);
  background: var(--cristal);
  font-size: 11px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  cursor: help;
}
.raya--alerta { color: var(--acento); }
.raya--stop { color: var(--aviso); }
.raya--atr { color: var(--suave); }
/* Los niveles salen del precio, no de ti: más finos y sin el color de tus avisos. */
.detalle__raya--soporte, .detalle__raya--resistencia, .detalle__raya--pivote {
  stroke-dasharray: 1 3;
  opacity: 0.6;
}
.detalle__raya--soporte { stroke: var(--sube); }
.detalle__raya--resistencia { stroke: var(--baja); }
.detalle__raya--pivote { stroke: var(--suave); }
.raya--soporte, .raya--resistencia, .raya--pivote { font-weight: 600; opacity: 0.85; }
.raya--soporte { color: var(--sube); }
.raya--resistencia { color: var(--baja); }
.raya--pivote { color: var(--suave); }
.raya--debajo { margin-top: 2px; transform: none; }
.raya--derecha { left: auto; right: 0; }
.detalle__volumen {
  display: block;
  width: 100%;
  height: 32px;
  margin-top: 4px;
}
.detalle__vol { fill: var(--suave); fill-opacity: 0.35; }
.detalle__datos .num--aviso { color: var(--aviso); }
.detalle__rsi {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 4px 12px;
  margin-top: 8px;
}
.detalle__rsi svg { grid-column: 1 / -1; display: block; width: 100%; height: 40px; }
.detalle__rsi small { font-size: 11px; color: var(--suave); justify-self: end; }
.detalle__rsi .pastilla { justify-self: start; }
.rsi__zona { opacity: 0.5; }
.rsi__zona--caliente { fill: var(--aviso-fondo); }
.rsi__zona--fria { fill: var(--acento-fondo); }
.rsi__linea { fill: none; stroke: var(--texto); stroke-width: 1.5; opacity: 0.75; }
/* El doble de lo normal: algo ha pasado ese rato. */
.detalle__vol--fuerte { fill: var(--aviso); fill-opacity: 0.8; }
.mov {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  border: 2px solid var(--fondo);
  box-sizing: content-box;
  vertical-align: -2px;
}
.grafica__picos .mov { position: absolute; transform: translate(-50%, -50%); }
.repitiendo .grafica__picos .mov { opacity: 0; }
.detalle__zona .mov {
  position: absolute;
  transform: translate(-50%, -50%);
  cursor: help;
  animation: aparecer-mov 0.5s var(--muelle) backwards;
}
.mov--compra { background: var(--sube); }
.mov--venta { background: var(--baja); }
.detalle__marcas { margin: 6px 0 0; font-size: 12px; color: var(--suave); }
/* Nueve píxeles son poco para un dedo. */
.detalle__zona .mov::before { content: ""; position: absolute; inset: -10px; }
.detalle__marcas .mov:last-of-type { margin-left: 6px; }
@keyframes aparecer-mov { from { transform: translate(-50%, -50%) scale(0); } }
.detalle__datos {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 10px;
  margin: 14px 0 0;
}
.detalle__datos div {
  padding: 10px 12px;
  border-radius: var(--radio-medio);
  background: var(--neutro-fondo);
}
.detalle__datos dt { font-size: 12px; color: var(--suave); }
.detalle__datos dd {
  margin: 2px 0 0;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.detalle__datos small { font-size: 11px; color: var(--suave); }
.tipo { font-size: 0.8em; margin-right: 2px; }
.tipo--compra { color: var(--sube); }
.tipo--venta { color: var(--baja); }
.fecha__emoji { margin-right: 4px; }

@keyframes aparece {
  from { opacity: 0; transform: scale(0.96); }
}

.fila__nombre { display: flex; flex-direction: column; min-width: 0; }
.moneda { color: inherit; text-decoration: none; }
.moneda:hover { color: var(--acento); text-decoration: underline; }
.moneda:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.fila__nombre strong { font-weight: 650; }
.fila__nombre small, .num small {
  display: block;
  color: var(--suave);
  font-size: 12.5px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.fila__nombre small.proximo { font-variant-numeric: tabular-nums; }
.proximo span { white-space: nowrap; }

.flecha { color: var(--acento); }

/* Dónde está entre lo más bajo y lo más alto de las 24 h. */
.rango-dia {
  position: relative;
  display: block;
  height: 4px;
  margin: 7px 0 2px auto;
  max-width: 7em;
  border-radius: 99px;
  background: var(--linea-fila);
}
.rango-dia::before {
  content: "";
  position: absolute;
  inset: 0 auto 0 0;
  width: var(--donde);
  border-radius: inherit;
  background: var(--acento-fondo);
}
.rango-dia__punto {
  position: absolute;
  top: 50%;
  left: var(--donde);
  width: 9px;
  height: 9px;
  margin: -4.5px 0 0 -4.5px;
  border-radius: 50%;
  background: var(--suave);
  box-shadow: 0 0 0 2px var(--fondo);
  animation: rango-punto 600ms var(--muelle) both 350ms;
}
.rango-dia__punto--sube { background: var(--sube); }
.rango-dia__punto--baja { background: var(--baja); }
.recargado .rango-dia__punto { animation: none; }
@keyframes rango-punto {
  from { left: 50%; transform: scale(0); }
}

.num { text-align: right; font-weight: 600; white-space: nowrap; }
.num--sube, .num small.num--sube { color: var(--sube); }
.num--baja, .num small.num--baja { color: var(--baja); }
.num--neutro { color: var(--suave); }
.num--listo { color: var(--acento); }

/* Se sale un poco: en el borde, el punto y la línea quedarían cortados. */
.mini { width: 100%; height: 28px; overflow: visible; }
.mini path { fill: none; stroke-width: 1.75; stroke-linejoin: round; }
.mini--sube path { stroke: var(--sube); }
.mini--baja path { stroke: var(--baja); }
.mini--neutro path { stroke: var(--acento); }
.mini .mini__area { stroke: none; }
.mini--sube .mini__area { fill: url(#mini-sube); }
.mini--baja .mini__area { fill: url(#mini-baja); }
.mini--neutro .mini__area { fill: url(#mini-neutro); }
.mini .mini__punto { stroke-width: 6; stroke-linecap: round; }
.degradados { position: absolute; }
.mini--vacia path { stroke: var(--suave); stroke-dasharray: 3 4; opacity: 0.5; }
.mini .mini__medio {
  stroke: var(--suave);
  stroke-width: 1;
  stroke-dasharray: 2 3;
  opacity: 0.8;
}
/* Fuera del día va pegada al borde: más tenue, que no parezca que lo toca. */
.mini .mini__medio--arriba, .mini .mini__medio--abajo { opacity: 0.4; }

.peso { display: flex; flex-direction: column; gap: 4px; }
.peso small { color: var(--suave); font-size: 12px; text-align: right; }

.peso__barra {
  height: 6px;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
  overflow: hidden;
}

.peso__barra span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--acento), var(--mancha-2));
}

.vacio, .nota { margin: 0; color: var(--suave); }

.vacia { display: flex; align-items: center; gap: 24px; color: var(--suave); }
.vacia p { margin: 0 0 10px; }
.vacia__dibujo {
  width: 120px;
  flex: none;
  fill: none;
  stroke: var(--acento);
  stroke-width: 2.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.vacia__moneda {
  fill: var(--acento-fondo);
  animation: flotar 3.2s var(--suave-curva) infinite alternate;
}
.vacia__moneda--2 { animation-delay: -1.6s; }
@keyframes flotar { to { transform: translateY(-5px); } }
.vacia__pasos { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }
.vacia__pasos li {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 10px;
}
.vacia__pasos code {
  padding: 3px 9px;
  border-radius: 8px;
  background: var(--acento-fondo);
  color: var(--texto);
  font-size: 13px;
}
.vacia__pasos span { font-size: 13px; }

.esqueleto { position: relative; padding: 26px 0; }
.esqueleto svg { display: block; width: 100%; height: 200px; }
.esqueleto__linea {
  fill: none;
  stroke: var(--suave);
  stroke-width: 3;
  stroke-linecap: round;
  stroke-dasharray: 2 9;
  opacity: 0.45;
}
.esqueleto__area { fill: var(--suave); opacity: 0.07; }
/* Respira despacio, como algo que está cargando. Un brillo que cruzara se veía
   como un rectángulo gris en oscuro. */
.esqueleto svg { animation: respira 1.8s ease-in-out infinite alternate; }
@keyframes respira { from { opacity: 0.45; } }
.esqueleto__texto {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  padding: 0 24px;
  text-align: center;
}
.nota { margin-top: 10px; font-size: 13px; }
.comisiones b { color: var(--texto); font-variant-numeric: tabular-nums; }

code {
  font-size: 0.92em;
  padding: 1px 6px;
  border-radius: 6px;
  background: var(--neutro-fondo);
}

/* El confeti del récord y de la meta: cae una vez y se borra solo. */
.confeti {
  position: fixed;
  z-index: 30;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}
.confeti span {
  position: absolute;
  top: -12px;
  left: var(--x);
  width: 8px;
  height: 12px;
  border-radius: 2px;
  background: var(--c);
  opacity: 0;
  animation: caer var(--dura) var(--suave-curva) var(--espera) forwards;
}
.confeti span:nth-child(3n) { width: 6px; height: 6px; border-radius: 50%; }
@keyframes caer {
  0% { opacity: 1; transform: translate(0, 0) rotate(0); }
  85% { opacity: 1; }
  100% {
    opacity: 0;
    transform: translate(var(--deriva), 105vh) rotate(var(--giro));
  }
}

/* La nieve de Navidad. Por delante y no por detrás: con las tarjetas de cristal
   encima, el navegador recalcularía el desenfoque en cada fotograma. */
.nieve {
  --copo: #8fa3d9;
  position: fixed;
  z-index: 1;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}
.nieve span {
  position: absolute;
  top: -12px;
  left: var(--x);
  width: var(--mide);
  height: var(--mide);
  border-radius: 50%;
  background: var(--copo);
  opacity: 0.5;
  animation: nevar var(--dura) linear var(--espera) infinite;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) .nieve { --copo: #fff; }
}
:root[data-tema="oscuro"] .nieve { --copo: #fff; }
:root[data-nieve="no"] .nieve { display: none; }
@keyframes nevar {
  to { transform: translate(var(--deriva), calc(100vh + 24px)); }
}

/* Fuegos de Nochevieja: cada traca sube, revienta en chispas y cae un poco. Todo
   en el mismo ciclo, así cada una espera su turno sin JavaScript. */
.fuegos {
  --chispa-oro: #f2b630;
  position: fixed;
  z-index: 1;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}
.fuegos i {
  position: absolute;
  left: var(--x);
  top: var(--y);
  animation: caer var(--dura) var(--suave-curva) var(--espera) infinite;
}
.fuegos i::before {
  content: "";
  position: absolute;
  left: -1px;
  width: 2px;
  height: 30px;
  border-radius: 2px;
  background: linear-gradient(transparent, var(--chispa));
  opacity: 0;
  animation: subir var(--dura) var(--suave-curva) var(--espera) infinite;
}
.fuegos b {
  position: absolute;
  top: -2px;
  left: -2px;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--chispa);
  box-shadow: 0 0 6px 1px var(--chispa);
  opacity: 0;
  animation: estallar var(--dura) var(--suave-curva) var(--espera) infinite;
}
:root[data-nieve="no"] .fuegos { display: none; }
@keyframes subir {
  0% { opacity: 0; transform: translateY(45vh); }
  2% { opacity: 0.9; }
  10% { opacity: 0.9; transform: translateY(0); }
  12%, 100% { opacity: 0; transform: translateY(0); }
}
@keyframes estallar {
  0%, 10% { opacity: 0; transform: rotate(var(--ang)) translateX(0) scale(0.6); }
  12% { opacity: 1; }
  34% { opacity: 0.9; transform: rotate(var(--ang)) translateX(var(--radio)) scale(1); }
  50%, 100% {
    opacity: 0;
    transform: rotate(var(--ang)) translateX(calc(var(--radio) * 1.12)) scale(0.3);
  }
}
@keyframes caer {
  0%, 12% { transform: translateY(0); }
  50%, 100% { transform: translateY(22px); }
}

/* Escondido hasta que llegas con el tabulador: es lo primero de la página. */
.saltar {
  position: fixed;
  z-index: 20;
  top: 10px;
  left: 10px;
  padding: 8px 14px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  /* Casi opaco: va encima de la cinta y con el cristal se leían las dos. */
  background: color-mix(in srgb, var(--fondo) 88%, transparent);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter: blur(20px) saturate(180%);
  box-shadow: var(--sombra);
  color: var(--texto);
  font-weight: 600;
  text-decoration: none;
  transform: translateY(calc(-100% - 20px));
  transition: transform var(--rapido) var(--suave-curva);
}
.saltar:focus {
  transform: none;
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
.tarjeta[tabindex="-1"]:focus { outline: none; }
.tarjeta[tabindex="-1"]:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 4px;
}

/* La onda al tocar un botón en el móvil. Por debajo del texto y del emoji: con
   isolation, el -1 se queda dentro del botón y no se va detrás de la tarjeta. */
.con-onda { position: relative; overflow: hidden; isolation: isolate; }
.onda {
  position: absolute;
  z-index: -1;
  border-radius: 50%;
  background: currentColor;
  opacity: 0;
  pointer-events: none;
  /* Crece frenando y se apaga a ritmo: con la misma curva, se iba antes de verse. */
  animation: onda-crece var(--lento) var(--suave-curva),
    onda-apaga var(--lento) linear;
}
@keyframes onda-crece {
  from { transform: scale(0.1); }
  to { transform: scale(1); }
}
@keyframes onda-apaga {
  from { opacity: 0.3; }
  to { opacity: 0; }
}

/* Cuando cambia una cifra al refrescar. */
.latido { animation: latido 900ms var(--muelle); }

/* La fila entera se tiñe un momento del color hacia el que se ha movido. Con
   .recargado delante, que es cuando se refresca. */
.destello--sube, .destello--baja { position: relative; isolation: isolate; }
/* Por fuera de la fila, como la alerta más cerca: pegado al texto quedaba mal. */
.recargado .fila.destello--sube::before, .recargado .fila.destello--baja::before {
  content: "";
  position: absolute;
  z-index: -1;
  inset: 0 -12px;
  border-radius: 14px;
  background: var(--sube-fondo);
  box-shadow: inset 3px 0 var(--sube);
  opacity: 0;
  pointer-events: none;
  animation: destello 1600ms var(--suave-curva);
}
.recargado .fila.destello--baja::before {
  background: var(--baja-fondo);
  box-shadow: inset 3px 0 var(--baja);
}
@keyframes destello { from { opacity: 1; } }
/* Encima de las demás mientras se mueve: si no, se esconde detrás de la de abajo. */
.deslizando {
  position: relative;
  z-index: 1;
  transition: transform 520ms var(--muelle);
}

@keyframes latido {
  30% { transform: scale(1.06); color: var(--acento); }
}

.pie {
  max-width: 1080px;
  margin: 0 auto;
  padding: 18px 16px 32px;
  text-align: center;
  font-size: 12.5px;
  color: var(--suave);
}

.pie a { color: inherit; text-underline-offset: 3px; }
.cuenta {
  width: fit-content;
  margin: 0 auto 14px;
  padding: 8px 16px;
  border-radius: var(--radio-chico);
  background: var(--cristal);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  box-shadow: var(--sombra);
  font-size: 14px;
  color: var(--texto);
}
.cuenta__reloj {
  display: inline-block;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.02em;
}
.cuenta--ya { font-weight: 700; animation: latido 1.2s var(--muelle) 3; }
.colores, .letra, .quitar-nieve, .plegar-todas, .imprimir, .llevar-ajustes,
.taparse-solo {
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-decoration: underline dotted;
  text-underline-offset: 3px;
  cursor: pointer;
}
.de-siempre button {
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-decoration: underline dotted;
  text-underline-offset: 3px;
  cursor: pointer;
}
.de-siempre button:hover { color: var(--acento); }
.colores[aria-pressed="true"], .letra[aria-pressed="true"],
.quitar-nieve[aria-pressed="true"] {
  color: var(--acento);
  text-decoration-style: solid;
}
.paletas { display: flex; justify-content: center; gap: 2px; margin-top: 10px; }
/* El botón es más grande que la bolita, para acertar con el dedo. */
.paletas button {
  width: 32px;
  height: 32px;
  padding: 8px;
  border: 0;
  border-radius: 50%;
  background: none;
  cursor: pointer;
}
.paletas button::before {
  content: "";
  display: block;
  height: 100%;
  border-radius: 50%;
  background: var(--muestra);
  box-shadow: 0 0 0 2px var(--fondo), 0 0 0 3px var(--linea-fila);
  forced-color-adjust: none;
  transition: transform var(--rapido) var(--muelle);
}
.paletas button:hover::before { transform: scale(1.15); }
.paletas button[aria-pressed="true"]::before {
  box-shadow: 0 0 0 2px var(--fondo), 0 0 0 4px var(--texto);
}
.paletas button:focus-visible { outline: 2px solid var(--acento); }
.pie__desde { margin: 0 0 6px; font-variant-numeric: tabular-nums; }
.pie__desde b { color: var(--texto); }
.descargar {
  padding: 4px 11px;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
  color: var(--suave);
  font-size: 12.5px;
  font-weight: 600;
  text-decoration: none;
  transition: color 160ms, background 160ms;
}
.descargar:hover { color: var(--acento); background: var(--acento-fondo); }
.descargar:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.ver-atajos {
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.ver-atajos:hover { color: var(--acento); }
kbd {
  display: inline-block;
  min-width: 1.6em;
  padding: 1px 6px;
  border-radius: 6px;
  border: 1px solid var(--borde);
  border-bottom-width: 2px;
  background: var(--neutro-fondo);
  font-family: inherit;
  font-size: 0.92em;
  font-weight: 600;
  line-height: 1.4;
  text-align: center;
}
.atajos {
  width: min(360px, calc(100% - 32px));
  padding: 22px 24px;
  border: 1px solid var(--borde);
  border-radius: var(--radio);
  background: var(--cristal);
  color: var(--texto);
  box-shadow: var(--sombra);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter: blur(20px) saturate(180%);
}
.atajos[open] { animation: aparece 260ms var(--muelle); }
/* Se enfoca sola al abrirse y no tiene nada que pulsar: el anillo sobra. */
.atajos:focus { outline: none; }
.atajos::backdrop { background: rgba(10, 8, 20, 0.35); }
.atajos h2 { margin: 0 0 14px; }
.atajos dl {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 10px 14px;
  align-items: center;
  margin: 0;
}
.atajos dd { margin: 0; color: var(--suave); }
.atajos dt { text-align: right; }

/* Las historias van siempre de noche, en el claro también: son para verlas a
   pantalla completa, como las del móvil. El color, del acento de la paleta. */
.historias {
  --dura: 5s;
  --historia-texto: #f6f3ff;
  --historia-suave: rgba(246, 243, 255, 0.72);
  position: fixed;
  inset: 0;
  width: 100vw;
  max-width: 100vw;
  height: 100dvh;
  max-height: 100dvh;
  margin: 0;
  padding: 0;
  overflow: hidden;
  border: 0;
  color: var(--historia-texto);
  background:
    radial-gradient(60% 45% at 15% 10%,
      color-mix(in srgb, var(--acento) 75%, transparent), transparent 70%),
    radial-gradient(55% 40% at 90% 85%,
      color-mix(in srgb, var(--acento) 45%, #ff7a59 30%), transparent 70%),
    #0d0a1c;
  user-select: none;
  -webkit-user-select: none;
  touch-action: manipulation;
}
.historias::backdrop { background: rgba(5, 3, 12, 0.7); }
.historias:focus { outline: none; }
/* En el ordenador, del tamaño de un móvil de pie. */
@media (min-width: 640px) {
  .historias {
    --alto: min(86dvh, 780px);
    width: calc(var(--alto) * 9 / 16);
    height: var(--alto);
    margin: auto;
    border-radius: 28px;
    box-shadow: 0 30px 90px -20px rgba(0, 0, 0, 0.7);
  }
}
.historias::after {
  content: "";
  position: absolute;
  inset: 0;
  background-image: url("__GRANO__");
  opacity: 0.06;
  pointer-events: none;
}
.historias__barras {
  position: absolute;
  z-index: 2;
  top: calc(12px + env(safe-area-inset-top));
  left: 14px;
  right: 14px;
  display: flex;
  gap: 4px;
}
.historias__barras span {
  flex: 1;
  height: 3px;
  overflow: hidden;
  border-radius: var(--radio-chico);
  background: rgba(255, 255, 255, 0.28);
}
.historias__barras i { display: block; width: 0; height: 100%; background: #fff; }
.historias__barras .hecha i { width: 100%; }
.historias__barras .actual i { animation: llenar var(--dura) linear forwards; }
.historias--parada .historias__barras .actual i { animation-play-state: paused; }
@keyframes llenar { to { width: 100%; } }
.historias__cerrar {
  position: absolute;
  z-index: 2;
  top: calc(24px + env(safe-area-inset-top));
  right: 10px;
  width: 40px;
  height: 40px;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--historia-texto);
  font-size: 18px;
  cursor: pointer;
}
.historia {
  position: absolute;
  inset: 0;
  display: none;
  flex-direction: column;
  justify-content: center;
  gap: 10px;
  padding: 80px 28px 60px;
  text-align: center;
}
.historia.actual { display: flex; animation: historia 600ms var(--suave-curva) both; }
@keyframes historia {
  from { opacity: 0; transform: scale(0.96) translateY(14px); filter: blur(6px); }
}
.historia p { margin: 0; }
.historia__antes {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--historia-suave);
}
.historia__enorme {
  font-size: clamp(56px, 17vw, 96px);
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums;
}
.historia.actual .historia__enorme {
  animation: historia-cifra 900ms var(--muelle) both 150ms;
}
@keyframes historia-cifra { from { opacity: 0; transform: scale(0.7); } }
.historia__grande { font-size: clamp(30px, 9vw, 44px); font-weight: 800; }
.historia__pie { font-size: 16px; color: var(--historia-suave); }
.historia__pie b { color: var(--historia-texto); }
/* Sobre el fondo de noche, el verde y el rojo de día no se leen. */
.historias .num--sube { color: #4ee3a8; }
.historias .num--baja { color: #ff7d90; }
.historias .num--neutro { color: var(--historia-suave); }
:root[data-colores="daltonico"] .historias .num--sube { color: #5fa8ff; }
:root[data-colores="daltonico"] .historias .num--baja { color: #ffa24d; }
.historia--portada .historia__enorme { font-size: clamp(80px, 26vw, 140px); }
.historia__cuentas { display: flex; justify-content: center; gap: 36px; }
.historia__cuentas p { display: flex; flex-direction: column; gap: 6px; }
.historia__cuentas span { color: var(--historia-suave); }
.historia .anual__meses { --suave: var(--historia-suave); margin: 18px 0 8px; }
.historia .anual__caja { height: 160px; }
.historia .anual__caja::before { background: rgba(255, 255, 255, 0.3); }
.historia .anual__barra--sube { background: #4ee3a8; }
.historia .anual__barra--baja { background: #ff7d90; }
.historia__botones {
  display: flex;
  justify-content: center;
  gap: 10px;
  margin-top: 18px !important;
}
.historias .descargar {
  color: var(--historia-texto);
  background: rgba(255, 255, 255, 0.14);
  border-color: rgba(255, 255, 255, 0.25);
}
.historias__ayuda {
  position: absolute;
  bottom: calc(14px + env(safe-area-inset-bottom));
  left: 0;
  right: 0;
  margin: 0;
  font-size: 12px;
  text-align: center;
  color: var(--historia-suave);
}
@media (hover: none) { .historias__ayuda { display: none; } }
.elige { max-height: min(640px, calc(100dvh - 40px)); flex-direction: column; }
.elige[open] { display: flex; }
.elige__lista {
  margin: 0 -10px;
  padding: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  list-style: none;
}
.elige__lista li { display: flex; align-items: center; gap: 4px; }
.elige__ancho {
  flex: none;
  order: -1;
  width: 32px;
  height: 32px;
  border: 0;
  border-radius: var(--radio-medio);
  background: none;
  color: var(--suave);
  font: inherit;
  cursor: pointer;
}
.elige__ancho:hover { background: var(--neutro-fondo); }
.elige__ancho[aria-pressed="true"] {
  background: color-mix(in srgb, var(--acento) 18%, transparent);
  color: var(--acento);
}
/* En el móvil todas ocupan lo mismo, y no sale. */
@media (max-width: 760px) { .elige__ancho { display: none; } }
@media (min-width: 761px) {
  .elige__lista li:not(:has(.elige__ancho)) { padding-left: 36px; }
}
.elige__lista label {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 8px 10px;
  border-radius: var(--radio-medio);
  cursor: pointer;
}
.elige__lista label:hover { background: var(--neutro-fondo); }
/* Un interruptor: aquí se enciende y se apaga, no se marca una lista. */
.elige__lista input {
  flex: none;
  position: relative;
  width: 38px;
  height: 22px;
  margin: 0;
  border-radius: var(--radio-chico);
  background: var(--suave);
  opacity: 0.45;
  appearance: none;
  -webkit-appearance: none;
  cursor: pointer;
  transition: background var(--rapido), opacity var(--rapido);
}
.elige__lista input::before {
  content: "";
  position: absolute;
  top: 3px;
  left: 3px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #fff;
  transition: transform 260ms var(--muelle);
}
.elige__lista input:checked { background: var(--acento); opacity: 1; }
.elige__lista input:checked::before { transform: translateX(16px); }
.elige__lista input:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
.elige__pie {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin: 16px 0 0;
}
.elige__pie button { border: 0; color: inherit; font: inherit; cursor: pointer; }
.elige__pie button:disabled { opacity: 0.4; cursor: default; }

.llevar { width: min(440px, calc(100% - 32px)); }
.llevar > p:not(.elige__pie) { margin: 0 0 14px; color: var(--suave); }
.llevar label { display: block; font-size: 13px; font-weight: 600; }
.llevar textarea {
  box-sizing: border-box;
  width: 100%;
  margin: 6px 0 8px;
  padding: 9px 12px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-medio);
  background: var(--neutro-fondo);
  color: var(--texto);
  /* Con menos de 16, Safari acerca la página al tocarlo. */
  font: 16px/1.35 ui-monospace, Menlo, Consolas, monospace;
  word-break: break-all;
  resize: none;
}
.llevar textarea:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 1px;
}
.llevar button { border: 0; font-family: inherit; cursor: pointer; }
.llevar .llevar__copiar { margin-bottom: 18px; }
.llevar .llevar__dice { min-height: 1.4em; margin: 4px 0 0; font-weight: 600; }
.llevar .llevar__poner { background: var(--acento); color: var(--fondo); }

.ver-todos { margin: 12px 0 0; text-align: center; }
.ver-todos button, .todos__cerrar { border: 0; font-family: inherit; cursor: pointer; }
.todos {
  width: min(600px, calc(100% - 24px));
  height: min(760px, calc(100dvh - 40px));
  flex-direction: column;
}
.todos[open] { display: flex; }
.todos__cabeza {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 0 0 14px;
}
.todos__cabeza strong { font-size: 17px; }
.todos__dentro { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.todos__filtros { display: flex; flex-wrap: wrap; gap: 8px; }
/* A 16 px, como el buscador: con menos, el iPhone hace zoom. */
.todos__filtros select, .todos__filtros input {
  flex: 1 1 120px;
  min-width: 0;
  padding: 7px 12px;
  border: 1px solid var(--linea-fila);
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
  color: var(--texto);
  font: inherit;
  font-size: 16px;
}
.todos__filtros option { background: var(--fondo); color: var(--texto); }
.todos__filtros :focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 1px;
}
.todos__cuenta {
  margin: 12px 0 4px;
  color: var(--suave);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.todos__lista {
  flex: 1;
  min-height: 0;
  margin: 0 -10px;
  padding: 0 10px;
  overflow-y: auto;
  overscroll-behavior: contain;
}
.todos__lista:focus-visible { outline: 2px solid var(--acento); }
/* Cientos de filas rebotando a la vez marean. */
.todos .fila { animation: none; }
.tipo--recompensa { color: var(--acento); }
.tipo--traspaso { color: var(--suave); }

/* En el móvil no hay teclado: el enlace no llevaría a nada útil. */
@media (hover: none) {
  .pie__atajos { display: none; }
}
.pie a:hover { color: var(--acento); }

.cal__intro { margin: -6px 0 14px; }
.cal__scroll { overflow-x: auto; padding-bottom: 4px; }
.cal__scroll, .cal__pie { --casilla: 13px; }
.cal {
  display: grid;
  grid-template-columns: auto max-content;
  grid-template-rows: auto auto;
  gap: 4px 6px;
  width: max-content;
}
.cal__meses {
  grid-column: 2;
  display: grid;
  grid-template-columns: repeat(var(--semanas), var(--casilla));
  column-gap: 3px;
  font-size: 11px;
  color: var(--suave);
}
.cal__meses span { white-space: nowrap; }
.meses {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-top: 14px;
}
.meses__titulo { flex: none; color: var(--suave); font-size: 12px; }
.meses ul {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.meses li {
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  cursor: help;
  animation: aparece 450ms var(--muelle) both;
}
.meses li span { margin-right: 5px; font-weight: 500; opacity: 0.75; }
.cal__semana {
  grid-row: 2;
  display: grid;
  grid-template-rows: repeat(7, var(--casilla));
  row-gap: 3px;
  font-size: 10px;
  line-height: var(--casilla);
  color: var(--suave);
}
.cal__rejilla {
  grid-row: 2;
  grid-column: 2;
  display: grid;
  grid-template-rows: repeat(7, var(--casilla));
  grid-auto-flow: column;
  grid-auto-columns: var(--casilla);
  gap: 3px;
}
.cal__dia {
  display: inline-block;
  width: var(--casilla);
  height: var(--casilla);
  border-radius: 3px;
  background: var(--neutro-fondo);
}
.cal__dia--futuro { background: none; }
.cal__dia--vacia { background: var(--linea-fila); }
.cal__dia--igual { background: color-mix(in srgb, var(--suave) 35%, transparent); }
.cal__dia--sube-1 { background: color-mix(in srgb, var(--sube) 25%, transparent); }
.cal__dia--sube-2 { background: color-mix(in srgb, var(--sube) 50%, transparent); }
.cal__dia--sube-3 { background: color-mix(in srgb, var(--sube) 75%, transparent); }
.cal__dia--sube-4 { background: var(--sube); }
.cal__dia--baja-1 { background: color-mix(in srgb, var(--baja) 25%, transparent); }
.cal__dia--baja-2 { background: color-mix(in srgb, var(--baja) 50%, transparent); }
.cal__dia--baja-3 { background: color-mix(in srgb, var(--baja) 75%, transparent); }
.cal__dia--baja-4 { background: var(--baja); }
/* Los días que apuntaste algo. Con el borde se ve sobre cualquier color. */
.cal__dia--con { position: relative; }
.cal__dia--con::after {
  content: "";
  position: absolute;
  inset: 0;
  width: 5px;
  height: 5px;
  margin: auto;
  border-radius: 50%;
  background: var(--texto);
  box-shadow: 0 0 0 1.5px var(--fondo);
}
.cal__dia--hoy { outline: 2px solid var(--texto); outline-offset: 1px; }

/* El histograma de los días: cada barra crece desde abajo hasta su --alto. */
.histo {
  display: flex;
  align-items: flex-end;
  gap: 4px;
  height: 150px;
  margin: 14px 0 6px;
  padding: 18px 0 0;
  list-style: none;
}
.histo__barra {
  flex: 1 1 0;
  min-width: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  align-items: center;
  gap: 4px;
  position: relative;
}
.histo__columna {
  width: 100%;
  /* Una raya mínima: sin ella, una barra de cero días ni se ve que existe. */
  height: max(3px, calc(var(--alto) * (100% - 20px)));
  border-radius: 6px 6px 3px 3px;
  background: color-mix(in srgb, var(--color) var(--f), var(--neutro-fondo));
  transform-origin: bottom;
  animation: histo var(--lento) var(--muelle) both;
  animation-delay: calc(var(--i, 0) * 30ms + 200ms);
}
.histo__barra--sube { --color: var(--sube); }
.histo__barra--baja { --color: var(--baja); }
.histo__barra small {
  font-size: 10.5px;
  color: var(--suave);
  font-variant-numeric: tabular-nums;
}
.histo__barra--hoy .histo__columna {
  box-shadow: 0 0 0 2px var(--fondo), 0 0 0 4px var(--acento);
}
.histo__barra--hoy .histo__columna { position: relative; }
/* Pegada a su columna: arriba del todo quedaba lejos si la barra es baja. */
.histo__barra--hoy .histo__columna::before {
  content: "hoy";
  position: absolute;
  bottom: calc(100% + 6px);
  left: 50%;
  transform: translateX(-50%);
  padding: 0 7px;
  border-radius: var(--radio-chico);
  background: var(--acento);
  color: #fff;
  font-size: 10.5px;
  font-weight: 600;
}
.histo__barra--hoy small { color: var(--acento); font-weight: 700; }
.histo__hoy { margin: 0; font-size: 15px; }
.recargado .histo__columna { animation: none; }
@keyframes histo { from { transform: scaleY(0); } }

/* Lo comprado sube y lo vendido cuelga, con la misma escala a los dos lados. */
.metes {
  display: flex;
  gap: 6px;
  height: 210px;
  margin: 16px 0 10px;
  /* El hueco de las cifras va fuera de las barras: dentro, encogería más las de
     abajo y la misma cifra saldría más corta vendida que comprada. */
  padding: 18px 0 0;
  list-style: none;
  font-variant-numeric: tabular-nums;
}
.metes__mes {
  flex: 1 1 0;
  min-width: 0;
  display: grid;
  grid-template-rows: minmax(0, var(--arriba)) minmax(0, var(--abajo)) 18px auto;
  text-align: center;
}
.metes__arriba, .metes__abajo {
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.metes__arriba {
  justify-content: flex-end;
  box-shadow: 0 1px var(--linea-fila);
}
.metes__arriba span:not(.dinero), .metes__abajo span:not(.dinero) {
  flex: none;
  min-height: 3px;
  animation: histo var(--lento) var(--muelle) both;
  animation-delay: calc(var(--i) * 30ms + 200ms);
}
.metes__arriba span:not(.dinero) {
  border-radius: 6px 6px 0 0;
  background: color-mix(in srgb, var(--acento) 65%, transparent);
  transform-origin: bottom;
}
.metes__abajo span:not(.dinero) {
  border-radius: 0 0 6px 6px;
  background: color-mix(in srgb, var(--aviso) 70%, transparent);
  transform-origin: top;
}
.metes__mes--este .metes__arriba span:not(.dinero) { background: var(--acento); }
.metes b { font-size: 11px; line-height: 18px; font-weight: 650; white-space: nowrap; }
.metes small { grid-row: 4; padding-top: 4px; font-size: 11px; color: var(--suave); }
.metes i { font-style: normal; }
.metes__mes--este small { color: var(--acento); font-weight: 700; }
/* Aquí el color dice si sube o baja; el de hoy se nota por el tono entero. */
.metes--semana .metes__arriba span {
  background: color-mix(in srgb, var(--sube) 60%, transparent);
}
.metes--semana .metes__abajo span {
  background: color-mix(in srgb, var(--baja) 60%, transparent);
}
.metes--semana .metes__mes--este .metes__arriba span { background: var(--sube); }
.metes--semana .metes__mes--este .metes__abajo span { background: var(--baja); }
.recargado .metes span { animation: none; }

.juntado {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 14px;
  margin: 16px 0 10px;
  padding: 0;
  list-style: none;
}
.junta {
  padding: 12px 14px;
  border-radius: var(--radio-medio);
  background: var(--neutro-fondo);
}
.junta__cabeza {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin: 0 0 10px;
  font-variant-numeric: tabular-nums;
}
.junta svg { display: block; width: 100%; height: 56px; overflow: visible; }
.junta__area { fill: color-mix(in srgb, var(--acento) 16%, transparent); }
.junta__linea { fill: none; stroke: var(--acento); stroke-width: 2; }
.junta__mes { display: block; margin-top: 8px; color: var(--suave); font-size: 12px; }
.junta__mes.sube { color: var(--sube); }
.junta__mes.baja { color: var(--baja); }

/* La página de cuando algo falla: una tarjeta sola en medio. */
.error {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 20px;
  box-sizing: border-box;
}
.error .tarjeta { max-width: 420px; text-align: center; }
.error h1 { margin: 8px 0; font-size: 22px; }
.error p { margin: 0 0 12px; line-height: 1.5; }
.error .error__icono { margin: 0; font-size: 44px; line-height: 1.2; }
.error a { color: var(--acento); font-weight: 600; }

.cascada__dice { margin: 0; font-size: 15px; }
.cascada {
  display: flex;
  gap: 8px;
  margin: 16px 0 4px;
  padding: 0;
  list-style: none;
}
.cascada__paso {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  text-align: center;
}
.cascada__paso--total { --color: var(--acento); }
.cascada__paso--sube { --color: var(--sube); }
.cascada__paso--baja { --color: var(--baja); }
.cascada__paso--neutro { --color: var(--suave); }
.cascada__carril {
  position: relative;
  width: 100%;
  height: 160px;
  margin-bottom: 6px;
}
/* Lo que valía al principio, de lado a lado: cada escalón se lee contra ella. */
.cascada__carril::before {
  content: "";
  position: absolute;
  left: -4px;
  right: -4px;
  bottom: calc(var(--base) * 100%);
  border-top: 1px dashed var(--linea-fila);
}
.cascada__barra {
  position: absolute;
  left: 12%;
  right: 12%;
  bottom: calc(var(--abajo) * 100%);
  /* Una raya como poco: si no, una que casi no se ha movido no se ve. */
  height: max(3px, calc(var(--alto) * 100%));
  border-radius: 6px;
  background: linear-gradient(
    180deg,
    var(--color),
    color-mix(in srgb, var(--color) 70%, transparent)
  );
  transform-origin: bottom;
  animation: histo var(--lento) var(--muelle) both;
  animation-delay: calc(var(--i) * 70ms + 200ms);
}
.cascada__paso--total .cascada__barra { opacity: 0.85; }
.cascada__paso b { font-size: 12.5px; }
.cascada__paso small {
  font-size: 11px;
  color: var(--suave);
  font-variant-numeric: tabular-nums;
}
.cascada__paso small.num--sube { color: var(--sube); }
.cascada__paso small.num--baja { color: var(--baja); }
.recargado .cascada__barra { animation: none; }
@media (max-width: 560px) {
  .cascada { gap: 3px; }
  .cascada__carril { height: 130px; }
  .cascada__paso b { font-size: 11px; }
  .cascada__paso small { font-size: 9.5px; }
}

/* Media cuadrícula de correlaciones: en la diagonal, el nombre de cada una. */
.corr {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 18px 28px;
  --base: color-mix(in srgb, var(--cristal) 70%, var(--fondo));
}
.corr__rejilla {
  display: grid;
  grid-template-columns: repeat(var(--n), 52px);
  grid-auto-rows: 40px;
  gap: 4px;
}
.corr__c, .corr__nombre, .corr__vacia {
  display: grid;
  place-items: center;
  border-radius: 9px;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.corr__c {
  background: color-mix(in srgb, var(--corr) var(--f), var(--base));
  box-shadow: inset 0 0 0 1px var(--linea-fila);
  transition: transform var(--rapido) var(--muelle);
  animation: pieza var(--lento) var(--muelle) both 200ms;
}
.corr__c:hover { transform: scale(1.12); }
.recargado .corr__c { animation: none; }
/* Los colores de /correlacion todas: naranja juntas, azul al revés. */
.corr__c--junta { --corr: var(--reparto-2); }
.corr__c--reves { --corr: var(--reparto-1); }
.corr__c--fuerte { color: #fff; font-weight: 600; }
.corr__c--sin { background: var(--linea-fila); }
.corr__nombre { font-weight: 700; color: var(--suave); font-size: 11px; }
.corr__lado { flex: 1 1 240px; min-width: 0; }
.corr__lado p { margin: 0 0 8px; }
.corr__media { font-size: 13px; color: var(--suave); }
.corr__media b {
  font-size: 24px;
  color: var(--texto);
  font-variant-numeric: tabular-nums;
}
.corr__parejas { margin: 0 0 12px; padding-left: 18px; font-size: 13.5px; }
.corr__escala {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--suave);
}
.corr__escala .corr__c {
  width: 18px;
  height: 14px;
  border-radius: 4px;
  animation: none;
}
.corr__escala span:first-child { margin-right: 4px; }
.corr__escala span:last-child { margin-left: 4px; }

/* El mosaico: las piezas van en % de la caja, que sale hecho de panel.py. */
.mosaico {
  position: relative;
  aspect-ratio: 2 / 1;
  margin-top: 4px;
  --base: color-mix(in srgb, var(--cristal) 70%, var(--fondo));
}
.pieza {
  position: absolute;
  left: var(--x);
  top: var(--y);
  width: var(--w);
  height: var(--h);
  /* El borde transparente hace de hueco entre piezas sin descuadrar el %. */
  border: 2px solid transparent;
  background-clip: padding-box;
  border-radius: 12px;
  background-color: var(--base);
  color: var(--texto);
  font: inherit;
  padding: 0;
  overflow: hidden;
  /* Cada pieza mira su tamaño de verdad: con el % de peso no basta, en el móvil
     una del 3 % puede quedar en una tira. */
  container-type: size;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35);
  transition: transform var(--rapido) var(--suave-curva),
    filter var(--rapido) var(--suave-curva),
    background-color var(--lento) var(--suave-curva);
  animation: pieza var(--lento) var(--muelle) both;
  animation-delay: calc(var(--i) * 45ms + 150ms);
}
button.pieza { cursor: pointer; }
button.pieza:hover { transform: scale(1.025); filter: brightness(1.06); z-index: 1; }
button.pieza:focus-visible { outline: 2px solid var(--acento); outline-offset: -2px; }
.recargado .pieza { animation: none; }
@keyframes pieza { from { opacity: 0; transform: scale(0.85); } }

.riesgo {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 12px;
}
/* Con seis, de tres en tres: si no, en el ordenador salían cinco y una suelta. */
.riesgo:has(> :nth-child(6)) {
  grid-template-columns: repeat(auto-fit, minmax(max(190px, 30%), 1fr));
}
.riesgo__ficha {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px 16px;
  border-radius: var(--radio-medio);
  background: var(--neutro-fondo);
  animation: pieza var(--lento) var(--muelle) both;
}
.riesgo__ficha:nth-child(2) { animation-delay: 60ms; }
.riesgo__ficha:nth-child(3) { animation-delay: 120ms; }
.riesgo__ficha:nth-child(4) { animation-delay: 180ms; }
.riesgo__ficha:nth-child(n + 5) { animation-delay: 240ms; }
.riesgo__ficha > span:first-child {
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--suave);
}
.riesgo__cifra {
  font-size: 26px;
  font-weight: 750;
  font-variant-numeric: tabular-nums;
}
.riesgo__ficha--peso .riesgo__cifra { font-size: 20px; }
.riesgo__cifra--sube { color: var(--sube); }
.riesgo__cifra--baja { color: var(--baja); }
.riesgo__ficha small { font-size: 12.5px; color: var(--suave); }
.riesgo__barra {
  height: 6px;
  border-radius: var(--radio-chico);
  background: var(--linea-fila);
  overflow: hidden;
}
.riesgo__barra span {
  display: block;
  height: 100%;
  width: calc(var(--peso) * 1%);
  border-radius: inherit;
  background: var(--acento);
  transform-origin: left;
  animation: crece var(--lento) var(--suave-curva) both 200ms;
}
.recargado .riesgo__ficha, .recargado .riesgo__barra span { animation: none; }

.abanico svg { display: block; width: 100%; height: 180px; overflow: visible; }
.abanico__antes {
  fill: none;
  stroke: var(--acento);
  stroke-width: 2.5;
  stroke-linejoin: round;
  stroke-linecap: round;
}
.abanico__hoy { stroke: var(--borde); stroke-width: 1; }
.abanico__igual { stroke: var(--suave); stroke-width: 1; stroke-dasharray: 3 4; }
.abanico__casi { fill: var(--acento); fill-opacity: 0.12; }
.abanico__probable { fill: var(--acento); fill-opacity: 0.26; }
/* Se abre desde hoy hacia la derecha, como lo que va a venir. */
.abanico__cono {
  transform-box: fill-box;
  transform-origin: left center;
  animation: crece var(--lento) var(--suave-curva) both 150ms;
}
.recargado .abanico__cono { animation: none; }
.abanico .grafica__fechas span:nth-child(2) { font-weight: 600; }
.abanico__dice {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 22px;
  margin: 14px 0 0;
  padding: 0;
  list-style: none;
}
.abanico__dice li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  font-size: 14px;
}
.abanico__dice span { white-space: nowrap; }
.abanico__dice li::before {
  content: "";
  width: 12px;
  height: 12px;
  border-radius: 3px;
  background: var(--acento);
}
.abanico__dice--probable::before { opacity: 0.5; }
.abanico__dice--casi::before { opacity: 0.22; }
.abanico__dice span { color: var(--suave); }

.equilibrio {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.equilibrio__fila {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 2px 12px;
  align-items: baseline;
  animation: pieza var(--lento) var(--muelle) both;
}
.equilibrio__fila small { grid-column: 1 / -1; margin-bottom: 4px; }
.equilibrio__fila:nth-child(2) { animation-delay: 60ms; }
.equilibrio__fila:nth-child(3) { animation-delay: 120ms; }
.equilibrio__fila:nth-child(n + 4) { animation-delay: 180ms; }
.equilibrio__fila small { font-size: 12.5px; color: var(--suave); }
.equilibrio__dice { font-size: 13.5px; font-weight: 600; text-align: right; }
.equilibrio__fila--baja .equilibrio__dice { color: var(--baja); }
.equilibrio__fila--sube .equilibrio__dice { color: var(--sube); }
.equilibrio__barra {
  grid-column: 1 / -1;
  height: 6px;
  border-radius: var(--radio-chico);
  background: var(--linea-fila);
  overflow: hidden;
}
.equilibrio__barra span {
  display: block;
  height: 100%;
  width: calc(var(--hecho) * 1%);
  border-radius: inherit;
  background: var(--baja);
  transform-origin: left;
  animation: crece var(--lento) var(--suave-curva) both 200ms;
}
.equilibrio__fila--sube .equilibrio__barra span { background: var(--sube); }
.equilibrio__fila--neutro .equilibrio__barra span { background: var(--suave); }
.equilibrio__fila .equilibrio__extremos {
  margin: 2px 0 0;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.equilibrio__extremos span { white-space: nowrap; }

.fantasma__total { margin: 0 0 14px; color: var(--suave); }
.fantasma__total b { font-size: 26px; color: var(--texto); margin-right: 6px; }
.fantasma__barras { display: flex; flex-direction: column; gap: 8px; }
.fantasma__barra {
  display: grid;
  grid-template-columns: 8.5em minmax(0, 1fr) 5.5em;
  gap: 10px;
  align-items: center;
  font-size: 13.5px;
}
.fantasma__raya {
  height: 8px;
  border-radius: var(--radio-chico);
  background: var(--linea-fila);
  overflow: hidden;
}
.fantasma__raya span {
  display: block;
  height: 100%;
  width: calc(var(--hecho) * 1%);
  border-radius: inherit;
  background: var(--acento);
  transform-origin: left;
  animation: crece var(--lento) var(--suave-curva) both 200ms;
}
.fantasma__barra--btc .fantasma__raya span { background: var(--suave); }
.kelly__barra {
  height: 10px;
  margin-top: 16px;
  overflow: hidden;
  border-radius: 99px;
  background: var(--baja);
}
.kelly__barra span {
  display: block;
  box-sizing: border-box;
  height: 100%;
  background: var(--sube);
}
/* Un corte entre lo ganado y lo perdido, que no todos distinguen los colores. */
.kelly__barra span:not([style="width:100.0%"], [style="width:0.0%"]) {
  border-right: 2px solid var(--fondo);
}
.kelly__acierto { margin: 6px 0 0; font-size: 13px; color: var(--suave); }
.kelly__medias { margin: 12px 0 0; padding: 0; list-style: none; line-height: 1.7; }
.duelo { margin-top: 14px; }
.duelo .fantasma__barra { grid-template-columns: 8.5em minmax(0, 1fr) auto; }
.fantasma__veredicto { margin: 10px 0 0; font-weight: 600; }
.fantasma {
  display: flex;
  flex-direction: column;
  margin: 16px 0 0;
  padding: 0;
  list-style: none;
}
.fantasma__fila {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0 12px;
  align-items: baseline;
  padding: 8px 0;
  border-top: 1px solid var(--linea-fila);
  animation: pieza var(--lento) var(--muelle) both;
}
.fantasma__fila small { font-size: 12.5px; color: var(--suave); }
.fantasma__fila--caja { color: var(--suave); }
.recargado .fantasma__fila, .recargado .fantasma__raya span { animation: none; }

.salirse { display: flex; flex-direction: column; gap: 8px; }
.salirse__fila {
  display: grid;
  grid-template-columns: 11em minmax(0, 1fr) 5.5em;
  gap: 10px;
  align-items: center;
  font-size: 13.5px;
}
/* El cero en medio: lo que gana crece a la derecha y lo que pierde a la izquierda. */
.salirse__eje {
  position: relative;
  height: 8px;
  border-radius: var(--radio-chico);
  background: var(--linea-fila);
}
.salirse__eje::before {
  content: "";
  position: absolute;
  left: 50%;
  top: -3px;
  bottom: -3px;
  width: 1px;
  background: var(--suave);
}
.salirse__eje span {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: calc(var(--hecho) * 1%);
  border-radius: var(--radio-chico);
  background: var(--sube);
  transform-origin: left;
  animation: crece var(--lento) var(--suave-curva) both 200ms;
}
.salirse__fila--baja .salirse__eje span {
  left: auto;
  right: 50%;
  background: var(--baja);
  transform-origin: right;
}
.salirse__dice { margin: 14px 0 8px; }
.salirse__dias {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.salirse__dias li {
  display: flex;
  gap: 6px;
  padding: 4px 10px;
  border-radius: var(--radio-chico);
  background: var(--linea-fila);
  font-size: 12.5px;
  font-variant-numeric: tabular-nums;
}
.salirse__dias li span { color: var(--suave); }
.recargado .salirse__eje span { animation: none; }
@media (max-width: 520px) {
  .salirse__fila { grid-template-columns: 1fr 5.5em; }
  .salirse__eje { grid-column: 1 / -1; grid-row: 2; }
}
.recargado .equilibrio__fila, .recargado .equilibrio__barra span { animation: none; }

.meneo {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.meneo__fila {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 2px 12px;
  align-items: baseline;
  animation: pieza var(--lento) var(--muelle) both;
}
.meneo__fila:nth-child(2) { animation-delay: 60ms; }
.meneo__fila:nth-child(3) { animation-delay: 120ms; }
.meneo__fila:nth-child(n + 4) { animation-delay: 180ms; }
.meneo__fila small {
  grid-column: 1 / -1;
  margin-bottom: 4px;
  font-size: 12.5px;
  color: var(--suave);
}
.meneo__dice { font-size: 13.5px; font-weight: 600; text-align: right; }
.meneo__barra {
  grid-column: 1 / -1;
  height: 6px;
  border-radius: var(--radio-chico);
  background: var(--linea-fila);
  overflow: hidden;
}
.meneo__barra span {
  display: block;
  height: 100%;
  width: calc(var(--hecho) * 1%);
  border-radius: inherit;
  background: var(--acento);
  transform-origin: left;
  animation: crece var(--lento) var(--suave-curva) both 200ms;
}
.recargado .meneo__fila, .recargado .meneo__barra span { animation: none; }

.podio__lados {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 18px 28px;
}
.podio__lado {
  margin: 0 0 8px;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--suave);
}
.podio {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.podio__fila {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 2px 12px;
  align-items: baseline;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--linea-fila);
  animation: pieza var(--lento) var(--muelle) both;
}
.podio__fila:last-child { padding-bottom: 0; border-bottom: 0; }
.podio__fila:nth-child(2) { animation-delay: 60ms; }
.podio__fila:nth-child(3) { animation-delay: 120ms; }
.podio__fila small {
  grid-column: 1 / -1;
  font-size: 12.5px;
  color: var(--suave);
  font-variant-numeric: tabular-nums;
}
.podio__pct {
  font-size: 14px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.recargado .podio__fila { animation: none; }

.vendido__dice { margin: 0 0 14px; }
.vendido {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.vendido__fila {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 6px 12px;
  align-items: baseline;
  animation: pieza var(--lento) var(--muelle) both;
}
.vendido__fila:nth-child(2) { animation-delay: 60ms; }
.vendido__fila:nth-child(3) { animation-delay: 120ms; }
.vendido__dif { font-weight: 700; white-space: nowrap; }
.vendido__barra {
  grid-column: 1 / -1;
  display: grid;
  gap: 3px;
}
.vendido__barra > span {
  display: block;
  height: 6px;
  width: calc(var(--hecho) * 1%);
  border-radius: var(--radio-chico);
  background: var(--suave);
  opacity: 0.45;
  transform-origin: left;
  animation: crece var(--lento) var(--suave-curva) both 200ms;
}
.vendido__barra--hoy > span { background: var(--acento); opacity: 1; }
.vendido__barra small {
  font-size: 12.5px;
  color: var(--suave);
  font-variant-numeric: tabular-nums;
}
.recargado .vendido__fila, .recargado .vendido__barra > span { animation: none; }

.lotes {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.lotes__cabeza { display: flex; justify-content: space-between; gap: 12px; }
.lotes__cabeza small, .lotes__dice { font-size: 12.5px; color: var(--suave); }
.lotes__barra {
  display: flex;
  gap: 3px;
  height: 14px;
  margin: 8px 0 6px;
  transform-origin: left;
  animation: crece var(--lento) var(--suave-curva) both 150ms;
}
.lotes__trozo { min-width: 4px; border-radius: 4px; cursor: help; }
.lotes__trozo--sube { background: var(--sube); }
.lotes__trozo--baja { background: var(--baja); }
.lotes__trozo--neutro, .lotes__trozo--resto { background: var(--linea-fila); }
/* El primero es el que sale al vender: lleva un borde para que se vea. */
.lotes__trozo:first-child { box-shadow: inset 0 0 0 2px var(--texto); }
.lotes__dice { margin: 0; }
.recargado .lotes__barra { animation: none; }

.ahorrar__total { margin: 0; font-size: 15px; }
.ahorrar__total b { font-size: 26px; font-variant-numeric: tabular-nums; }

.plan__mandos {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 14px 20px;
}
.plan__mando { display: flex; flex-direction: column; gap: 6px; font-size: 13px; }
.plan__mando > span {
  display: flex;
  justify-content: space-between;
  color: var(--suave);
}
.plan__ver { color: var(--texto); }
.plan__mando input[type="range"] { accent-color: var(--acento); cursor: pointer; }
.plan__meta {
  padding: 8px 12px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--cristal);
  color: var(--texto);
  font: inherit;
  font-size: 18px;
  font-weight: 650;
}
.plan__meta:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.plan__dice { margin: 18px 0 10px; font-size: 18px; font-weight: 650; }
.conversor__campos {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: end;
  gap: 12px;
}
.conversor .plan__meta { width: 100%; min-width: 0; box-sizing: border-box; }
.conversor__igual { padding-bottom: 9px; color: var(--suave); font-size: 18px; }
.conversor__cual { grid-column: 1 / -1; }
.conversor__mal { border-color: var(--baja); }
.conversor__dice { margin: 16px 0 0; font-weight: 600; text-wrap: balance; }
.plan__barra {
  display: flex;
  gap: 3px;
  height: 12px;
  border-radius: var(--radio-chico);
  overflow: hidden;
}
.plan__trozo { min-width: 0; transition: flex-grow var(--rapido) var(--suave-curva); }
.plan__trozo--tienes, .plan__leyenda--tienes::before { background: var(--acento); }
.plan__trozo--metes, .plan__leyenda--metes::before { background: var(--sube); }
.plan__trozo--rinde, .plan__leyenda--rinde::before { background: var(--aviso); }
.plan__leyenda {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 20px;
  margin: 10px 0 0;
  padding: 0;
  list-style: none;
  font-size: 13px;
  color: var(--suave);
}
.plan__leyenda li { display: flex; align-items: center; gap: 6px; }
.plan__leyenda li::before {
  content: "";
  width: 10px;
  height: 10px;
  border-radius: 3px;
}
.plan__leyenda b { color: var(--texto); }

.hitos { margin: 0; padding: 0; list-style: none; }
.hito { position: relative; display: flex; gap: 14px; padding-bottom: 18px; }
.hito:last-child { padding-bottom: 0; }
/* El hilo que une cada uno con el siguiente. */
.hito:not(:last-child)::before {
  content: "";
  position: absolute;
  top: 38px;
  bottom: 2px;
  left: 17px;
  width: 2px;
  border-radius: 1px;
  background: linear-gradient(var(--acento), var(--borde));
  opacity: 0.55;
}
.hito__icono {
  display: grid;
  flex: none;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--neutro-fondo);
  font-size: 17px;
}
.hito--hoy .hito__icono { box-shadow: 0 0 0 2px var(--acento); }
.hito > div { display: flex; flex-direction: column; min-width: 0; }
.hito--hoy > div { justify-content: center; }
.hito time { font-size: 12px; color: var(--suave); }
.hito strong { font-weight: 650; }
.hito small { color: var(--suave); font-variant-numeric: tabular-nums; }

.dura__zona svg { display: block; width: 100%; height: 110px; overflow: visible; }
.dura__area { fill: var(--acento); fill-opacity: 0.16; }
.dura__linea {
  fill: none;
  stroke: var(--acento);
  stroke-width: 2.5;
  stroke-linejoin: round;
}
.dura__pie {
  display: flex;
  justify-content: space-between;
  margin: 6px 0 0;
  font-size: 12px;
  color: var(--suave);
}
.dura__mas { margin: 12px 0 0; text-wrap: balance; }

.proxima { margin: 16px 0 0; padding: 0; list-style: none; }
.proxima__fila {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 5px 12px;
  padding: 9px 0;
  border-top: 1px solid var(--linea-fila);
}
.proxima__fila:first-child { border-top: 0; }
.proxima__fila--quieta { color: var(--suave); }
.proxima__fila b { font-weight: 650; }
.proxima__fila small { grid-column: 1 / -1; color: var(--suave); }
.proxima__barra {
  position: relative;
  grid-column: 1 / -1;
  display: flex;
  height: 10px;
  border-radius: 5px;
  background: var(--neutro-fondo);
}
.proxima__barra span { transition: width var(--rapido) var(--suave-curva); }
.proxima__barra span:first-child {
  border-radius: 5px 0 0 5px;
  background: color-mix(in srgb, var(--acento) 45%, transparent);
}
.proxima__barra span:nth-child(2) {
  border-radius: 0 5px 5px 0;
  background: var(--acento);
}
/* La rayita es a lo que quieres llegar. */
.proxima__barra i {
  position: absolute;
  top: -3px;
  bottom: -3px;
  width: 2px;
  margin-left: -1px;
  border-radius: 1px;
  background: var(--texto);
}
.proxima__dice { margin: 12px 0 0; font-weight: 600; text-wrap: balance; }

.anual__total {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 12px;
  margin: 0 0 6px;
  font-size: 34px;
  font-weight: 700;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}
.anual__total small { font-size: 13px; font-weight: 400; color: var(--suave); }
.anual__meses {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: 6px;
  margin: 8px 0 18px;
  padding: 0;
  list-style: none;
}
.anual__mes {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--suave);
  text-transform: uppercase;
}
.anual__caja { position: relative; width: 100%; height: 72px; }
.anual__caja::before {
  content: "";
  position: absolute;
  inset: 50% 0 auto;
  border-top: 1px dashed var(--linea-fila);
}
.anual__barra {
  position: absolute;
  left: 18%;
  right: 18%;
  height: calc(var(--alto) * 0.5%);
  border-radius: 4px;
  animation: histo 600ms var(--muelle) both;
  animation-delay: calc(var(--n, 1) * 40ms + 200ms);
}
.anual__barra--sube { bottom: 50%; background: var(--sube); transform-origin: bottom; }
.anual__barra--baja { top: 50%; background: var(--baja); transform-origin: top; }
.anual__barra--neutro { bottom: 50%; background: var(--suave); }
.recargado .anual__barra { animation: none; }
.anual .riesgo__cifra { font-size: 20px; }

.banco__mando { max-width: 360px; }
.banco__dice { margin: 16px 0 12px; font-size: 18px; font-weight: 650; }
.banco__barras { display: grid; gap: 8px; }
.banco__fila {
  display: grid;
  grid-template-columns: 90px 1fr minmax(90px, auto);
  align-items: center;
  gap: 12px;
  font-size: 13px;
  color: var(--suave);
}
.banco__fila b {
  color: var(--texto);
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.banco__barra {
  height: 10px;
  border-radius: 99px;
  background: var(--linea-fila);
  overflow: hidden;
}
.banco__barra span {
  display: block;
  height: 100%;
  border-radius: inherit;
  transition: width var(--rapido) var(--suave-curva);
}
.banco__fila--tuya .banco__barra span {
  background: linear-gradient(90deg, var(--acento), var(--sube));
}
.banco__fila--deposito .banco__barra span { background: var(--aviso); }
.banco__empate { margin: 14px 0 0; font-size: 13px; color: var(--suave); }
.banco__empate b { color: var(--texto); }

.compras__regla {
  position: relative;
  height: 6px;
  margin: 4px 0;
  border-radius: var(--radio-chico);
  background: linear-gradient(90deg, var(--sube), var(--linea-fila), var(--baja));
}
.compras__regla span {
  position: absolute;
  top: 50%;
  left: calc(var(--donde) * 1%);
  width: 14px;
  height: 14px;
  border: 3px solid var(--texto);
  border-radius: 50%;
  background: var(--fondo);
  transform: translate(-50%, -50%);
  animation: pieza var(--lento) var(--muelle) both 250ms;
}
.compras__humor { font-size: 20px; }
.compras__grupos {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 6px 0 0;
  padding: 0;
  list-style: none;
  font-size: 12.5px;
}
.compras__dice { margin: 12px 0 0; font-size: 14px; }
.recargado .compras__regla span { animation: none; }

.emociones__listas {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
  gap: 18px 36px;
}
.emociones__que {
  margin: 0 0 10px;
  color: var(--suave);
  font-size: 12.5px;
  font-weight: 600;
}
.emociones {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.emociones__fila {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 5px 10px;
  align-items: baseline;
}
.emociones__fila small { color: var(--suave); font-size: 12.5px; }
.emociones__fila .num { font-weight: 600; }
/* El cero, en el centro: a la derecha sube y a la izquierda baja. */
.emociones__barra {
  position: relative;
  grid-column: 1 / -1;
  height: 6px;
  border-radius: var(--radio-chico);
  background:
    linear-gradient(var(--suave), var(--suave)) center / 1px 100% no-repeat,
    var(--linea-fila);
}
.emociones__barra span {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: inherit;
  background: var(--suave);
  animation: pieza var(--lento) var(--suave-curva) both 200ms;
}
.emociones__barra--sube span { background: var(--sube); }
.emociones__barra--baja span { background: var(--baja); }
.recargado .emociones__barra span { animation: none; }

.dominio { position: relative; }
.dominio svg { display: block; width: 100%; height: 150px; overflow: visible; }
.dominio__linea {
  fill: none;
  stroke: var(--aviso);
  stroke-width: 2.5;
  stroke-linejoin: round;
  stroke-linecap: round;
}
.dominio__area { fill: var(--aviso); fill-opacity: 0.12; }
.dominio__cota {
  position: absolute;
  left: 0;
  padding: 1px 6px;
  border-radius: var(--radio-chico);
  background: var(--cristal);
  font-size: 11.5px;
  color: var(--suave);
}
/* El máximo encima de su punto y el mínimo debajo, para no pisar la línea. */
.dominio__cota--techo { transform: translateY(-100%); }
.dominio__dice { margin: 12px 0 0; font-size: 14px; }

/* Con los colores de bajar y subir: así cambian solos con los de daltónicos. */
.miedo { position: relative; }
.miedo svg { display: block; width: 100%; height: 150px; }
.miedo__zona--0 { fill: var(--baja); fill-opacity: 0.2; }
.miedo__zona--1 { fill: var(--baja); fill-opacity: 0.08; }
.miedo__zona--2 { fill: var(--suave); fill-opacity: 0.1; }
.miedo__zona--3 { fill: var(--sube); fill-opacity: 0.08; }
.miedo__zona--4 { fill: var(--sube); fill-opacity: 0.2; }
.miedo__linea {
  fill: none;
  stroke: var(--texto);
  stroke-width: 2;
  stroke-linejoin: round;
  stroke-linecap: round;
}
.miedo__hoy {
  position: absolute;
  right: -5px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: 2px solid var(--cristal);
  transform: translateY(-50%);
  background: var(--suave);
}
.miedo__hoy--0, .miedo__hoy--1 { background: var(--baja); }
.miedo__hoy--3, .miedo__hoy--4 { background: var(--sube); }
.miedo__nombre--0, .miedo__nombre--1 { color: var(--baja); }
.miedo__nombre--3, .miedo__nombre--4 { color: var(--sube); }
.miedo__dice { margin: 12px 0 0; font-size: 14px; }

.mapa__dice { margin: 0; font-size: 15px; }
.mapa__barata { color: var(--acento); }
.mapa__cara { color: var(--aviso); }
.mapa {
  display: grid;
  gap: 3px;
  margin: 16px 0 4px;
}
.mapa__fila {
  display: grid;
  grid-template-columns: 18px repeat(24, minmax(0, 1fr));
  gap: 3px;
  align-items: center;
}
.mapa__fila b { font-size: 11px; color: var(--suave); font-weight: 600; }
.mapa__horas span {
  font-size: 10.5px;
  color: var(--suave);
  font-variant-numeric: tabular-nums;
}
.mapa__celda {
  aspect-ratio: 1;
  border-radius: 4px;
  /* Más intensa cuanto más se aleja de su día; nunca del todo apagada. */
  background: color-mix(
    in srgb,
    var(--color) calc(12% + var(--f) * 88%),
    var(--neutro-fondo)
  );
  animation: pieza var(--lento) var(--suave-curva) both;
  animation-delay: calc(var(--i) * 18ms + 200ms);
}
.mapa__celda--barata { --color: var(--acento); }
.mapa__celda--cara { --color: var(--aviso); }
.mapa__celda--vacia { background: transparent; border: 1px dashed var(--linea-fila); }
.mapa__celda--punta { box-shadow: inset 0 0 0 1.5px var(--texto); }
.mapa__celda--ahora { outline: 2px solid var(--texto); outline-offset: 1px; }
.recargado .mapa__celda { animation: none; }
@media (max-width: 560px) {
  .mapa, .mapa__fila { gap: 2px; }
  .mapa__celda { border-radius: 2px; }
  .mapa__fila { grid-template-columns: 14px repeat(24, minmax(0, 1fr)); }
}
.pieza__dentro {
  position: absolute;
  inset: 0;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  align-items: flex-start;
  gap: 2px;
  text-align: left;
}
.pieza__nombre {
  font-weight: 600;
  font-size: 15px;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pieza__pct {
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
@container (max-width: 100px) or (max-height: 80px) {
  .pieza__dentro { padding: 5px 7px; justify-content: center; }
  .pieza__nombre { font-size: 0; }
  .pieza__nombre::before { content: attr(data-corto); font-size: 11px; }
  .pieza__pct { font-size: 11px; font-weight: 600; letter-spacing: 0; }
}
@container (max-width: 64px) or (max-height: 44px) {
  .pieza__pct { display: none; }
}
/* Ni el símbolo cabe: solo el color, y el resto en el title. */
@container (max-width: 30px) or (max-height: 20px) {
  .pieza__dentro { display: none; }
}
/* Sin color, se perdían contra el cristal de la tarjeta. */
.pieza--igual, .pieza--vacia { box-shadow: inset 0 0 0 1px var(--linea-fila); }
/* Con «Lo que gano», cada pieza va con su data-gano y no con lo de hoy. */
:root[data-mosaico="gano"] .pieza {
  background-color: var(--base);
  color: var(--texto);
}
.pieza--sube-1, :root[data-mosaico="gano"] [data-gano="sube-1"] {
  background-color: color-mix(in srgb, var(--sube) 22%, var(--base));
}
.pieza--sube-2, :root[data-mosaico="gano"] [data-gano="sube-2"] {
  background-color: color-mix(in srgb, var(--sube) 45%, var(--base));
}
.pieza--sube-3, :root[data-mosaico="gano"] [data-gano="sube-3"] {
  background-color: color-mix(in srgb, var(--sube) 75%, var(--base));
}
.pieza--sube-4, :root[data-mosaico="gano"] [data-gano="sube-4"] {
  background-color: var(--sube);
}
.pieza--baja-1, :root[data-mosaico="gano"] [data-gano="baja-1"] {
  background-color: color-mix(in srgb, var(--baja) 22%, var(--base));
}
.pieza--baja-2, :root[data-mosaico="gano"] [data-gano="baja-2"] {
  background-color: color-mix(in srgb, var(--baja) 45%, var(--base));
}
.pieza--baja-3, :root[data-mosaico="gano"] [data-gano="baja-3"] {
  background-color: color-mix(in srgb, var(--baja) 75%, var(--base));
}
.pieza--baja-4, :root[data-mosaico="gano"] [data-gano="baja-4"] {
  background-color: var(--baja);
}
/* Sobre el color fuerte, el texto oscuro no se lee en ninguno de los dos temas. */
.pieza--sube-3, .pieza--sube-4, .pieza--baja-3, .pieza--baja-4,
:root[data-mosaico="gano"] [data-gano$="-3"],
:root[data-mosaico="gano"] [data-gano$="-4"] { color: #fff; }
/* Escondiendo y no enseñando: en las piezas pequeñas la cifra tiene que seguir
   sin salir. */
:root:not([data-mosaico="gano"]) .si-gano,
:root[data-mosaico="gano"] .si-hoy { display: none; }
.cal__pie {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px 18px;
  margin-top: 12px;
  font-size: 12.5px;
  color: var(--suave);
}
.cal__pie p { margin: 0; }
.cal__pie .cal__racha { margin-top: 4px; color: var(--texto); }
.cal__racha b { font-weight: 650; }
.cal__dia[data-dia] { cursor: pointer; }
.cal__dia--elegido { outline: 2px solid var(--acento); outline-offset: 1px; }
.cal__dato {
  display: inline-block;
  margin: 12px 0 0;
  padding: 5px 12px;
  border-radius: var(--radio-chico);
  background: var(--neutro-fondo);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  animation: aparece 260ms var(--muelle);
}
.cal__dato[hidden] { display: none; }
/* Con lista, las esquinas de pastilla se comerían el texto. */
.cal__dato:has(ul) { padding: 8px 14px; border-radius: 14px; }
.cal__dato ul { margin: 4px 0 2px; padding: 0; list-style: none; }
.cal__dato li { padding: 2px 0; }
.cal__escala { --casilla: 11px; display: inline-flex; align-items: center; gap: 3px; }
.cal__escala span:first-child { margin-right: 4px; }
.cal__escala span:last-child { margin-left: 4px; }

.sim__intro { margin: -6px 0 14px; }
.sim__fila {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr) 70px 9em;
  align-items: center;
  gap: 16px;
  padding: 8px 0;
}
/* Las dos primeras mueven todo: la raya va debajo de las dos. */
.sim__fila:nth-child(2) {
  padding-bottom: 14px;
  margin-bottom: 6px;
  border-bottom: 1px solid var(--linea-fila);
}
.sim__fila label { display: flex; flex-direction: column; min-width: 0; }
.sim__fila small { color: var(--suave); font-size: 12.5px; }
.sim__fila input { width: 100%; accent-color: var(--acento); cursor: pointer; }
.sim__pct.num--sube, .sim__precio.num--sube { color: var(--sube); }
.sim__pct.num--baja, .sim__precio.num--baja { color: var(--baja); }
.sim__resultado {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
  margin-top: 16px;
}
.sim__resultado > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 14px 16px;
  border-radius: 16px;
  background: var(--neutro-fondo);
}
.sim__resultado small { color: var(--suave); font-size: 12.5px; }
.sim__resultado strong { font-size: 22px; text-align: left; }
.sim__resultado .num--sube { color: var(--sube); }
.sim__resultado .num--baja { color: var(--baja); }
.sim__volver {
  margin-top: 14px;
  padding: 8px 14px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--cristal);
  color: var(--texto);
  font: inherit;
  font-size: 13px;
  cursor: pointer;
}
.sim__volver:hover { color: var(--acento); }
.sim__volver:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }

.fija { display: none; }
.saltos { display: none; }

/* Lo que llevas leído del panel, en una raya arriba del todo. */
.leido {
  position: fixed;
  z-index: 7;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  pointer-events: none;
}
.leido span {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, var(--acento), var(--sube));
  transform: scaleX(var(--leido, 0));
  transform-origin: left;
}
.arriba {
  position: fixed;
  z-index: 5;
  right: calc(20px + env(safe-area-inset-right));
  bottom: calc(20px + env(safe-area-inset-bottom));
  width: 44px;
  height: 44px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--cristal);
  box-shadow: var(--sombra);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter: blur(20px) saturate(180%);
  color: var(--texto);
  font-size: 18px;
  cursor: pointer;
  opacity: 0;
  visibility: hidden;
  transform: translateY(12px) scale(0.9);
  transition: opacity var(--rapido) ease, transform var(--lento) var(--muelle),
    visibility 0s linear var(--lento);
}
.arriba--ver {
  opacity: 1;
  visibility: visible;
  transform: none;
  transition: opacity var(--rapido) ease, transform var(--lento) var(--muelle);
}
.arriba:hover { color: var(--acento); }
.arriba:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }

.cinta {
  grid-column: 1 / -1;
  border-radius: var(--radio-chico);
  background: var(--cristal);
  border: 1px solid var(--borde);
  box-shadow: var(--sombra);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter: blur(20px) saturate(180%);
}
/* La máscara va dentro: puesta en la cinta, se comía también el borde. */
.cinta__ventana {
  --fundido: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);
  overflow: hidden;
  -webkit-mask-image: var(--fundido);
  mask-image: var(--fundido);
}
.cinta__pista {
  display: flex;
  width: max-content;
  animation: cinta var(--vuelta) linear infinite;
}
@media (hover: hover) {
  .cinta:hover .cinta__pista { animation-play-state: paused; }
}
/* El hueco del final de cada tramo, igual que el de dentro: si no, salta al volver. */
.cinta__tramo {
  display: flex;
  gap: 30px;
  margin: 0;
  padding: 8px 30px 8px 0;
  list-style: none;
  font-size: 13px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.cinta__tramo li { display: flex; gap: 7px; align-items: baseline; }
.cinta__tramo b { font-weight: 700; letter-spacing: 0.02em; }
.cinta__tramo span:first-of-type { color: var(--suave); }
.cinta__tramo .num--sube { color: var(--sube); }
.cinta__tramo .num--baja { color: var(--baja); }
.cinta__tramo .num--neutro { color: var(--suave); }
.cinta__mini {
  align-self: center;
  width: 3.4em;
  height: 1.1em;
  overflow: visible;
  --tinta: var(--acento);
}
.cinta__mini--sube { --tinta: var(--sube); }
.cinta__mini--baja { --tinta: var(--baja); }
.cinta__mini path {
  fill: none;
  stroke: var(--tinta);
  stroke-width: 1.5;
  stroke-linejoin: round;
  stroke-linecap: round;
}
.cinta__mini .cinta__area { fill: var(--tinta); stroke: none; opacity: 0.14; }
@keyframes cinta { to { transform: translateX(-50%); } }

.tirar {
  position: fixed;
  z-index: 6;
  top: calc(-34px + env(safe-area-inset-top));
  left: 50%;
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  /* Sólida: de cristal se perdía encima de la cabecera, que ya es de cristal. */
  background: var(--fondo);
  border: 1px solid var(--linea-fila);
  box-shadow: var(--sombra);
  color: var(--suave);
  font-size: 20px;
  opacity: 0;
  transform: translate(-50%, 0);
  transition: transform var(--lento) var(--muelle), opacity var(--rapido);
  pointer-events: none;
}
/* Mientras se arrastra, sigue al dedo sin retraso. */
.tirar--mueve { transition: none; }
.tirar--listo { color: var(--acento); }
.tirar--gira span { animation: girar 700ms linear infinite; }
@keyframes girar { to { transform: rotate(360deg); } }

@media screen and (max-width: 760px) {
  .vacia { flex-direction: column; align-items: flex-start; gap: 14px; }
  /* Encima de la barra de abajo, que la taparía. */
  .arriba { right: 16px; bottom: calc(78px + env(safe-area-inset-bottom)); }
  .vacia__dibujo { width: 90px; }
  /* Con lo de /ideal la leyenda lleva una columna más y no cabe al lado. */
  .anillo--ideal svg { width: 84px; height: 84px; }
  .anillo--ideal { gap: 12px; }
  .anillo--ideal .anillo__leyenda li { gap: 6px; }
  .anillo--ideal .anillo__centro { font-size: 9px; }
  .saltos {
    position: fixed;
    z-index: 5;
    left: 12px;
    right: 12px;
    bottom: calc(10px + env(safe-area-inset-bottom));
    display: flex;
    justify-content: space-around;
    padding: 6px;
    border-radius: var(--radio-chico);
    background: var(--cristal);
    border: 1px solid var(--borde);
    box-shadow: var(--sombra);
    -webkit-backdrop-filter: blur(20px) saturate(180%);
    backdrop-filter: blur(20px) saturate(180%);
    animation: aparece-abajo var(--lento) var(--suave-curva) both 600ms;
  }
  .saltos a {
    display: grid;
    justify-items: center;
    gap: 1px;
    flex: 1;
    padding: 4px 0;
    border-radius: var(--radio-chico);
    color: var(--suave);
    font-size: 10.5px;
    font-weight: 600;
    text-decoration: none;
    transition: color var(--rapido), background var(--rapido);
  }
  .saltos span { font-size: 17px; line-height: 1.2; }
  .saltos a.saltos--aqui { color: var(--acento); background: var(--acento-fondo); }
  /* Que la barra no tape el final ni lo de arriba al saltar. */
  .pie { padding-bottom: calc(96px + env(safe-area-inset-bottom)); }
  .tarjeta { scroll-margin-top: 76px; }
  @keyframes aparece-abajo { from { transform: translateY(140%); } }
  /* Al bajar, la cabecera se va y con ella el total: esta barra lo deja a mano. */
  .fija {
    position: fixed;
    z-index: 5;
    top: calc(8px + env(safe-area-inset-top));
    left: 12px;
    right: 12px;
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 16px;
    border-radius: var(--radio-chico);
    background: var(--cristal);
    border: 1px solid var(--borde);
    box-shadow: var(--sombra);
    -webkit-backdrop-filter: blur(20px) saturate(180%);
    backdrop-filter: blur(20px) saturate(180%);
    font-variant-numeric: tabular-nums;
    transform: translateY(calc(-100% - 20px - env(safe-area-inset-top)));
    transition: transform 380ms var(--suave-curva);
  }
  .fija__que { color: var(--suave); font-size: 13px; }
  .fija strong { font-size: 17px; margin-right: auto; }
  .fija .pastilla { padding: 2px 9px; font-size: 13px; }
  .fija--ver { transform: none; }
  /* Con tres botones al lado el estado se quedaba en tres líneas: los botones
     suben a la fila del nombre y el estado baja a todo lo ancho. */
  .cabecera__lado { display: contents; }
  /* Los ocho en una fila, encogiendo lo justo si la pantalla es estrecha. */
  .botones { flex: 1 1 100%; min-width: 0; justify-content: space-between; gap: 4px; }
  .botones > button { flex: 0 1 34px; min-width: 0; height: auto; aspect-ratio: 1; }
  .estado { order: 1; flex-basis: 100%; }
  .sim__fila { grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; }
  .sim__fila input { grid-column: 1 / -1; grid-row: 2; }
  .sim__precio { display: none; }
  .panel { grid-template-columns: minmax(0, 1fr); gap: 14px; padding-top: 18px; }
  /* Más alto en el móvil: a 2:1 las piezas pequeñas se quedan en una raya. */
  .mosaico { aspect-ratio: 4 / 3; }
  /* Que quepan 8 en 390 px sin scroll de lado. */
  .corr__rejilla { grid-template-columns: repeat(var(--n), minmax(0, 40px)); }
  .corr__c { font-size: 10px; }
  /* Con muchas barras, las cifras de una sí y otra no, o se montan. */
  .histo { gap: 2px; }
  /* En 390 px, doce cifras no caben: queda la de este mes. */
  .metes { gap: 3px; height: 180px; }
  .metes:not(.metes--semana) .metes__mes:not(.metes__mes--este) b { display: none; }
  .metes small { font-size: 10px; }
  .metes i { display: none; }
  .histo__barra:nth-child(even):not(.histo__barra--hoy) small { visibility: hidden; }
  .tarjeta, .cabecera { padding: 18px; }
  .fila { grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; }
  .fila .mini { display: none; }
  .fila .peso { grid-column: 1 / -1; flex-direction: row; align-items: center; }
  .fila .peso__barra { flex: 1; }
  /* Por clase: contando spans fallaba cuando la mini es el "sin histórico". */
  .lista--cartera .fila > .ganancia { grid-column: 2; }
  .grafica svg { height: 150px; }
}

/* Con el móvil tumbado, la gráfica se queda sola a pantalla completa, como en la
   app de Bolsa. Plegada no: si la plegaste, no la quieres ver ni así. */
@media screen and (orientation: landscape) and (max-height: 500px) and (hover: none) {
  html:not([data-plegadas~="grafica"], [data-fuera~="grafica"]) body {
    overflow: hidden;
  }
  html:not([data-plegadas~="grafica"], [data-fuera~="grafica"]) .tarjeta--grafica {
    position: fixed;
    z-index: 20;
    inset: 0;
    display: flex;
    flex-direction: column;
    margin: 0;
    padding: 14px max(22px, env(safe-area-inset-right)) 10px
      max(22px, env(safe-area-inset-left));
    border-radius: 0;
    border: 0;
    /* Las manchas del fondo y no el cristal: por detrás se vería la página. */
    background-color: var(--fondo);
    background-image: var(--manchas);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
    box-shadow: none;
    overflow-y: auto;
    animation: tumbar 380ms var(--suave-curva) both;
  }
  html:not([data-plegadas~="grafica"], [data-fuera~="grafica"])
    .tarjeta--grafica .tarjeta__cabeza {
    margin-bottom: 4px;
  }
  /* Lo que sobra son la cabecera de la tarjeta, las fechas y la leyenda. */
  html:not([data-plegadas~="grafica"], [data-fuera~="grafica"])
    .tarjeta--grafica .grafica svg {
    height: calc(100vh - 150px);
    height: calc(100dvh - 150px);
    min-height: 120px;
  }
  html:not([data-plegadas~="grafica"], [data-fuera~="grafica"]) .saltos,
  html:not([data-plegadas~="grafica"], [data-fuera~="grafica"]) .fija { display: none; }
  @keyframes tumbar { from { opacity: 0; transform: scale(0.97); } }
}

/* Al imprimir, papel blanco aunque tengas el modo oscuro: sin manchas ni cristal. */
@media print {
  :root {
    --fondo: #fff;
    --texto: #16131f;
    --suave: #5d5873;
    --cristal: #fff;
    --borde: #dcd8e6;
    --linea-fila: #e8e5ef;
    --acento: #5536d6;
    --sube: #0a7d55;
    --sube-fondo: rgba(10, 125, 85, 0.1);
    --baja: #c0303f;
    --baja-fondo: rgba(192, 48, 63, 0.1);
    --neutro-fondo: rgba(93, 88, 115, 0.1);
    --aviso: #a36800;
  }
  @page { margin: 14mm; }
  .tarjeta.seccion.asoma { animation: none; }
  body {
    background: none;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  body::after, .nieve, .fuegos, .tarjeta::before, .cabecera::before,
  .tarjeta::after, .cabecera::after,
  .filtros, .apartados, .detalle__botones, .detalle__pista, .mira,
  .conversor, .estrella, .vecinas,
  .ojo, .copiar, .campana, .tema, .simulador, .repetir, .png, .tramos, .ordenes {
    display: none;
  }
  .cinta { display: none; }
  .saltar { display: none; }
  .paletas { display: none; }
  .leido, .arriba { display: none; }
  .lupa, .compacto, .elegir, .tele, .abrir, .asa, .entera { display: none; }
  .descargar, .ver-todos, .ver-medias, .pie__botones { display: none; }
  .total__moneda { display: none; }
  /* A media página, las minigráficas pisaban las pastillas. */
  #t-vigilo { grid-column: 1 / -1; }
  .fila { break-inside: avoid; }
  .plegar::after { display: none; }
  /* En papel «hace 5 min» no dice nada: con la fecha. */
  .estado__hora { display: inline; }
  .tarjeta, .cabecera {
    box-shadow: none;
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
    break-inside: avoid;
  }
  *, *::before, *::after {
    animation: none !important;
    transition: none !important;
  }
}

.buscador {
  position: fixed;
  z-index: 6;
  top: calc(14px + env(safe-area-inset-top));
  left: 50%;
  width: min(420px, calc(100% - 24px));
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 8px 18px;
  border-radius: var(--radio-chico);
  background: var(--cristal);
  border: 1px solid var(--borde);
  box-shadow: var(--sombra);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter: blur(20px) saturate(180%);
  transform: translateX(-50%);
  animation: baja 320ms var(--muelle);
}
.buscador[hidden] { display: none; }
/* A 16 px: con menos, Safari del iPhone hace zoom al escribir. */
.buscador input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  color: var(--texto);
  font: inherit;
  font-size: 16px;
  outline: none;
}
.buscador__tarjetas { flex-basis: 100%; display: flex; flex-wrap: wrap; gap: 6px; }
.buscador__tarjetas[hidden] { display: none; }
.buscador__tarjetas button {
  padding: 7px 12px;
  border: 0;
  border-radius: 999px;
  background: var(--acento-fondo);
  color: var(--texto);
  font: inherit;
  font-size: 13px;
  text-align: left;
  cursor: pointer;
}
.buscador__tarjetas button:focus-visible {
  outline: 2px solid var(--acento);
  outline-offset: 2px;
}
.buscador__cuenta {
  color: var(--suave);
  font-size: 13px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
@keyframes baja {
  from { opacity: 0; transform: translate(-50%, -14px); }
}
/* Lo que no encaja con la búsqueda. Clase y no hidden: el detalle ya usa hidden. */
.fuera { display: none !important; }

/* El círculo lo pone enCirculo(); sin esto, encima iría el fundido de serie. */
::view-transition-old(root),
::view-transition-new(root) {
  animation: none;
  mix-blend-mode: normal;
}

/* Compacto: lo mismo, más junto, para verlo todo de un vistazo. Nada se esconde:
   las notas también llevan datos. */
:root[data-compacto] .panel { gap: 10px; padding-top: 16px; }
:root[data-compacto] .tarjeta, :root[data-compacto] .cabecera {
  padding: 14px 18px;
  border-radius: 16px;
}
:root[data-compacto] h2, :root[data-compacto] .tarjeta__cabeza { margin-bottom: 8px; }
:root[data-compacto] .total { font-size: clamp(28px, 5vw, 40px); }
:root[data-compacto] .fila { padding: 7px 0; }
:root[data-compacto] .grafica__zona { padding: 18px 0; }
:root[data-compacto] .grafica svg { height: 130px; }
:root[data-compacto] .apilada svg, :root[data-compacto] .comparar svg { height: 120px; }
:root[data-compacto] .bajo svg { height: 90px; }
:root[data-compacto] .histo { height: 100px; }
:root[data-compacto] .mosaico { aspect-ratio: 3 / 1; }
:root[data-compacto] .nota { margin-top: 6px; font-size: 12px; }
.compacto[aria-pressed="true"] { background: var(--acento-fondo); }

/* El modo tele: la cinta, el total y la gráfica llenando la pantalla. El .panel de
   en medio le da más peso que a lo del móvil tumbado y a lo compacto. */
.salir-tele { display: none; }
.en-tele body { overflow: hidden; }
.en-tele .pie, .en-tele .saltos, .en-tele .fija, .en-tele .tirar,
.en-tele .leido, .en-tele .arriba,
.en-tele .panel > :not(.cinta, .cabecera, .tarjeta--grafica),
.en-tele .panel .botones, .en-tele .panel .marca, .en-tele .panel .asa,
.en-tele .panel .grafica__botones,
.en-tele .cabecera__cuerpo > :not(:first-child),
.en-tele .cabecera__cuerpo > div > :not(.etiqueta, .total, .detalle) {
  display: none;
}
.en-tele .panel {
  box-sizing: border-box;
  max-width: none;
  height: 100vh;
  height: 100dvh;
  padding: 2vh 2vw;
  gap: 2vh;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: auto auto minmax(0, 1fr);
}
/* Aunque las hayas cambiado de sitio: la gráfica, siempre abajo. */
.en-tele .panel > .cinta { order: 1; }
.en-tele .panel > .cabecera { order: 2; padding: 2vh 2.5vw; }
.en-tele .cabecera__fila { position: absolute; top: 2vh; right: 2.5vw; }
.en-tele .cabecera .estado { font-size: max(13px, 1.1vw); }
.en-tele .panel .total { font-size: clamp(40px, min(11vw, 16vh), 220px); }
.en-tele .etiqueta { font-size: max(14px, 1.3vw); }
.en-tele .cabecera .detalle { font-size: max(14px, min(1.6vw, 3vh)); }
.en-tele .cabecera .pastilla, .en-tele .detalle__nota { font-size: inherit; }
.en-tele .cinta__tramo { gap: 3vw; padding-right: 3vw; font-size: max(15px, 1.7vw); }
.en-tele .panel > .tarjeta--grafica {
  order: 3;
  position: relative;
  inset: auto;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 2vh 2.5vw;
  border-radius: var(--radio);
  overflow: hidden;
}
.en-tele .tarjeta--grafica h2 { font-size: max(13px, 1.2vw); }
.en-tele .tarjeta--grafica .grafica, .en-tele .tarjeta--grafica .esqueleto {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.en-tele .tarjeta--grafica .grafica__zona { flex: 1; display: flex; min-height: 0; }
.en-tele .panel > .tarjeta--grafica .grafica svg,
.en-tele .panel > .tarjeta--grafica .esqueleto svg {
  flex: 1;
  height: auto;
  min-height: 0;
}
.en-tele .grafica__linea { stroke-width: 4; }
.en-tele .grafica__fechas, .en-tele .grafica__leyenda,
.en-tele .grafica .pico__cifra, .en-tele .grafica .metido,
.en-tele .tramos button { font-size: max(12px, 1.1vw); }
.en-tele .salir-tele {
  position: fixed;
  z-index: 30;
  right: calc(2vw + env(safe-area-inset-right));
  bottom: calc(2vh + env(safe-area-inset-bottom));
  display: block;
  padding: 9px 16px;
  border: 1px solid var(--borde);
  border-radius: var(--radio-chico);
  background: var(--fondo);
  color: var(--texto);
  font: inherit;
  cursor: pointer;
  transition: opacity var(--rapido);
}
.salir-tele:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
/* En el móvil de pie no caben a la vez el estado y «Tu cartera». */
@media (max-width: 700px) {
  .en-tele .cabecera__fila { position: static; margin-bottom: 10px; }
  .en-tele .grafica__leyenda { display: none; }
}
/* Tumbado, el total a un lado y la gráfica al otro: una encima de otra no caben. */
@media (max-height: 500px) {
  .en-tele .panel {
    grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
    grid-template-rows: auto minmax(0, 1fr);
  }
  .en-tele .panel > .cabecera, .en-tele .panel > .tarjeta--grafica {
    grid-column: auto;
  }
  .en-tele .panel > .cabecera { overflow: hidden; }
  .en-tele .cabecera__fila { position: static; margin-bottom: 6px; }
  .en-tele .panel .total { font-size: clamp(28px, 6vw, 60px); }
  .en-tele .detalle__par:nth-child(n + 4), .en-tele .grafica__leyenda {
    display: none;
  }
}
/* A los tres segundos sin tocar nada, fuera el ratón y el botón. */
.tele-quieta, .tele-quieta * { cursor: none; }
.tele-quieta .salir-tele:not(:focus-visible) { opacity: 0; }

/* Si el sistema pide más contraste. Va con mezclas de --texto y --fondo, así
   que vale en claro y en oscuro sin otra paleta. El :not() le da el peso de las
   reglas del tema, y por ir después, gana. */
@media (prefers-contrast: more) {
  :root:not(.x) {
    --suave: color-mix(in srgb, var(--texto) 82%, var(--fondo));
    --borde: color-mix(in srgb, var(--texto) 55%, transparent);
    --linea-fila: color-mix(in srgb, var(--texto) 30%, transparent);
    --cristal: color-mix(in srgb, var(--fondo) 96%, transparent);
    --neutro-fondo: color-mix(in srgb, var(--texto) 9%, var(--fondo));
    --luz: transparent;
    --barra: var(--acento);
  }
  ::selection { background: var(--acento); color: var(--fondo); }
  .total__cent { color: inherit; }
  /* Ni manchas ni grano detrás del texto: son justo lo que lo emborrona. */
  body { background-image: none; }
  body::after { display: none; }
  .tarjeta, .cabecera {
    border-width: 2px;
    box-shadow: none;
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
  .nota, small { font-weight: 500; }
  a { text-decoration-thickness: 2px; }
  :focus-visible { outline-width: 3px !important; }
}

/* Con los colores forzados de Windows el navegador pinta todos los fondos del
   mismo color. Aquí el color es el dato: que se queden los suyos. */
@media (forced-colors: active) {
  .pieza, .cal__dia, .mapa__celda, .histo__columna, .cascada__barra,
  .metes__arriba span, .metes__abajo span,
  .aporte__barra span, .limite__barra span, .peso__barra span,
  .record__barra span, .riesgo__barra span, .equilibrio__barra span,
  .meneo__barra span, .fantasma__raya span, .salirse__eje span,
  .vendido__barra > span, .kelly__barra, .kelly__barra span,
  .tesis__plazo span, .emociones__barra span, .lotes__trozo,
  .plan__trozo, .compras__regla, .rango-dia, .rango-dia__punto,
  .bajo__peor, .mov, .animo__punto, .estado__punto,
  .anillo__leyenda li::before, .apilada__leyenda li::before,
  .comparar__leyenda li::before, .abanico__dice li::before,
  .plan__leyenda li::before {
    forced-color-adjust: none;
  }
  /* El tramo elegido iba solo por el fondo. */
  .tramo[aria-pressed="true"], .orden[aria-pressed="true"], .tinte[aria-pressed="true"],
  .vista[aria-pressed="true"], .ver-medias[aria-pressed="true"],
  .filtro[aria-pressed="true"] {
    outline: 2px solid Highlight;
    outline-offset: -2px;
  }
}

/* La burbuja que sustituye al title: la del navegador tarda, no sigue el tema y
   en el móvil ni sale. */
.burbuja {
  position: fixed;
  z-index: 40;
  max-width: min(280px, calc(100vw - 16px));
  padding: 7px 11px;
  border-radius: var(--radio-medio);
  background: color-mix(in srgb, var(--texto) 88%, transparent);
  color: var(--fondo);
  box-shadow: var(--sombra);
  -webkit-backdrop-filter: blur(12px) saturate(180%);
  backdrop-filter: blur(12px) saturate(180%);
  font-size: 12.5px;
  line-height: 1.4;
  font-variant-numeric: tabular-nums;
  pointer-events: none;
  transform-origin: var(--flecha, 50%) 100%;
}
.burbuja--abajo { transform-origin: var(--flecha, 50%) 0; }
.burbuja::after {
  content: "";
  position: absolute;
  top: 100%;
  left: var(--flecha, 50%);
  margin-left: -5px;
  border: 5px solid transparent;
  border-top-color: color-mix(in srgb, var(--texto) 88%, transparent);
}
.burbuja--abajo::after {
  top: auto;
  bottom: 100%;
  border-top-color: transparent;
  border-bottom-color: color-mix(in srgb, var(--texto) 88%, transparent);
}
/* La del mosaico lleva verdes y rojos, que con el fondo al revés no se leen. */
.burbuja--ficha {
  min-width: 190px;
  padding: 12px 14px;
  border: 1px solid var(--borde);
  background: var(--fondo);
  color: var(--texto);
}
.burbuja--ficha::after { border-top-color: var(--fondo); }
.burbuja--abajo.burbuja--ficha::after {
  border-top-color: transparent;
  border-bottom-color: var(--fondo);
}
.burbuja--suelta::after { display: none; }
.burbuja strong { display: block; font-size: 14px; }
.burbuja .mini { display: block; width: 100%; height: 30px; margin: 8px 0 2px; }
.burbuja dl {
  display: grid;
  grid-template-columns: auto auto;
  gap: 3px 16px;
  margin: 8px 0 0;
}
.burbuja dt { color: var(--suave); }
.burbuja dd { margin: 0; text-align: right; font-weight: 600; white-space: nowrap; }
.burbuja--sale { animation: burbuja var(--rapido) var(--muelle) both; }
@keyframes burbuja {
  from { opacity: 0; transform: scale(0.92) translateY(3px); }
}
.burbuja--abajo.burbuja--sale { animation-name: burbuja-abajo; }
@keyframes burbuja-abajo {
  from { opacity: 0; transform: scale(0.92) translateY(-3px); }
}
@media (forced-colors: active) {
  .burbuja { background: Canvas; color: CanvasText; border: 1px solid CanvasText; }
  .burbuja::after { display: none; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation: none !important;
    transition: none !important;
  }
  /* Sin animación la barra no se llenaría: la de ahora, entera. */
  .historias__barras .actual i { width: 100%; }
  /* Quieta: se pasa con el dedo, y sobran la copia y el fundido de los bordes. */
  .cinta__ventana {
    overflow-x: auto;
    -webkit-mask-image: none;
    mask-image: none;
  }
  .cinta__tramo { padding-left: 18px; }
  .cinta__tramo[aria-hidden], .cinta__tramo .cinta__eco { display: none; }
  .nieve, .fuegos, .con-nieve, .onda { display: none; }
  .tarjeta::after, .cabecera::after { display: none; }
}
"""

# La paleta oscura, con su propia cuenta y no el claro al revés.
OSCURO = """
  --fondo: #0d0b16;
  --mancha-1: #3b1f8f;
  --mancha-2: #0b5c4f;
  --mancha-3: #6b2a3c;
  --texto: #ece9f6;
  --suave: #9a94b4;
  --vidrio: #1c182c;
  --cristal: color-mix(in srgb, var(--vidrio) 55%, transparent);
  --borde: rgba(255, 255, 255, 0.08);
  --luz: rgba(255, 255, 255, 0.18);
  --brillo: rgba(190, 172, 255, 1);
  --linea-fila: rgba(255, 255, 255, 0.07);
  --acento: #a48bff;
  --sube: #3fd6a0;
  --sube-fondo: rgba(63, 214, 160, 0.14);
  --baja: #ff6b81;
  --baja-fondo: rgba(255, 107, 129, 0.14);
  --neutro-fondo: rgba(154, 148, 180, 0.14);
  --aviso: #ffb648;
  --aviso-fondo: rgba(255, 182, 72, 0.14);
  --acento-fondo: rgba(164, 139, 255, 0.16);
  --reparto-1: #5b9cf0;
  --reparto-2: #f58a5b;
  --reparto-3: #3fd19a;
  --reparto-4: #ffbe3d;
  --reparto-5: #f29cbf;
  --reparto-6: #3fb33f;
  --reparto-otras: #6b7590;
  --sombra: 0 14px 44px -10px rgba(0, 0, 0, 0.7);
"""


# Otros colores para el panel, cada uno con su claro y su oscuro: el fondo, las tres
# manchas y el acento. Ninguno es verde ni rojo, que aquí dicen si ganas o pierdes.
MORADO = "#6d4aff"  # el de siempre, que no lleva paleta
PALETAS = {
    "azul": (
        ("#eff4fc", "#a9ccff", "#a5e6ea", "#d3c4ff", "#1c64d8"),
        ("#0a0f1a", "#143a7a", "#0b5560", "#3a2a70", "#7fb0ff"),
    ),
    "turquesa": (
        ("#edf7f7", "#9be3e0", "#b5d4ff", "#ffe0a8", "#0a7480"),
        ("#091214", "#0c5a5e", "#183f74", "#5c4a1a", "#5fd0da"),
    ),
    "rosa": (
        ("#fcf0f6", "#ffb9dc", "#cdbdff", "#ffd3b0", "#b82a86"),
        ("#150b13", "#7a1f5c", "#3b2a80", "#6b3a22", "#f48fcb"),
    ),
    "grafito": (
        ("#f2f3f5", "#cfd5df", "#dcd9d2", "#d5dbe6", "#465266"),
        ("#0e1013", "#2a313c", "#33302a", "#262d3a", "#a9b6c9"),
    ),
}


def _regla_paleta(selector: str, tonos: tuple[str, ...], oscuro: bool) -> str:
    fondo, uno, dos, tres, acento = tonos
    if oscuro:
        resto = f"--vidrio: color-mix(in srgb, {fondo} 90%, {acento});"
    else:
        resto = (
            "--sombra: 0 10px 40px -12px "
            "color-mix(in srgb, var(--acento) 25%, transparent);"
        )
    return (
        f"{selector} {{ --fondo: {fondo}; --mancha-1: {uno}; --mancha-2: {dos}; "
        f"--mancha-3: {tres}; --acento: {acento}; --brillo: {acento}; "
        f"--acento-fondo: color-mix(in srgb, {acento} {16 if oscuro else 12}%, "
        f"transparent); {resto} }}\n"
    )


def css_paletas() -> str:
    """Solo en pantalla: en papel manda el blanco."""
    reglas = []
    for nombre, (claro, oscuro) in PALETAS.items():
        esta = f'[data-paleta="{nombre}"]'
        reglas += [
            _regla_paleta(f":root{esta}", claro, False),
            "@media (prefers-color-scheme: dark) { "
            + _regla_paleta(f':root:not([data-tema="claro"]){esta}', oscuro, True)
            + "}\n",
            _regla_paleta(f':root[data-tema="oscuro"]{esta}', oscuro, True),
        ]
    return f"@media screen {{\n{''.join(reglas)}}}"


def _botones_paleta() -> str:
    tonos = {"": ("morado", MORADO)}
    tonos |= {n: (n, claro[-1]) for n, (claro, _) in PALETAS.items()}
    botones = "".join(
        f'<button type="button" data-color="{clave}" style="--muestra:{tono}" '
        f'aria-label="{nombre}" title="{nombre.capitalize()}" '
        f'aria-pressed="{"false" if clave else "true"}"></button>'
        for clave, (nombre, tono) in tonos.items()
    )
    return (
        '<div class="paletas" role="group" aria-label="Color del panel">'
        f"{botones}</div>"
    )


def con_tema(css: str) -> str:
    """El oscuro va dos veces: por el sistema, salvo que hayas elegido claro con
    el botón, y a mano aunque el sistema vaya en claro."""
    return css.replace(
        "__OSCURO__",
        "@media (prefers-color-scheme: dark) {\n"
        f':root:not([data-tema="claro"]) {{{OSCURO}}}\n}}\n'
        f':root[data-tema="oscuro"] {{{OSCURO}  color-scheme: dark;\n}}\n'
        ':root[data-tema="claro"] { color-scheme: light; }\n' + css_paletas(),
    )


PLEGADAS = "panel-plegadas"
ORDEN = "panel-tarjetas"
FIESTA = "panel-fiesta"
# Si has quitado la nieve de Navidad.
NIEVE = "panel-sin-nieve"
COLORES = "panel-colores"
VISTA = "panel-vista"
MEDIAS = "panel-medias"
# De qué va el color del mosaico.
TINTE = "panel-mosaico"
FILTRO = "panel-filtro"
FILTRO_ALERTAS = "panel-filtro-alertas"
# Las que has fijado arriba en lo que vigilas.
ESTRELLAS = "panel-estrellas"
PALETA = "panel-paleta"
COMPACTO = "panel-compacto"
LETRA = "panel-letra"
# En qué va el total de arriba.
TOTAL = "panel-total"
FUERA = "panel-fuera"
# Las que has hecho anchas o estrechas: «riesgo-2 metido-1».
ANCHOS = "panel-anchos"
APARTADO = "panel-apartado"
# Las tarjetas que se pliegan. Van con nombre: la regla de CSS de cada una sale de aquí.
PLEGABLES = (
    "grafica",
    "cartera",
    "mosaico",
    "correlacion",
    "calendario",
    "histograma",
    "vigilo",
    "alertas",
    "movimientos",
    "historia",
    "fechas",
    "tesis",
    "prediccion",
    "simulador",
    "conversor",
    "proxima",
    "abanico",
    "banco",
    "contrabtc",
    "inflacion",
    "anual",
    "equilibrio",
    "gratis",
    "fantasma",
    "salirse",
    "lotes",
    "ahorrar",
    "plan",
    "dura",
    "compras",
    "podio",
    "vendido",
    "kelly",
    "emociones",
    "metido",
    "juntado",
    "dominio",
    "miedo",
    "riesgo",
    "meneo",
    "bajo",
    "apilada",
    "cascada",
    "comparar",
    "mapa",
    "semana",
)
# El de la cabecera de cada una, distinto en todas. En CSS y no en el título: el
# buscador y los lectores de pantalla siguen leyendo solo el nombre.
ICONOS = {
    "grafica": "📈",
    "cartera": "💼",
    "mosaico": "🖼️",
    "correlacion": "🔗",
    "calendario": "🗓️",
    "histograma": "📊",
    "vigilo": "🔭",
    "alertas": "🔔",
    "movimientos": "🛍️",
    "historia": "📖",
    "fechas": "📅",
    "tesis": "🧠",
    "prediccion": "🔮",
    "simulador": "🎛️",
    "conversor": "💱",
    "proxima": "⏭️",
    "abanico": "🌈",
    "banco": "🏦",
    "contrabtc": "🥊",
    "inflacion": "🥖",
    "anual": "🎆",
    "equilibrio": "⚖️",
    "gratis": "🎁",
    "fantasma": "👻",
    "salirse": "🚪",
    "lotes": "📦",
    "ahorrar": "🐷",
    "plan": "🏁",
    "dura": "⏳",
    "compras": "🎯",
    "podio": "🏆",
    "vendido": "👋",
    "kelly": "🎲",
    "emociones": "🎭",
    "metido": "💶",
    "juntado": "🧱",
    "dominio": "👑",
    "miedo": "😱",
    "riesgo": "🧯",
    "meneo": "🎢",
    "bajo": "🏔️",
    "apilada": "🍰",
    "cascada": "🌊",
    "comparar": "🏎️",
    "mapa": "🕰️",
    "semana": "☀️",
}
# En qué botón sale cada una. Todas tienen que estar en alguno, y solo en uno.
APARTADOS = {
    "cartera": (
        "💼 Cartera",
        [
            "anual",
            "grafica",
            "cartera",
            "mosaico",
            "calendario",
            "histograma",
            "abanico",
            "riesgo",
            "meneo",
            "banco",
            "contrabtc",
            "inflacion",
            "bajo",
            "apilada",
            "cascada",
            "historia",
            "fechas",
        ],
    ),
    "mercado": (
        "🔭 Mercado",
        [
            "vigilo",
            "alertas",
            "comparar",
            "correlacion",
            "mapa",
            "semana",
            "dominio",
            "miedo",
            "salirse",
            "prediccion",
        ],
    ),
    "compras": (
        "🛒 Compras",
        [
            "movimientos",
            "metido",
            "juntado",
            "compras",
            "podio",
            "vendido",
            "kelly",
            "emociones",
            "tesis",
            "fantasma",
        ],
    ),
    "hacienda": ("🧾 Hacienda", ["lotes", "ahorrar"]),
    "cuentas": (
        "🧮 Cuentas",
        ["simulador", "conversor", "proxima", "plan", "dura", "equilibrio", "gratis"],
    ),
}
CSS = con_tema(CSS.replace("__GRANO__", GRANO))
# Una regla por tarjeta: CSS no sabe mirar si una lista contiene el nombre de otra.
# Plegada se queda el título, y lo que va junto (tramos, CSV) también se va.
CSS += "".join(f'[data-tarjeta="{k}"] {{ --icono: "{i}"; }}' for k, i in ICONOS.items())
_PLEGADA = 'html:not(.buscando, .en-tele)[data-plegadas~="{k}"] [data-tarjeta="{k}"]'
CSS += "".join(
    f"{_PLEGADA.format(k=k)} > :not(h2, .tarjeta__cabeza),"
    f"{_PLEGADA.format(k=k)} .tarjeta__cabeza > :not(h2) {{ display: none; }}"
    f"{_PLEGADA.format(k=k)} h2,"
    f"{_PLEGADA.format(k=k)} .tarjeta__cabeza {{ margin-bottom: 0; }}"
    for k in PLEGABLES
)

_SIN_APARTAR = 'html:not(.buscando, .en-tele)[data-apartado="{a}"]'
CSS += "".join(
    f"{_SIN_APARTAR.format(a=a)} [data-tarjeta]:not("
    + ", ".join(f'[data-tarjeta="{k}"]' for k in suyas)
    + ") { display: none; }"
    for a, (_, suyas) in APARTADOS.items()
)

# Todas las letras de una vez, y solo las letras: con zoom crecerían también los
# huecos y el cursor de las gráficas se descuadraría.
CSS = re.sub(
    r"(font(?:-size)?: (?:\d{3} )?)(\d+(?:\.\d+)?px)",
    r"\1calc(\2 * var(--letra, 1))",
    CSS,
)
CSS += ":root[data-letra] { --letra: 1.2; }"
# Encima de cada barra no caben más grandes: en el móvil se pisarían.
CSS += ".metes b { --letra: 1; }"

CLAVE = "panel-oculto"
# Que se tapen solas, y los minutos sin tocar nada que esperan.
SOLO = "panel-solo"
MINUTOS_SOLO = 5
TEMA = "panel-tema"
# Lo último que elegiste en los botones, para abrir igual la próxima vez.
RECORDADOS = ("tramo", "orden", "vigilo")

# Esconde las que has quitado con 🧩, y su botón de la barra del móvil. Es una hoja
# de estilos suelta, y no una clase en cada una, para que el refresco no las traiga.
PONER_FUERA = """
function ponerFuera(lista) {
  var hoja = document.getElementById('fuera');
  if (!hoja) {
    hoja = document.createElement('style');
    hoja.id = 'fuera';
    document.head.appendChild(hoja);
  }
  document.documentElement.dataset.fuera = lista.join(' ');
  hoja.textContent = lista.map(function (k) {
    return 'html:not(.buscando, .en-tele) [data-tarjeta="' + k + '"],' +
      '[data-salto="' + k + '"] { display: none !important; }';
  }).join('');
}"""

# En el móvil todas van a lo ancho, y en la tele solo hay una.
PONER_ANCHOS = """
function ponerAnchos(lista) {
  var hoja = document.getElementById('anchos');
  if (!hoja) {
    hoja = document.createElement('style');
    hoja.id = 'anchos';
    document.head.appendChild(hoja);
  }
  document.documentElement.dataset.anchos = lista.join(' ');
  hoja.textContent = '@media (min-width: 761px) {' + lista.map(function (v) {
    var k = v.split('-');
    return 'html:not(.en-tele) .panel > .tarjeta[data-tarjeta="' + k[0] + '"] ' +
      '{ grid-column: span ' + (k[1] === '2' ? 2 : 1) + '; }';
  }).join('') + '}';
}"""

# Va en el <head> para que al recargar no asomen las cifras antes de taparlas.
# Cuándo amanece y se pone el sol en España, más o menos: con horas fijas, en junio
# sería de noche con sol.
PONER_HORA = """
function ponerHora(ahora) {
  var dia = (ahora - new Date(ahora.getFullYear(), 0, 1)) / 864e5;
  var invierno = Math.cos((dia + 10) / 365 * 2 * Math.PI);
  var sale = 7.7 + 0.95 * invierno, pone = 19.8 - 1.95 * invierno;
  var h = ahora.getHours() + ahora.getMinutes() / 60;
  var hora = h < sale - 1 || h >= pone + 1 ? 'noche'
    : h < sale + 1 ? 'amanecer' : h >= pone - 1 ? 'atardecer' : '';
  if (hora) document.documentElement.dataset.hora = hora;
  else delete document.documentElement.dataset.hora;
}
ponerHora(new Date());
"""

ANTES = (
    f"if (localStorage.getItem('{CLAVE}') === '1') "
    "document.documentElement.classList.add('oculto');"
    # El tema también aquí: si esperara al final, asomaría un instante el otro.
    f"var tema = localStorage.getItem('{TEMA}');"
    "if (tema) document.documentElement.dataset.tema = tema;"
    f"if (localStorage.getItem('{COMPACTO}')) "
    "document.documentElement.dataset.compacto = '1';"
    f"if (localStorage.getItem('{LETRA}')) "
    "document.documentElement.dataset.letra = '1';"
    f"if (localStorage.getItem('{COLORES}')) "
    "document.documentElement.dataset.colores = 'daltonico';"
    f"if (localStorage.getItem('{NIEVE}')) "
    "document.documentElement.dataset.nieve = 'no';"
    f"var paleta = localStorage.getItem('{PALETA}');"
    "if (paleta) document.documentElement.dataset.paleta = paleta;"
    # Las plegadas, también antes de pintar: si no, se verían abrirse y cerrarse.
    f"var plegadas = localStorage.getItem('{PLEGADAS}');"
    "if (plegadas) document.documentElement.dataset.plegadas = plegadas;"
    f"{PONER_HORA}"
    f"{PONER_FUERA}"
    f"var fuera = localStorage.getItem('{FUERA}');"
    "if (fuera) ponerFuera(fuera.split(' '));"
    f"{PONER_ANCHOS}"
    f"var anchos = localStorage.getItem('{ANCHOS}');"
    "if (anchos) ponerAnchos(anchos.split(' '));"
    f"var apartado = localStorage.getItem('{APARTADO}');"
    "if (apartado) document.documentElement.dataset.apartado = apartado;"
    f"if (localStorage.getItem('{VISTA}') === 'velas') "
    "document.documentElement.dataset.vista = 'velas';"
    f"if (localStorage.getItem('{MEDIAS}') === 'no') "
    "document.documentElement.dataset.medias = 'no';"
    f"if (localStorage.getItem('{TINTE}') === 'gano') "
    "document.documentElement.dataset.mosaico = 'gano';"
    # Antes las tarjetas se guardaban en panel-orden, que es el de la cartera: si lo
    # que hay ahí son tarjetas, a su sitio nuevo.
    "var orden = localStorage.getItem('panel-orden');"
    f"if (orden && {list(ORDENES)}.indexOf(orden) < 0) {{"
    f"if (!localStorage.getItem('{ORDEN}')) localStorage.setItem('{ORDEN}', orden);"
    "localStorage.removeItem('panel-orden');"
    "}"
    # El tramo y el orden van en la dirección. Si entras sin ellos (la app del
    # móvil abre siempre igual), los pongo yo antes de que se vea nada; si la
    # dirección ya los trae, mandan esos.
    "(function () {"
    "var url = new URL(location.href), falta = false;"
    f"{list(RECORDADOS)}.forEach(function (k) {{"
    "var v = localStorage.getItem('panel-' + k);"
    "if (v && !url.searchParams.has(k)) { url.searchParams.set(k, v); falta = true; }"
    "});"
    "if (falta) location.replace(url);"
    "})();"
    # La clave va también al manifiesto, para que la app instalada abra con ella.
    "if (location.search) document.querySelector('link[rel=manifest]').href = "
    "'manifest.webmanifest' + location.search;"
)

# Lo que se lleva a otro dispositivo. Ni las cifras tapadas ni los avisos: eso lo
# decides en cada uno.
AJUSTES = (
    *(f"panel-{k}" for k in RECORDADOS),
    TEMA,
    PALETA,
    COLORES,
    COMPACTO,
    LETRA,
    ORDEN,
    FUERA,
    ANCHOS,
    APARTADO,
    PLEGADAS,
    VISTA,
    MEDIAS,
    TINTE,
    FILTRO,
    FILTRO_ALERTAS,
    ESTRELLAS,
    TOTAL,
    NIEVE,
)

# La marca que pone sw.js a la copia guardada, para que la página lo diga.
SIN_CONEXION = "data-sin-conexion"

# Los botones con fondo que echan una onda al tocarlos con el dedo. Los que son
# texto subrayado del pie no: ahí una mancha quedaría rara.
CON_ONDA = (
    ".ojo, .copiar, .campana, .tema, .lupa, .compacto, .elegir, .tele, "
    ".tramo, .orden, .tinte, .vista, .ver-medias, .filtro, .repetir, .png, .apartado, "
    ".descargar, .saltos a"
)

JS = f"""
(function () {{
  var cada = {REFRESCO} * 1000;
  // Solo en la página de siempre: la de Telegram va con sesión y caduca.
  if ('serviceWorker' in navigator && location.pathname === '/') {{
    navigator.serviceWorker.register('sw.js').catch(function () {{}});
  }}
  // Sin el panel encendido: lo de arriba deja de decir "hace 2 min", que mentiría.
  function sinConexion() {{
    var texto = document.querySelector('.estado__texto');
    var estado = document.querySelector('.estado');
    if (!texto || !estado) return;
    var hora = texto.querySelector('time');
    var cuando = hora ? new Date(hora.getAttribute('datetime')) : null;
    estado.classList.remove('estado--vivo', 'estado--cargando');
    estado.classList.add('estado--parado', 'estado--sin-conexion');
    texto.textContent = 'Sin conexión con el panel' + (cuando ?
      ': precios del ' + cuando.toLocaleString('es-ES', {{
        day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'
      }}) : '');
  }}
  if (document.documentElement.hasAttribute('{SIN_CONEXION}')) sinConexion();
  var titulo = document.title;
  function oculto() {{ return localStorage.getItem('{CLAVE}') === '1'; }}
  // Un toque en la mano al hacer algo con el dedo. Solo en Android: Safari no deja
  // vibrar a una web, y ahí no pasa nada.
  var VIBRA = {{ coge: 12, hueco: 6, suelta: 18, pliega: 8, error: [40, 50, 40],
    fiesta: [30, 60, 30, 60, 90] }};
  function vibrar(que) {{
    if (!navigator.vibrate) return;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    navigator.vibrate(VIBRA[que]);
  }}
  // Con el teclado, para no pasar por los nueve botones de arriba. Sin JS va a la
  // gráfica; con JS, a la primera que veas, que la gráfica se puede quitar.
  document.querySelector('.saltar').addEventListener('click', function (e) {{
    var t = [].find.call(document.querySelectorAll('main .tarjeta[data-tarjeta]'),
      function (x) {{ return x.getClientRects().length > 0; }});
    if (!t) return;
    e.preventDefault();
    t.setAttribute('tabindex', '-1');
    t.focus({{ preventScroll: true }});
    var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    t.scrollIntoView({{ block: 'start', behavior: quieto ? 'auto' : 'smooth' }});
  }});
  // Solo con el dedo: con ratón ya está el :hover, y una mancha por clic cansa.
  document.addEventListener('pointerdown', function (e) {{
    if (e.pointerType !== 'touch') return;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var boton = e.target.closest('{CON_ONDA}');
    if (!boton) return;
    var r = boton.getBoundingClientRect();
    var lado = Math.max(r.width, r.height) * 2.2;
    var onda = document.createElement('span');
    onda.className = 'onda';
    onda.setAttribute('aria-hidden', 'true');
    onda.style.cssText = 'width:' + lado + 'px;height:' + lado + 'px;left:' +
      (e.clientX - r.left - lado / 2) + 'px;top:' + (e.clientY - r.top - lado / 2) +
      'px';
    boton.classList.add('con-onda');
    boton.appendChild(onda);
    onda.addEventListener('animationend', function () {{ onda.remove(); }});
  }});
  // Dónde está cada deslizador (-1 a 1). Fuera de <main> a propósito: el refresco
  // de cada minuto cambia la página entera y no quiero que te los devuelva a cero.
  var sim = {{}};
  function simular() {{
    var sec = document.querySelector('[data-sim]');
    if (!sec) return;
    var d = JSON.parse(sec.dataset.sim);
    var tapado = oculto();
    function dinero(v) {{
      if (tapado) return '•••';
      var p = Math.abs(v).toFixed(2).split('.');
      var entero = p[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.');
      return (v < 0 ? '-' : '') + d.simbolo + entero + ',' + p[1];
    }}
    function pct(x) {{
      var t = Math.abs(x) < 0.5 ? '0' : (x > 0 ? '+' : '') + x.toFixed(0);
      return t.replace('.', ',') + ' %';
    }}
    function tono(el, x) {{
      el.classList.toggle('num--sube', x >= 0.5);
      el.classList.toggle('num--baja', x <= -0.5);
    }}
    function poner(id, pos) {{
      var input = sec.querySelector('input[data-id="' + id + '"]');
      if (!input) return;
      // Con una beta alta se sale del deslizador: la barra se queda en el tope
      // pero el % es el de verdad.
      input.value = Math.max(-1, Math.min(1, pos));
      var cambio = (Math.pow(d.tope, pos) - 1) * 100;
      var etiqueta = input.parentNode.querySelector('.sim__pct');
      etiqueta.textContent = pct(cambio);
      tono(etiqueta, cambio);
    }}
    var hoy = 0, total = 0, movido = false;
    d.monedas.forEach(function (m) {{
      var pos = sim[m.id] || 0;
      if (pos) movido = true;
      var precio = m.precio * Math.pow(d.tope, pos);
      hoy += m.cantidad * m.precio;
      total += m.cantidad * precio;
      poner(m.id, pos);
      var el = sec.querySelector('[data-precio="' + m.id + '"]');
      el.textContent = dinero(precio);
      tono(el, (precio / m.precio - 1) * 100);
    }});
    poner('*', sim['*'] || 0);
    poner('arrastre', sim.arrastre || 0);
    var dif = (total / hoy - 1) * 100;
    sec.querySelector('.sim__total').textContent = dinero(total);
    var difEl = sec.querySelector('.sim__dif');
    difEl.textContent = movido
      ? (tapado ? '' : dinero(total - hoy) + ' · ') + pct(dif) + ' sobre hoy'
      : 'lo mismo que hoy';
    tono(difEl, dif);
    var ganancia = sec.querySelector('.sim__ganancia');
    if (ganancia) {{
      var g = total - d.invertido;
      ganancia.textContent = dinero(g);
      tono(ganancia, g);
      sec.querySelector('.sim__gpct').textContent = pct(g / d.invertido * 100);
    }}
    var hacienda = sec.querySelector('.sim__hacienda');
    if (hacienda) {{
      // Lo mismo que impuestos.por_tramos(). Vendiéndolo todo, lo que costó es
      // justo lo invertido: no hace falta el FIFO.
      var base = Math.max(0, total - d.invertido), cuota = 0, desde = 0;
      d.tramos.forEach(function (t) {{
        var hasta = t[0] === null ? Infinity : t[0];
        if (base <= desde) return;
        cuota += (Math.min(base, hasta) - desde) * t[1] / 100;
        desde = hasta;
      }});
      hacienda.textContent = dinero(cuota);
      sec.querySelector('.sim__tipo').textContent = base > 0
        ? 'un ' + (cuota / base * 100).toFixed(1).replace('.', ',') +
          ' % de lo ganado'
        : 'sin ganancia, nada';
    }}
    sec.querySelector('.sim__volver').hidden = !movido;
  }}
  // Como el simulador: fuera de <main>, para que el refresco no lo devuelva al
  // principio mientras juegas con él.
  var plan = {{}};
  var MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio',
    'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  function cuanto(dias) {{
    // Lo mismo que plan.cuanto().
    if (dias < 60) {{
      var semanas = Math.round(dias / 7);
      if (semanas < 2) return dias === 1 ? '1 día' : dias + ' días';
      return semanas + ' semanas';
    }}
    var total = Math.round(dias / 30.4), años = Math.floor(total / 12);
    var meses = total % 12, trozos = [];
    if (años) trozos.push(años === 1 ? '1 año' : años + ' años');
    if (meses) trozos.push(meses === 1 ? '1 mes' : meses + ' meses');
    return trozos.join(' y ');
  }}
  function calcularPlan() {{
    var sec = document.querySelector('[data-plan]');
    if (!sec) return;
    var d = JSON.parse(sec.dataset.plan);
    var tapado = oculto();
    function dinero(v) {{
      if (tapado) return '•••';
      var p = Math.abs(v).toFixed(0);
      return (v < 0 ? '-' : '') + d.simbolo +
        p.replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.');
    }}
    ['meta', 'aporte', 'anual'].forEach(function (k) {{
      if (k in plan) sec.querySelector('[data-plan-campo="' + k + '"]').value = plan[k];
    }});
    var meta = parseFloat(sec.querySelector('[data-plan-campo="meta"]').value) || 0;
    var aporte = parseFloat(sec.querySelector('[data-plan-campo="aporte"]').value);
    var anual = parseFloat(sec.querySelector('[data-plan-campo="anual"]').value);
    sec.querySelector('[data-plan-ver="aporte"]').textContent = dinero(aporte);
    sec.querySelector('[data-plan-ver="anual"]').textContent = anual + ' %';
    // Lo mismo que plan.calcular() con frecuencia mensual: primero crece lo que
    // hay y luego entra lo del mes.
    var tramo = Math.pow(1 + anual / 100, 1 / 12) - 1;
    var valor = d.inicio, veces = 0, llega = true;
    while (valor < meta) {{
      if (veces >= d.max_meses || (!aporte && !tramo)) {{ llega = false; break; }}
      valor = valor * (1 + tramo) + aporte;
      veces++;
    }}
    var dice = sec.querySelector('.plan__dice');
    var metido = veces * aporte, rinde = Math.max(0, valor - d.inicio - metido);
    if (!meta) {{
      dice.textContent = 'Pon a cuánto quieres llegar.';
    }} else if (d.inicio >= meta) {{
      dice.textContent = 'Ya has llegado: tu cartera vale ' + dinero(d.inicio) + '.';
    }} else if (!llega) {{
      dice.textContent = aporte || tramo
        ? 'Así no llegas en 100 años. Prueba a meter más.'
        : 'Sin meter nada ni que dé nada, no llegas nunca.';
    }} else {{
      var dias = veces * 30, cuando = new Date(Date.now() + dias * 864e5);
      dice.textContent = 'Llegas en ' + cuanto(dias) + ', hacia ' +
        MESES[cuando.getMonth()] + ' de ' + cuando.getFullYear() + '.';
    }}
    var fin = llega ? valor : d.inicio;
    var partes = {{
      tienes: d.inicio, metes: llega ? metido : 0, rinde: llega ? rinde : 0
    }};
    Object.keys(partes).forEach(function (k) {{
      var trozo = sec.querySelector('.plan__trozo--' + k);
      trozo.style.flexGrow = fin ? partes[k] / fin : 0;
      sec.querySelector('.plan__leyenda--' + k + ' b').textContent = dinero(partes[k]);
    }});
  }}
  var dura = {{}};
  function calcularDura() {{
    var sec = document.querySelector('[data-dura]');
    if (!sec) return;
    var d = JSON.parse(sec.dataset.dura), tapado = oculto();
    function dinero(v) {{
      return tapado ? '•••' : d.simbolo + escribirCifra(v, v < 100 && v % 1 ? 2 : 0);
    }}
    function campo(k) {{
      var el = sec.querySelector('[data-dura-campo="' + k + '"]');
      if (k in dura) el.value = dura[k];
      return parseFloat(el.value);
    }}
    var saca = campo('saca'), anual = campo('anual');
    sec.querySelector('[data-dura-ver="saca"]').textContent = dinero(saca);
    sec.querySelector('[data-dura-ver="anual"]').textContent = anual + ' %';
    // Lo mismo que plan.aguanta() con frecuencia mensual: primero sacas y luego
    // crece lo que queda.
    var tramo = Math.pow(1 + anual / 100, 1 / 12) - 1;
    var valor = d.inicio, veces = 0, curva = [valor];
    while (valor >= saca - 0.005 && veces < d.max_meses) {{
      valor = (valor - saca) * (1 + tramo);
      curva.push(valor);
      veces++;
    }}
    var siempre = veces >= d.max_meses;
    var sacado = veces * saca + (valor >= 0.01 ? valor : 0);
    // Si no se acaba nunca, con treinta años ya se ve hacia dónde va.
    if (siempre) curva = curva.slice(0, 361);
    var cuando = new Date(Date.now() + (curva.length - 1) * 30 * 864e5);
    var fecha = MESES[cuando.getMonth()] + ' de ' + cuando.getFullYear();
    sec.querySelector('.plan__dice').textContent = siempre
      ? 'Te dura más de 100 años.'
      : 'Te dura ' + cuanto(veces * 30) + ', hasta ' + fecha + '.';
    var techo = Math.max.apply(null, curva);
    var trazo = curva.map(function (v, i) {{
      return (i ? 'L' : 'M') + (i / (curva.length - 1) * {ANCHO}).toFixed(1) + ',' +
        (100 - Math.max(0, v) / techo * 100).toFixed(1);
    }}).join(' ');
    sec.querySelector('.dura__linea').setAttribute('d', trazo);
    sec.querySelector('.dura__area').setAttribute('d',
      trazo + ' L{ANCHO},100 L0,100 Z');
    sec.querySelector('.dura__pie').lastElementChild.textContent = fecha;

    var mas = siempre ? '' : 'En total sacarías ' + dinero(Math.round(sacado)) + '. ';
    var años = siempre ? 0 : [5, 10, 20, 30].find(function (n) {{
      return veces < n * 12;
    }});
    if (años) {{
      // plan.para_que_dure().
      var n = años * 12;
      var tope = tramo
        ? d.inicio * tramo / (1 - Math.pow(1 + tramo, -n)) / (1 + tramo)
        : d.inicio / n;
      mas += 'Para que te dure ' + años + ' años, como mucho ' +
        dinero(Math.floor(tope)) + ' al mes.';
    }}
    sec.querySelector('.dura__mas').textContent = mas;
  }}
  document.addEventListener('input', function (e) {{
    var campo = e.target.dataset && e.target.dataset.duraCampo;
    if (!campo) return;
    dura[campo] = e.target.value;
    calcularDura();
  }});
  var proxima = null;
  function calcularProxima() {{
    var sec = document.querySelector('[data-proxima]');
    if (!sec) return;
    var d = JSON.parse(sec.dataset.proxima), tapado = oculto();
    var input = sec.querySelector('[data-proxima-dinero]');
    if (proxima === null) proxima = parseFloat(input.value);
    input.value = proxima;
    function dinero(v, dec) {{
      return tapado ? '•••' : d.simbolo + escribirCifra(v, dec);
    }}
    function pct(v) {{ return v.toFixed(1).replace('.', ','); }}
    // Lo mismo que rebalanceo._rellenar(): primero la que más lejos está de lo suyo
    // y, cuando llega a la altura de la siguiente, las dos.
    function rellenar(cuales) {{
      var orden = cuales.slice().sort(function (a, b) {{
        return a.valor / a.objetivo - b.valor / b.objetivo;
      }});
      var valor = 0, peso = 0, nivel = 0, dentro = [];
      orden.every(function (m) {{
        if (dentro.length && m.valor / m.objetivo >= nivel) return false;
        dentro.push(m);
        valor += m.valor;
        peso += m.objetivo;
        nivel = (valor + proxima) / peso;
        return true;
      }});
      d.monedas.forEach(function (m) {{
        m.mete = dentro.indexOf(m) < 0 ? 0 : nivel * m.objetivo - m.valor;
      }});
      return dentro;
    }}
    var quieres = d.monedas.filter(function (m) {{ return m.objetivo > 0; }});
    var dentro = rellenar(quieres);
    var gordas = dentro.filter(function (m) {{ return m.mete >= proxima * d.migaja; }});
    if (gordas.length < dentro.length) rellenar(gordas);

    var total = 0, suma = 0, techo = 0;
    d.monedas.forEach(function (m) {{ total += m.valor; suma += m.objetivo; }});
    d.monedas.forEach(function (m) {{
      m.ahora = m.valor / total * 100;
      m.queda = (m.valor + m.mete) / (total + proxima) * 100;
      techo = Math.max(techo, m.ahora, m.objetivo);
    }});
    // Con sitio de sobra, para que la barra no baile de escala al mover el dinero.
    techo = Math.min(100, techo * 1.1);
    sec.querySelector('[data-proxima-ver]').textContent = dinero(proxima, 0);
    sec.querySelectorAll('.proxima__fila').forEach(function (fila, i) {{
      var m = d.monedas[i], partes = fila.querySelectorAll('.proxima__barra > *');
      var tenia = m.valor / (total + proxima) * 100;
      partes[0].style.width = tenia / techo * 100 + '%';
      partes[1].style.width = (m.queda - tenia) / techo * 100 + '%';
      partes[2].style.left = m.objetivo / techo * 100 + '%';
      partes[2].hidden = !m.objetivo;
      fila.classList.toggle('proxima__fila--quieta', !m.mete);
      fila.querySelector('b').textContent = m.mete ? dinero(m.mete, 2) : '—';
      var cuanta = m.mete && m.precio && !tapado
        ? ' · ' + (m.mete / m.precio).toLocaleString('es-ES',
          {{ maximumSignificantDigits: 5 }}) + ' uds.' : '';
      fila.querySelector('small').textContent = 'del ' + pct(m.ahora) + ' al ' +
        pct(m.queda) + ' %, ' +
        (m.objetivo ? 'quieres ' + pct(m.objetivo) + ' %' : 'no está en tu reparto') +
        cuanta;
    }});

    // Lo de rebalanceo.para_clavarlo().
    var sobra = d.monedas.some(function (m) {{ return m.valor && !m.objetivo; }});
    var hasta = Math.max.apply(null, quieres.map(function (m) {{
      return m.valor / m.objetivo;
    }}));
    var clavarlo = hasta * suma - total;
    sec.querySelector('.proxima__dice').textContent = sobra
      ? 'Tienes alguna fuera de tu reparto: solo comprando no se va, pero pesa menos.'
      : clavarlo <= proxima + 0.01 ? 'Con esto te quedas justo en tu reparto.'
      : 'Para dejarlo clavado sin vender harían falta ' + dinero(clavarlo, 0) + '.';
  }}
  document.addEventListener('input', function (e) {{
    if (!e.target.matches || !e.target.matches('[data-proxima-dinero]')) return;
    proxima = parseFloat(e.target.value);
    calcularProxima();
  }});
  // Lo último que has escrito y en qué lado: el otro sale con el precio nuevo.
  var conv = {{ lado: 'dinero', texto: null, cual: null }};
  // Lo mismo que puntuales.numero(): 1.500 son mil quinientos y 0.005, lo que pone.
  function leerNumero(t) {{
    t = t.replace(/[\\s€$£]/g, '');
    if (t.indexOf(',') >= 0) t = t.replace(/\\./g, '').replace(',', '.');
    else if (/^[1-9]\\d{{0,2}}(\\.\\d{{3}})+$/.test(t)) t = t.replace(/\\./g, '');
    return /^(\\d+\\.?\\d*|\\.\\d+)$/.test(t) ? parseFloat(t) : null;
  }}
  function convertir() {{
    var sec = document.querySelector('[data-conversor]');
    if (!sec) return;
    var campos = {{}};
    sec.querySelectorAll('[data-conv]').forEach(function (c) {{
      campos[c.dataset.conv] = c;
    }});
    if (conv.texto === null) conv.texto = campos.dinero.value;
    var opciones = Array.from(campos.cual.options);
    // Si la has dejado de vigilar, ya no está en la lista: se queda la primera.
    if (opciones.some(function (o) {{ return o.value === conv.cual; }})) {{
      campos.cual.value = conv.cual;
    }}
    var elegida = campos.cual.selectedOptions[0];
    var precio = parseFloat(elegida.dataset.cuesta), n = leerNumero(conv.texto);
    var otro = conv.lado === 'dinero' ? 'cantidad' : 'dinero';
    if (campos[conv.lado].value !== conv.texto) campos[conv.lado].value = conv.texto;
    campos[conv.lado].classList.toggle('conversor__mal', n === null && !!conv.texto);
    campos[otro].classList.remove('conversor__mal');
    function dinero(v) {{
      return v && v < 1
        ? v.toLocaleString('es-ES', {{ maximumSignificantDigits: 4 }})
        : escribirCifra(v, 2);
    }}
    function cantidad(v) {{
      return v.toLocaleString('es-ES',
        {{ maximumFractionDigits: v < 1 ? 8 : 6, useGrouping: 'always' }});
    }}
    var dice = sec.querySelector('.conversor__dice');
    if (n === null) {{
      campos[otro].value = '';
      dice.textContent = conv.texto ? 'Eso no es un número.' : 'Escribe una cifra.';
      return;
    }}
    var euros = conv.lado === 'dinero' ? n : n * precio;
    var cuanta = conv.lado === 'dinero' ? n / precio : n;
    campos[otro].value = otro === 'dinero' ? dinero(euros) : cantidad(cuanta);
    var simbolo = sec.dataset.conversor;
    dice.textContent = simbolo + dinero(euros) + ' son ' + cantidad(cuanta) + ' de ' +
      elegida.textContent + ', a ' + simbolo + dinero(precio) + ' cada una.';
  }}
  document.addEventListener('input', function (e) {{
    var campo = e.target.dataset && e.target.dataset.conv;
    if (!campo) return;
    if (campo === 'cual') conv.cual = e.target.value;
    else {{
      conv.lado = campo;
      conv.texto = e.target.value;
    }}
    convertir();
  }});
  // El refresco cambia el <main> entero: sin esto te quita el cursor a medio escribir.
  function dondeEscribes() {{
    var el = document.activeElement;
    if (!el || !el.dataset || !el.dataset.conv) return function () {{}};
    var cual = el.dataset.conv, desde = el.selectionStart, hasta = el.selectionEnd;
    return function () {{
      var nuevo = document.querySelector('[data-conv="' + cual + '"]');
      if (!nuevo) return;
      nuevo.focus({{ preventScroll: true }});
      if (nuevo.setSelectionRange) nuevo.setSelectionRange(desde, hasta);
    }};
  }}
  // Fuera de <main>, como el plan: el refresco no te devuelve al 3 %.
  var bancoTipo = null;
  function calcularBanco() {{
    var sec = document.querySelector('[data-banco]');
    if (!sec) return;
    var d = JSON.parse(sec.dataset.banco);
    var input = sec.querySelector('[data-banco-tipo]');
    if (bancoTipo === null) bancoTipo = parseFloat(input.value);
    input.value = bancoTipo;
    var tapado = oculto();
    function dinero(v) {{
      if (tapado) return '•••';
      var p = Math.abs(v).toFixed(0);
      return (v < 0 ? '-' : '') + d.simbolo +
        p.replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.');
    }}
    var deposito = 0, intereses = 0;
    d.flujos.forEach(function (f) {{
      var crece = Math.pow(1 + bancoTipo / 100, f[0]);
      deposito += f[1] * crece;
      intereses += f[1] * (crece - 1);
    }});
    // Si vendiste por más de lo que tendría, se queda a cero: no te debe nada.
    deposito = Math.max(deposito, 0);
    sec.querySelector('[data-banco-ver]').textContent =
      String(bancoTipo).replace('.', ',') + ' %';
    var tope = Math.max(d.vale, deposito) || 1;
    [['tuya', d.vale], ['deposito', deposito]].forEach(function (x) {{
      var fila = sec.querySelector('.banco__fila--' + x[0]);
      fila.querySelector('.banco__barra span').style.width = x[1] / tope * 100 + '%';
      fila.querySelector('b').textContent = dinero(x[1]);
    }});
    var dif = d.vale - deposito;
    var dice = sec.querySelector('.banco__dice');
    var pct = deposito > 0 ? Math.abs(dif / deposito * 100) : null;
    var cuanto = dinero(Math.abs(dif)) +
      (pct === null ? '' : ' (' + pct.toFixed(1).replace('.', ',') + ' %)');
    dice.className = 'banco__dice ' + (dif >= 0 ? 'num--sube' : 'num--baja');
    dice.textContent = dif >= 0
      ? 'Le gana al banco por ' + cuanto
      : 'El banco te habría dado ' + cuanto + ' más';
    sec.querySelector('.banco__fila--deposito').title =
      'De eso, ' + dinero(intereses) + ' serían intereses';
  }}
  document.addEventListener('input', function (e) {{
    if (!e.target.matches || !e.target.matches('[data-banco-tipo]')) return;
    bancoTipo = parseFloat(e.target.value);
    calcularBanco();
  }});
  document.addEventListener('input', function (e) {{
    var campo = e.target.dataset && e.target.dataset.planCampo;
    if (campo) {{
      plan[campo] = e.target.value;
      calcularPlan();
    }}
  }});
  document.addEventListener('input', function (e) {{
    var id = e.target.dataset && e.target.dataset.id;
    if (!id || !e.target.closest('[data-sim]')) return;
    var pos = parseFloat(e.target.value);
    if (id === 'arrastre') {{
      var d = JSON.parse(e.target.closest('[data-sim]').dataset.sim);
      var btc = Math.pow(d.tope, pos) - 1;
      sim = {{ arrastre: pos }};
      d.monedas.forEach(function (m) {{
        // Nada cae más de un 100 %: ahí el log da -Infinity y el precio, cero.
        var veces = Math.max(0, 1 + m.beta * btc);
        sim[m.id] = Math.log(veces) / Math.log(d.tope);
      }});
    }} else if (id === '*') {{
      // Mover "todas" las pone todas ahí; mover una suelta deja "todas" donde estaba.
      sim = {{ '*': pos }};
      JSON.parse(e.target.closest('[data-sim]').dataset.sim).monedas
        .forEach(function (m) {{ sim[m.id] = pos; }});
    }} else {{
      sim[id] = pos;
    }}
    simular();
  }});
  // Lo que escribe el JS en el total va de corrido: le vuelvo a separar los
  // céntimos, como los trae la página.
  function partirTotal(el) {{
    if (!el.closest('.total') || oculto()) return;
    // En bitcoin los decimales son la cifra: lo pequeño es el «BTC».
    var b = /^(.*)( BTC)$/.exec(el.textContent);
    var m = b ? [0, b[1], b[2], ''] : /^(.*)(,\\d+)(\\D*)$/.exec(el.textContent);
    if (!m) return;
    var cent = document.createElement('span');
    cent.className = 'total__cent';
    cent.textContent = m[2];
    el.replaceChildren(m[1], cent, m[3]);
  }}
  function enBtc() {{ return localStorage.getItem('{TOTAL}') === 'btc'; }}
  // Antes de tapar(), que es quien escribe la cifra (o los puntos).
  function pintarTotal() {{
    document.querySelectorAll('[data-en-btc]').forEach(function (p) {{
      var el = p.querySelector('.dinero'), boton = p.querySelector('.total__cambia');
      if (!('moneda' in el.dataset)) el.dataset.moneda = el.textContent;
      el.dataset.v = enBtc() ? p.dataset.enBtc : el.dataset.moneda;
      if (!boton) return;
      boton.setAttribute('aria-pressed', enBtc() ? 'true' : 'false');
      boton.title = enBtc() ? 'Verlo como siempre (B)' : 'Verlo en bitcoin (B)';
      // El botón enseña a lo que vas a cambiar, no en lo que estás.
      boton.querySelector('.total__moneda').textContent = enBtc()
        ? el.dataset.moneda.replace(/[-\\d.,\\s]/g, '') : '₿';
    }});
  }}
  function cambiarTotal() {{
    var el = document.querySelector('.total[data-en-btc] .dinero');
    if (!el) return;
    if (enBtc()) localStorage.removeItem('{TOTAL}');
    else localStorage.setItem('{TOTAL}', 'btc');
    pintarTotal();
    tapar();
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    el.animate(
      [{{ opacity: 0, transform: 'translateY(0.25em)' }}, {{ opacity: 1 }}],
      {{ duration: 260, easing: 'ease-out' }}
    );
  }}
  function tapar() {{
    var si = oculto();
    document.documentElement.classList.toggle('oculto', si);
    document.querySelectorAll('.dinero').forEach(function (el) {{
      if (!('v' in el.dataset)) el.dataset.v = el.textContent;
      el.textContent = si ? '•••' : el.dataset.v;
      partirTotal(el);
    }});
    document.title = si ? '••• · CryptoPriceTracker' : titulo;
    var dia = document.querySelector('.cal__dia--elegido');
    if (dia) {{
      dia.classList.remove('cal__dia--elegido');
      verDia(dia);
    }}
    var ojo = document.querySelector('.ojo');
    if (ojo) {{
      ojo.setAttribute('aria-pressed', si);
      ojo.title = (si ? 'Enseñar' : 'Ocultar') + ' cifras (O)';
      ojo.textContent = si ? '🙈' : '👁';
    }}
    simular();
    convertir();
    calcularProxima();
    calcularPlan();
    calcularDura();
    calcularBanco();
    pintarMedida();
  }}
  function copiarResumen(boton) {{
    var texto = oculto() ? boton.dataset.oculto : boton.dataset.texto;
    // En el móvil, la hoja de compartir: así va directo a WhatsApp. En el
    // ordenador, copiar, que su hoja de compartir no la usa nadie.
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {{
      navigator.share({{ text: texto }}).catch(function (e) {{
        // Cerrar la hoja sin elegir nada también llega aquí, y eso no es un fallo.
        if (e.name !== 'AbortError') alPortapapeles(boton, texto);
      }});
      return;
    }}
    alPortapapeles(boton, texto);
  }}
  // Sin € ni puntos de miles: así lo entienden el exchange, el Excel y el bot.
  function copiarPrecio(boton) {{
    var m = /\\d[\\d.]*(,\\d+)?/.exec(boton.textContent);
    if (!m) return;
    copiarTexto(boton, m[0].replace(/\\./g, ''));
  }}
  function copiarTexto(boton, texto) {{
    function hecho() {{ ponerBurbuja(boton, 'Copiado: ' + texto); }}
    function aMano() {{
      // Por http, como en el móvil de casa, no hay portapapeles del moderno.
      var caja = document.createElement('textarea');
      caja.value = texto;
      caja.style.cssText = 'position:fixed;top:0;opacity:0';
      document.body.appendChild(caja);
      caja.select();
      var va = document.execCommand('copy');
      caja.remove();
      boton.focus({{ preventScroll: true }});
      if (va) hecho();
      else temblar(boton);
    }}
    if (!navigator.clipboard) return aMano();
    navigator.clipboard.writeText(texto).then(hecho, aMano);
  }}
  // A cuánto está la altura que tocas, redondeado a lo que se distingue con el dedo:
  // nadie pone una alerta a 65.412,37.
  function precioEn(zona, y) {{
    var r = zona.getBoundingClientRect();
    var suelo = +zona.dataset.suelo, techo = +zona.dataset.techo;
    var parte = Math.min(Math.max((y - r.top) / r.height, 0), 1);
    var salto = Math.floor(Math.log10((techo - suelo) / 40));
    var paso = Math.pow(10, salto), decimales = Math.max(0, -salto);
    var v = Math.round((techo - parte * (techo - suelo)) / paso) * paso;
    return {{ parte: parte, valor: v, decimales: decimales }};
  }}
  function apuntar(zona, y) {{
    var p = precioEn(zona, y), mira = zona.querySelector('.mira');
    mira.style.top = p.parte * 100 + '%';
    mira.firstChild.textContent = '🔔 ' + zona.dataset.simbolo +
      p.valor.toLocaleString('es-ES', {{
        minimumFractionDigits: p.decimales, maximumFractionDigits: p.decimales,
        useGrouping: true
      }});
    mira.classList.add('mira--ve');
    return p;
  }}
  function dejarDeApuntar(zona) {{
    zona.querySelector('.mira').classList.remove('mira--ve');
  }}
  document.addEventListener('pointermove', function (e) {{
    if (e.pointerType !== 'mouse' || !e.target.closest) return;
    var zona = e.target.closest('.detalle__zona[data-alerta]');
    if (zona) apuntar(zona, e.clientY);
  }});
  document.addEventListener('pointerout', function (e) {{
    var zona = e.pointerType === 'mouse' && e.target.closest &&
      e.target.closest('.detalle__zona[data-alerta]');
    if (zona && !zona.contains(e.relatedTarget)) dejarDeApuntar(zona);
  }});
  function copiarAlerta(zona, e) {{
    var p = apuntar(zona, e.clientY);
    // Con coma: el bot lee 1.234 como mil doscientos.
    var precio = p.valor.toFixed(p.decimales).replace('.', ',');
    copiarTexto(zona.querySelector('.mira b'),
      '/alerta ' + zona.dataset.alerta + ' ' + precio);
    // Con el dedo no hay quien la quite al salir.
    if (e.pointerType !== 'mouse') {{
      setTimeout(function () {{ dejarDeApuntar(zona); }}, 1600);
    }}
  }}
  function alPortapapeles(boton, texto) {{
    navigator.clipboard.writeText(texto).then(function () {{
      boton.textContent = '✓';
      boton.title = 'Copiado';
      setTimeout(function () {{
        boton.textContent = '📋';
        boton.title = 'Copiar resumen';
      }}, 1500);
    }}, function () {{ temblar(boton); }});
  }}
  // La gráfica como imagen. Lleva el % y las fechas, ni una cifra en dinero:
  // los picos con el máximo y el mínimo van fuera del SVG y no salen.
  var PROPIAS = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray',
    'stroke-linejoin', 'stroke-linecap', 'stop-color', 'stop-opacity', 'display'];
  function guardarPng(boton) {{
    var suya = boton.closest('.detalle-cripto');
    var original = suya ? suya.querySelector('.detalle__grafica') :
      document.querySelector('.grafica__zona svg');
    if (!original) return temblar(boton);
    var copia = original.cloneNode(true);
    // Fuera de la página no hay variables de CSS: cada color, ya resuelto.
    var de = original.querySelectorAll('*');
    var a = copia.querySelectorAll('*');
    for (var i = 0; i < de.length; i++) {{
      var estilo = getComputedStyle(de[i]);
      PROPIAS.forEach(function (k) {{
        var v = estilo.getPropertyValue(k);
        // El degradado sale como dirección entera de la página, y suelto no la tiene.
        if (v.indexOf('url(') === 0) v = 'url(#' + /#([\\w-]+)/.exec(v)[1] + ')';
        if (v) a[i].style.setProperty(k, v);
      }});
    }}
    // La gris sin su leyenda no se entiende.
    var gris = copia.querySelector('.grafica__antes');
    if (gris) gris.remove();
    // Lo tuyo se queda aquí: el precio medio, las alertas y el stop.
    copia.querySelectorAll('.detalle__medio, .detalle__raya').forEach(function (r) {{
      r.remove();
    }});
    if (suya) {{
      // Sin tu precio medio sobra su hueco: la imagen se ajusta a lo que se ve.
      var techo = Infinity, suelo = -Infinity;
      original.querySelectorAll('path, .detalle__velas, .detalle__media')
        .forEach(function (el) {{
          if (getComputedStyle(el).display === 'none') return;
          var caja = el.getBBox();
          techo = Math.min(techo, caja.y);
          suelo = Math.max(suelo, caja.y + caja.height);
        }});
      var aire = Math.max((suelo - techo) * 0.05, 1);
      copia.setAttribute('viewBox', '0 ' + (techo - aire) + ' {ANCHO} ' +
        (suelo - techo + 2 * aire));
    }}
    var medias = [];
    if (suya) suya.querySelectorAll('.media-de').forEach(function (m) {{
      var dias = m.className.split('--')[1];
      var raya = original.querySelector('.detalle__media--' + dias);
      if (!raya || getComputedStyle(raya).display === 'none') return;
      medias.push(['media de ' + dias + ' días', getComputedStyle(raya).stroke]);
    }});
    // Si estabas en "Ver cómo fue" a medias, la imagen va entera.
    var corte = copia.querySelector('.grafica__corte');
    if (corte) corte.setAttribute('width', {ANCHO});
    var ancho = 1200, alto = 630, margen = 56, arriba = 150, abajo = 96;
    copia.setAttribute('width', ancho - 2 * margen);
    copia.setAttribute('height', alto - arriba - abajo);
    var imagen = new Image();
    imagen.onerror = function () {{ temblar(boton); }};
    imagen.onload = function () {{
      var lienzo = document.createElement('canvas');
      // Al doble, que en el móvil no se vea borrosa.
      lienzo.width = ancho * 2;
      lienzo.height = alto * 2;
      var g = lienzo.getContext('2d');
      g.scale(2, 2);
      var raiz = getComputedStyle(document.documentElement);
      var color = function (k) {{ return raiz.getPropertyValue(k).trim(); }};
      var letra = getComputedStyle(document.body).fontFamily;
      var d = boton.dataset;
      g.fillStyle = color('--fondo');
      g.fillRect(0, 0, ancho, alto);
      g.fillStyle = color('--suave');
      g.font = '600 24px ' + letra;
      g.fillText(d.titulo, margen, 66);
      g.textAlign = 'right';
      g.font = '600 20px ' + letra;
      g.fillText('CryptoPriceTracker', ancho - margen, 66);
      g.textAlign = 'left';
      g.fillStyle = color(d.color);
      g.font = '700 48px ' + letra;
      g.fillText(d.cambio, margen, 124);
      if (d.precio) {{
        g.textAlign = 'right';
        g.fillStyle = color('--texto');
        g.font = '700 32px ' + letra;
        g.fillText(d.precio, ancho - margen, 124);
        g.textAlign = 'left';
      }}
      g.drawImage(imagen, margen, arriba, ancho - 2 * margen, alto - arriba - abajo);
      g.fillStyle = color('--suave');
      g.font = '500 18px ' + letra;
      g.fillText(d.desde, margen, alto - 44);
      g.textAlign = 'right';
      g.fillText(d.hasta, ancho - margen, alto - 44);
      if (d.btc) {{
        g.textAlign = 'center';
        g.fillText('- - -  todo en bitcoin', ancho / 2, alto - 44);
      }}
      g.textAlign = 'center';
      medias.forEach(function (m, i) {{
        g.fillStyle = m[1];
        g.fillText(m[0], ancho / 2 + (i - (medias.length - 1) / 2) * 180, alto - 44);
      }});
      lienzo.toBlob(function (blob) {{
        if (!blob) return temblar(boton);
        var archivo = new File([blob], d.archivo, {{ type: 'image/png' }});
        // En el móvil, la hoja de compartir, como el 📋. En el ordenador, a descargas.
        if (matchMedia('(pointer: coarse)').matches && navigator.canShare &&
            navigator.canShare({{ files: [archivo] }})) {{
          navigator.share({{ files: [archivo] }}).catch(function () {{}});
          return;
        }}
        var enlace = document.createElement('a');
        enlace.href = URL.createObjectURL(blob);
        enlace.download = d.archivo;
        enlace.click();
        setTimeout(function () {{ URL.revokeObjectURL(enlace.href); }}, 1000);
      }}, 'image/png');
    }};
    imagen.src = 'data:image/svg+xml;charset=utf-8,' +
      encodeURIComponent(new XMLSerializer().serializeToString(copia));
  }}
  function temblar(boton) {{
    vibrar('error');
    boton.classList.remove('temblor');
    void boton.offsetWidth;
    boton.classList.add('temblor');
  }}
  var hayAvisos = 'Notification' in window;
  function avisando() {{
    return hayAvisos && Notification.permission === 'granted' &&
      localStorage.getItem('panel-avisos') === '1';
  }}
  function pintarCampana() {{
    var c = document.querySelector('.campana');
    if (!c || !hayAvisos) return;
    var si = avisando();
    c.hidden = false;
    c.textContent = si ? '🔔' : '🔕';
    c.setAttribute('aria-pressed', si);
    c.title = si ? 'Te aviso también aquí (pulsa para dejarlo)'
      : 'Avisarme también en este navegador';
  }}
  function campana(boton) {{
    if (avisando()) {{
      localStorage.setItem('panel-avisos', '0');
      pintarCampana();
      return;
    }}
    Notification.requestPermission().then(function (permiso) {{
      if (permiso === 'granted') {{
        localStorage.setItem('panel-avisos', '1');
        new Notification('CryptoPriceTracker', {{
          body: 'Listo: cuando salte un aviso, te llega también aquí.',
        }});
      }} else {{
        // Bloqueado en el navegador: desde aquí ya no se puede volver a pedir.
        boton.title = 'El navegador tiene bloqueados los avisos de esta página';
        temblar(boton);
      }}
      pintarCampana();
    }});
  }}
  function avisosDe(raiz) {{
    var el = raiz.querySelector('[data-avisos]');
    return el ? JSON.parse(el.dataset.avisos) : [];
  }}
  // Los que ya estaban al abrir no se avisan: solo los que llegan con él abierto.
  var vistos = {{}};
  avisosDe(document).forEach(function (a) {{ vistos[a.id] = true; }});
  function avisarNuevos() {{
    avisosDe(document).forEach(function (a) {{
      if (vistos[a.id]) return;
      vistos[a.id] = true;
      if (avisando()) new Notification(a.titulo, {{ body: a.texto, tag: a.id }});
    }});
  }}
  pintarCampana();
  // Confeti al batir el récord o llegar a la meta. Una vez por cada cosa: la
  // clave se guarda y en el siguiente refresco ya no sale.
  function celebrar() {{
    var cabecera = document.querySelector('.cabecera');
    var que = cabecera && cabecera.dataset.fiesta;
    if (!que || localStorage.getItem('{FIESTA}') === que) return;
    localStorage.setItem('{FIESTA}', que);
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var caja = document.createElement('div');
    caja.className = 'confeti';
    caja.setAttribute('aria-hidden', 'true');
    for (var i = 0; i < 70; i++) {{
      var trozo = document.createElement('span');
      trozo.style.setProperty('--c', 'var(--reparto-' + (i % 6 + 1) + ')');
      trozo.style.setProperty('--x', (Math.random() * 100).toFixed(1) + 'vw');
      trozo.style.setProperty('--deriva', (Math.random() * 30 - 15).toFixed(1) + 'vw');
      trozo.style.setProperty('--giro', Math.round(Math.random() * 1080 - 540) + 'deg');
      trozo.style.setProperty('--espera', Math.round(Math.random() * 500) + 'ms');
      trozo.style.setProperty('--dura', Math.round(1600 + Math.random() * 1200) + 'ms');
      caja.appendChild(trozo);
    }}
    document.body.appendChild(caja);
    vibrar('fiesta');
    setTimeout(function () {{ caja.remove(); }}, 3500);
  }}
  celebrar();
  // El número en el icono de la app, con las alertas a punto de saltar. Solo existe
  // instalada y por https; donde no, el navegador ni trae la función.
  function pintarNumero() {{
    if (!navigator.setAppBadge || location.pathname !== '/') return;
    var cabecera = document.querySelector('.cabecera');
    var cuantas = Number(cabecera && cabecera.dataset.aPunto) || 0;
    var hecho = cuantas ? navigator.setAppBadge(cuantas) : navigator.clearAppBadge();
    hecho.catch(function () {{}});
  }}
  pintarNumero();
  // Del sistema, claro y oscuro, por ese orden. El del sistema no se guarda.
  var TEMAS = {{ '': ['🌗', 'el del sistema'], claro: ['☀️', 'claro'],
    oscuro: ['🌙', 'oscuro'] }};
  var colores = {{}};
  document.querySelectorAll('meta[name=theme-color]').forEach(function (m) {{
    colores[m.media] = m.content;
  }});
  // El fondo de cada paleta, en claro y en oscuro, para la barra del móvil.
  var FONDOS = {json.dumps({n: [c[0], o[0]] for n, (c, o) in PALETAS.items()})};
  function pintarTema() {{
    var tema = document.documentElement.dataset.tema || '';
    var boton = document.querySelector('.tema');
    if (boton) {{
      boton.textContent = TEMAS[tema][0];
      boton.title = 'Tema: ' + TEMAS[tema][1] + ' (T)';
    }}
    // La barra del móvil, del color del tema elegido y no del sistema.
    document.querySelectorAll('meta[name=theme-color]').forEach(function (m) {{
      var media = tema ? '(prefers-color-scheme: ' +
        (tema === 'claro' ? 'light' : 'dark') + ')' : m.media;
      var fondo = FONDOS[document.documentElement.dataset.paleta];
      m.content = fondo ? fondo[media.indexOf('dark') < 0 ? 0 : 1] : colores[media];
    }});
  }}
  function cambiarTema(boton) {{
    // Con la T también sale del botón, aunque no lo hayas tocado.
    enCirculo(boton || document.querySelector('.tema'), ponerTema);
  }}
  // El color nuevo se abre en un círculo desde el botón que lo cambia.
  function enCirculo(boton, cambiar) {{
    var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!document.startViewTransition || quieto) return cambiar();
    var b = boton.getBoundingClientRect();
    var x = b.left + b.width / 2;
    var y = b.top + b.height / 2;
    var r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    var raiz = getComputedStyle(document.documentElement);
    document.startViewTransition(cambiar).ready.then(function () {{
      var en = 'px at ' + x + 'px ' + y + 'px)';
      document.documentElement.animate(
        {{ clipPath: ['circle(0' + en, 'circle(' + r + en] }},
        {{
          duration: parseFloat(raiz.getPropertyValue('--lento')) || 700,
          easing: raiz.getPropertyValue('--suave-curva'),
          pseudoElement: '::view-transition-new(root)'
        }}
      );
    }}).catch(function () {{}});
  }}
  function ponerTema() {{
    var orden = ['', 'claro', 'oscuro'];
    var ahora = document.documentElement.dataset.tema || '';
    fijarTema(orden[(orden.indexOf(ahora) + 1) % orden.length]);
  }}
  function fijarTema(tema) {{
    if (tema) {{
      document.documentElement.dataset.tema = tema;
      localStorage.setItem('{TEMA}', tema);
    }} else {{
      delete document.documentElement.dataset.tema;
      localStorage.removeItem('{TEMA}');
    }}
    pintarTema();
  }}
  pintarTema();
  function alternar() {{
    localStorage.setItem('{CLAVE}', oculto() ? '0' : '1');
    tapar();
  }}
  document.addEventListener('click', function (e) {{
    if (e.target.closest('.sim__volver')) {{
      sim = {{}};
      simular();
      return;
    }}
    if (e.target.closest('.plegar')) {{
      vibrar('pliega');
      return plegar(e.target.closest('.tarjeta'));
    }}
    if (e.target.closest('.colores')) return cambiarColores();
    if (e.target.closest('.letra')) return cambiarLetra();
    if (e.target.closest('.taparse-solo')) return cambiarSolo();
    if (e.target.closest('.quitar-nieve')) return cambiarNieve();
    if (e.target.closest('.plegar-todas')) return plegarTodas();
    var color = e.target.closest('.paletas button');
    // La que ya está puesta no cambia nada: sin círculo.
    if (color && color.getAttribute('aria-pressed') === 'true') return;
    if (color) {{
      return enCirculo(color, function () {{ cambiarPaleta(color.dataset.color); }});
    }}
    if (e.target.closest('.total__cambia')) return cambiarTotal();
    if (e.target.closest('.compacto')) return cambiarCompacto();
    if (e.target.closest('.elegir')) return elegirTarjetas();
    if (e.target.closest('.tele')) return ponerTele();
    if (e.target.closest('.imprimir')) return print();
    if (e.target.closest('.llevar-ajustes')) return abrirLlevar();
    if (e.target.closest('.salir-tele')) return quitarTele();
    if (e.target.closest('.de-siempre')) return volverAlDeSiempre();
    var salto = e.target.closest('[data-salto]');
    if (salto) return saltar(e, salto);
    var pieza = e.target.closest('.pieza[data-abre]');
    if (pieza) return verPieza(pieza);
    var copiar = e.target.closest('.copiar');
    var boton = e.target.closest('.campana');
    if (boton) campana(boton);
    else if (copiar) copiarResumen(copiar);
    else if (e.target.closest('.ojo')) alternar();
    else if (e.target.closest('.lupa')) buscar();
    else if (e.target.closest('.tema')) cambiarTema(e.target.closest('.tema'));
    else if (e.target.closest('.estado')) refrescar();
    else if (e.target.closest('[data-vigilo]')) elegir(e.target, 'vigilo');
    else if (e.target.closest('.orden')) elegir(e.target.closest('.orden'), 'orden');
    else if (e.target.closest('.tramo')) elegir(e.target.closest('.tramo'), 'tramo');
    else if (e.target.closest('.abrir')) abrir(e.target.closest('.abrir'));
    else if (e.target.closest('.ver-medias')) cambiarMedias();
    else if (e.target.closest('.tinte')) {{
      cambiarTinte(e.target.closest('.tinte').dataset.tinte);
    }}
    else if (e.target.closest('.filtro')) {{
      var filtro = e.target.closest('.filtro');
      localStorage.setItem(guardaFiltro(filtro.parentNode), filtro.dataset.filtro);
      filtrar();
    }}
    else if (e.target.closest('.vista')) {{
      cambiarVista(e.target.closest('.vista').dataset.vista);
    }}
    else if (e.target.closest('a.descargar')) {{
      var enlace = e.target.closest('a.descargar');
      enlace.href = enlace.getAttribute('href').split('?')[0] + location.search;
    }}
    else if (e.target.closest('.ver-atajos')) atajos();
    else if (e.target.closest('.apartado')) {{
      ponerApartado(e.target.closest('.apartado').dataset.apartado);
    }}
    else if (e.target.closest('.ver-todos button')) verTodos();
    else if (e.target.closest('.png')) guardarPng(e.target.closest('.png'));
    else if (e.target.closest('.cal__dia[data-dia]')) {{
      verDia(e.target.closest('.cal__dia[data-dia]'));
    }}
    else if (e.target.closest('.comparar__leyenda li')) {{
      quitarLinea(e.target.closest('.comparar__leyenda li'));
    }}
    else if (e.target.closest('.precio-copia')) {{
      copiarPrecio(e.target.closest('.precio-copia'));
    }}
    else if (e.target.closest('.detalle__zona[data-alerta]')) {{
      // Las compras y las rayas ya dicen lo suyo al tocarlas.
      if (!e.target.closest('[title], [data-burbuja]')) {{
        copiarAlerta(e.target.closest('.detalle__zona'), e);
      }}
    }}
    else if (e.target.closest('.vecina')) pasarA(e.target.closest('.vecina'));
    else if (e.target.closest('.estrella')) fijar(e.target.closest('.estrella'));
    else if (!e.target.closest('a') && e.target.closest('.fila--abre')) {{
      abrir(e.target.closest('.fila--abre').querySelector('.abrir'));
    }}
  }});
  // Al pasar por una de la leyenda, su línea delante y las demás apagadas.
  function resaltar(e) {{
    var li = e.target.closest && e.target.closest('.comparar__leyenda li');
    var caja = document.querySelector('.comparar');
    if (!caja) return;
    var cual = li && !quitadas[li.dataset.linea] ? li.dataset.linea : null;
    if (cual) caja.dataset.activa = cual;
    else delete caja.dataset.activa;
    caja.querySelectorAll('.comparar__linea').forEach(function (l) {{
      l.classList.toggle('activa', l.dataset.linea === cual);
    }});
  }}
  // Aquí fuera, para que el refresco no las vuelva a poner.
  var quitadas = {{}};
  function pintarLineas() {{
    var caja = document.querySelector('.comparar');
    if (!caja) return;
    var suelo = Infinity, techo = -Infinity;
    var lineas = [].slice.call(caja.querySelectorAll('.comparar__linea'));
    // Las de otro tramo pueden no estar: si no queda ninguna a la vista, todas.
    if (lineas.every(function (l) {{ return quitadas[l.dataset.linea]; }})) {{
      quitadas = {{}};
    }}
    lineas.forEach(function (l) {{
      var fuera = !!quitadas[l.dataset.linea];
      l.classList.toggle('comparar__linea--quitada', fuera);
      if (fuera) return;
      l.getAttribute('d').slice(1).split(' L').forEach(function (p) {{
        var y = parseFloat(p.split(',')[1]);
        suelo = Math.min(suelo, y);
        techo = Math.max(techo, y);
      }});
    }});
    // Todas se estiran igual, con la del 100: siguen siendo comparables.
    var k = techo > suelo ? {ALTO} / (techo - suelo) : 1;
    var mueve = k === 1 ? '' : 'translateY(' + -suelo * k + 'px) scaleY(' + k + ')';
    lineas.forEach(function (l) {{ l.style.transform = mueve; }});
    var cien = caja.querySelector('.comparar__cien');
    if (cien) {{
      var y = parseFloat(cien.getAttribute('d').split(',')[1]);
      cien.style.transform = mueve;
      cien.style.visibility = y < suelo || y > techo ? 'hidden' : '';
    }}
    caja.querySelectorAll('.comparar__leyenda li').forEach(function (li) {{
      li.setAttribute('aria-pressed', !quitadas[li.dataset.linea]);
    }});
  }}
  function quitarLinea(li) {{
    var cual = li.dataset.linea;
    var quedan = document.querySelectorAll('.comparar__leyenda [aria-pressed="true"]');
    if (!quitadas[cual] && quedan.length < 2) return temblar(li);
    if (quitadas[cual]) delete quitadas[cual];
    else quitadas[cual] = true;
    pintarLineas();
    resaltar({{ target: li }});
  }}
  document.addEventListener('keydown', function (e) {{
    var li = e.target.closest && e.target.closest('.comparar__leyenda li');
    if (!li || (e.key !== 'Enter' && e.key !== ' ')) return;
    e.preventDefault();
    quitarLinea(li);
  }});
  document.addEventListener('pointerover', resaltar);
  document.addEventListener('focusin', resaltar);
  function atajos() {{
    var d = document.querySelector('.atajos');
    if (d.open) d.close();
    else d.showModal();
  }}
  // Un clic fuera de la caja (en el fondo oscuro) también la cierra.
  document.querySelector('.atajos').addEventListener('click', function (e) {{
    if (e.target === e.currentTarget) e.currentTarget.close();
  }});
  function verDia(casilla) {{
    var dato = document.querySelector('.cal__dato');
    var antes = document.querySelector('.cal__dia--elegido');
    if (antes) antes.classList.remove('cal__dia--elegido');
    // Tocar la misma otra vez la cierra.
    if (antes === casilla) {{
      dato.hidden = true;
      return;
    }}
    casilla.classList.add('cal__dia--elegido');
    var d = casilla.dataset;
    dato.innerHTML = '';
    var b = document.createElement('b');
    b.textContent = d.dia;
    var cambio = document.createElement('span');
    cambio.className = 'num--' + d.tono;
    cambio.textContent = d.cambio;
    dato.append(b);
    if (d.valor) dato.append(' · valía ', oculto() ? '•••' : d.valor);
    dato.append(' · ', cambio);
    if (d.hechos) {{
      var lista = document.createElement('ul');
      JSON.parse(d.hechos).forEach(function (h) {{
        var li = document.createElement('li');
        var signo = document.createElement('span');
        signo.className = 'tipo tipo--' + h[1];
        signo.textContent = h[0];
        li.append(signo, ' ' + h[2] + ': ', oculto() ? '•••' : h[3]);
        lista.append(li);
      }});
      dato.append(lista);
    }}
    dato.hidden = false;
  }}
  // Lo abierto se recuerda: si no, el refresco de cada minuto lo cerraría.
  var abiertos = {{}};
  // Del mosaico a su fila de la cartera, ya abierta.
  function verPieza(pieza) {{
    var fila = document.querySelector('.fila[data-abre="' + pieza.dataset.abre + '"]');
    if (!fila) return;
    abrir(fila.querySelector('.abrir'), true);
    var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    fila.scrollIntoView({{ behavior: quieto ? 'auto' : 'smooth', block: 'center' }});
  }}
  function abrir(boton, abierto) {{
    var detalle = document.getElementById(boton.getAttribute('aria-controls'));
    if (!detalle) return;
    if (abierto === undefined) abierto = detalle.hidden;
    detalle.hidden = !abierto;
    boton.setAttribute('aria-expanded', abierto ? 'true' : 'false');
    if (abierto) abiertos[detalle.id] = true;
    else delete abiertos[detalle.id];
    pintarVecinas();
  }}
  // La de antes o la de después de las que se ven en su lista.
  function vecina(detalle, paso) {{
    var filas = [].filter.call(detalle.parentNode.children, function (el) {{
      return el.dataset.abre && !el.classList.contains('fuera');
    }});
    var suya = filas.findIndex(function (el) {{
      return el.dataset.abre === detalle.id;
    }});
    return suya < 0 ? null : filas[suya + paso];
  }}
  function pintarVecinas() {{
    document.querySelectorAll('.detalle-cripto:not([hidden])').forEach(function (d) {{
      var hay = false;
      d.querySelectorAll('.vecina').forEach(function (b) {{
        var otra = vecina(d, Number(b.dataset.paso));
        b.hidden = !otra;
        if (!otra) return;
        hay = true;
        var nombre = otra.querySelector('strong > :first-child').textContent;
        b.querySelector('span').textContent = nombre;
        b.setAttribute('aria-label', 'Pasar a ' + nombre);
      }});
      d.querySelector('.vecinas').hidden = !hay;
    }});
  }}
  function pasarA(boton) {{
    var detalle = boton.closest('.detalle-cripto');
    var otra = vecina(detalle, Number(boton.dataset.paso));
    if (!otra) return;
    var fila = document.querySelector('[data-abre="' + detalle.id + '"].fila');
    var estaba = fila.getBoundingClientRect().top;
    abrir(fila.querySelector('.abrir'), false);
    abrir(otra.querySelector('.abrir'), true);
    // La nueva donde estaba la otra: así puedes seguir pulsando sin mover el ratón.
    scrollBy({{ top: otra.getBoundingClientRect().top - estaba, behavior: 'instant' }});
    var nuevo = document.getElementById(otra.dataset.abre);
    var mismo = '.vecina[data-paso="' + boton.dataset.paso + '"]:not([hidden])';
    (nuevo.querySelector(mismo) || nuevo.querySelector('.vecina:not([hidden])'))
      .focus({{ preventScroll: true }});
  }}
  // Una para todas las criptos: si te gustan las velas, te gustan en todas.
  function pintarVista() {{
    var vista = document.documentElement.dataset.vista || 'linea';
    var medias = document.documentElement.dataset.medias !== 'no';
    document.querySelectorAll('.ver-medias').forEach(function (b) {{
      b.setAttribute('aria-pressed', medias ? 'true' : 'false');
    }});
    document.querySelectorAll('.vista').forEach(function (b) {{
      b.setAttribute('aria-pressed', b.dataset.vista === vista ? 'true' : 'false');
    }});
  }}
  function cambiarMedias() {{
    var raiz = document.documentElement;
    if (raiz.dataset.medias === 'no') {{
      delete raiz.dataset.medias;
      localStorage.removeItem('{MEDIAS}');
    }} else {{
      raiz.dataset.medias = 'no';
      localStorage.setItem('{MEDIAS}', 'no');
    }}
    pintarVista();
  }}
  function cambiarVista(vista) {{
    var raiz = document.documentElement;
    if ((raiz.dataset.vista || 'linea') === vista) return;
    if (vista === 'velas') {{
      raiz.dataset.vista = 'velas';
      localStorage.setItem('{VISTA}', 'velas');
    }} else {{
      delete raiz.dataset.vista;
      localStorage.removeItem('{VISTA}');
    }}
    // Solo crecen al elegirlas, no en cada refresco del minuto.
    raiz.classList.add('cambia-vista');
    setTimeout(function () {{ raiz.classList.remove('cambia-vista'); }}, 900);
    pintarVista();
  }}
  pintarVista();
  function pintarTinte() {{
    var cual = document.documentElement.dataset.mosaico || 'hoy';
    document.querySelectorAll('.tinte').forEach(function (b) {{
      b.setAttribute('aria-pressed', b.dataset.tinte === cual ? 'true' : 'false');
    }});
  }}
  function cambiarTinte(cual) {{
    if (cual === 'gano') {{
      document.documentElement.dataset.mosaico = cual;
      localStorage.setItem('{TINTE}', cual);
    }} else {{
      delete document.documentElement.dataset.mosaico;
      localStorage.removeItem('{TINTE}');
    }}
    pintarTinte();
  }}
  pintarTinte();
  function reabrir() {{
    document.querySelectorAll('.abrir').forEach(function (b) {{
      if (abiertos[b.getAttribute('aria-controls')]) abrir(b, true);
    }});
  }}
  // El tramo y el orden van en la dirección: así el refresco de cada minuto
  // los mantiene.
  function elegir(boton, que) {{
    if (boton.getAttribute('aria-pressed') === 'true') return;
    var url = new URL(location.href);
    url.searchParams.set(que, boton.dataset[que]);
    history.replaceState(null, '', url);
    localStorage.setItem('panel-' + que, boton.dataset[que]);
    if (que === 'tramo') antesTramo = trazos();
    boton.parentNode.querySelectorAll('button').forEach(function (b) {{
      b.setAttribute('aria-pressed', b === boton ? 'true' : 'false');
    }});
    refrescar();
  }}
  var buscador = document.querySelector('.buscador');
  var caja = buscador.querySelector('input');
  function sinAcentos(texto) {{
    return texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .toLowerCase().trim();
  }}
  // Las tarjetas que se llaman así. Vale también como el comando: «/lotes».
  function tarjetasCon(q) {{
    q = q.replace(/^[/]/, '');
    if (q.length < 2) return [];
    return tarjetas().filter(function (t) {{
      var como = sinAcentos(nombreTarjeta(t)) + ' ' + t.dataset.tarjeta;
      return como.indexOf(q) !== -1;
    }}).slice(0, 4);
  }}
  function pulsar(donde) {{
    return function () {{ document.querySelector(donde).click(); }};
  }}
  function temaA(cual) {{
    return function () {{
      enCirculo(document.querySelector('.tema'), function () {{ fijarTema(cual); }});
    }};
  }}
  // Lo que se puede hacer escribiéndolo. [nombre, otras palabras, qué hace, si sale]
  function ordenes() {{
    var raiz = document.documentElement, d = raiz.dataset;
    function hay(donde) {{
      var el = document.querySelector(donde);
      return !!el && !el.closest('[hidden]');
    }}
    var lista = [
      ['Tema oscuro', 'noche negro dark', temaA('oscuro'), d.tema !== 'oscuro'],
      ['Tema claro', 'dia blanco light', temaA('claro'), d.tema !== 'claro'],
      ['Tema del sistema', 'automatico', temaA(''), !!d.tema],
      [oculto() ? 'Enseñar las cifras' : 'Tapar las cifras',
        'ocultar esconder privado dinero ver', alternar, true],
      [seTapaSolo() ? 'No taparse solo' : 'Taparse solo', 'ocultar privado tapar',
        cambiarSolo, true],
      ['Actualizar', 'refrescar recargar precios', refrescar, true],
      ['El total en ' + (enBtc() ? 'dinero' : 'bitcoin'), 'euros', cambiarTotal,
        hay('.total__cambia')],
      [d.compacto ? 'Más separado' : 'Más junto', 'compacto apretado', cambiarCompacto,
        true],
      ['Modo tele', 'pantalla completa grande', ponerTele, true],
      ['Elegir tarjetas', 'quitar esconder poner ancho ancha estrecha',
        elegirTarjetas, true],
      [(todasPlegadas() ? 'Desplegar' : 'Plegar') + ' todas',
        'plegar cerrar abrir tarjetas', plegarTodas, true],
      ['Orden de siempre', 'tarjetas ordenar', volverAlDeSiempre,
        hay('.de-siempre button')],
      [d.letra ? 'Letra normal' : 'Letra más grande', 'tamaño texto', cambiarLetra,
        true],
      [d.colores ? 'Colores de siempre' : 'Colores para daltónicos',
        'daltonismo azul naranja', cambiarColores, true],
      ['Ver todos los movimientos', 'compras ventas historial', verTodos,
        hay('.ver-todos button')],
      ['Imprimir o guardar en PDF', 'papel', function () {{ print(); }}, true],
      ['Llevar tus ajustes', 'exportar movil codigo copiar', abrirLlevar, true],
      [d.nieve ? 'Que nieve' : 'Quitar la nieve', 'navidad', cambiarNieve,
        hay('.quitar-nieve')],
      ['Atajos de teclado', 'ayuda teclas', atajos, true]
    ];
    document.querySelectorAll('.paletas button').forEach(function (b) {{
      lista.push(['Color ' + b.getAttribute('aria-label'), 'panel paleta',
        pulsar('.paletas [data-color="' + b.dataset.color + '"]'),
        b.getAttribute('aria-pressed') !== 'true']);
    }});
    return lista.filter(function (o) {{ return o[3]; }});
  }}
  // Por principio de palabra: con «sol» buscas solana, no «consola».
  function ordenesCon(q) {{
    if (q.length < 3 || q[0] === '/') return [];
    function va(texto) {{ return (' ' + sinAcentos(texto)).indexOf(' ' + q) !== -1; }}
    var lista = ordenes().filter(function (o) {{ return va(o[0] + ' ' + o[1]); }});
    // Las que se llaman así, delante de las que solo se le parecen.
    return lista.filter(function (o) {{ return va(o[0]); }})
      .concat(lista.filter(function (o) {{ return !va(o[0]); }})).slice(0, 6);
  }}
  function hacerOrden(nombre) {{
    var cual = ordenes().filter(function (o) {{ return o[0] === nombre; }})[0];
    dejarDeBuscar();
    if (cual) cual[2]();
  }}
  var van = buscador.querySelector('.buscador__tarjetas');
  function pintarTarjetas(lista, hacer) {{
    var nombres = lista.map(function (t) {{ return t.dataset.tarjeta; }})
      .concat(hacer.map(function (o) {{ return o[0]; }})).join(' ');
    // Si son las mismas no las toco: el refresco te quitaría el foco.
    if (van.dataset.son === nombres) return;
    van.dataset.son = nombres;
    van.hidden = !lista.length && !hacer.length;
    van.textContent = '';
    lista.forEach(function (t) {{
      var b = document.createElement('button');
      b.type = 'button';
      b.value = t.dataset.tarjeta;
      b.textContent = '→ ' + nombreTarjeta(t);
      van.append(b);
    }});
    hacer.forEach(function (o) {{
      var b = document.createElement('button');
      b.type = 'button';
      b.dataset.orden = o[0];
      b.textContent = '⚡ ' + o[0];
      van.append(b);
    }});
  }}
  function irDesdeBuscador(clave) {{
    var tarjeta = document.getElementById('t-' + clave);
    if (!tarjeta) return;
    dejarDeBuscar();
    if (enTele()) quitarTele();
    // Si la habías quitado con 🧩, vuelve: vas a verla.
    if (fuera().indexOf(clave) >= 0) {{
      guardarFuera(fuera().filter(function (k) {{ return k !== clave; }}));
    }}
    irA(tarjeta, true);
    tarjeta.querySelector('.plegar').focus({{ preventScroll: true }});
  }}
  function elegido(b) {{
    if (b.dataset.orden) hacerOrden(b.dataset.orden);
    else irDesdeBuscador(b.value);
  }}
  van.addEventListener('click', function (e) {{
    var b = e.target.closest('button');
    if (b) elegido(b);
  }});
  // El guardado, si su botón está: el de las que no tienes a veces no sale.
  function pintarFiltros() {{
    document.querySelectorAll('.filtros').forEach(function (grupo) {{
      var cual = localStorage.getItem(guardaFiltro(grupo)) || 'todas';
      if (!grupo.querySelector('[data-filtro="' + cual + '"]')) cual = 'todas';
      grupo.querySelectorAll('.filtro').forEach(function (b) {{
        b.setAttribute('aria-pressed', b.dataset.filtro === cual ? 'true' : 'false');
      }});
      grupo.closest('.tarjeta').dataset.cual = cual;
    }});
  }}
  function estrellas() {{
    return (localStorage.getItem('{ESTRELLAS}') || '').split(' ').filter(Boolean);
  }}
  // Las fijadas primero, y dentro de cada grupo como las manda el orden elegido.
  function ponerEstrellas() {{
    var lista = document.querySelector('.lista--vigilo');
    if (!lista) return;
    var suyas = estrellas();
    var filas = [].slice.call(lista.querySelectorAll('.fila')).map(function (el, i) {{
      // Su sitio sin estrellas, para volver a él al quitarla.
      if (!el.dataset.sitio) el.dataset.sitio = i;
      var b = el.querySelector('.estrella');
      var si = !!b && suyas.indexOf(b.dataset.estrella) >= 0;
      if (b) {{
        b.setAttribute('aria-pressed', si);
        b.title = si ? 'Dejar de fijarla' : 'Fijarla arriba';
      }}
      return {{ el: el, va: (si ? 0 : 1e4) + Number(el.dataset.sitio) }};
    }});
    filas.sort(function (a, b) {{ return a.va - b.va; }}).forEach(function (f) {{
      var detalle = f.el.dataset.abre && document.getElementById(f.el.dataset.abre);
      lista.appendChild(f.el);
      if (detalle) lista.appendChild(detalle);
    }});
  }}
  function fijar(boton) {{
    var cual = boton.dataset.estrella, suyas = estrellas(), antes = posiciones();
    var donde = suyas.indexOf(cual);
    if (donde >= 0) suyas.splice(donde, 1);
    else suyas.push(cual);
    if (suyas.length) localStorage.setItem('{ESTRELLAS}', suyas.join(' '));
    else localStorage.removeItem('{ESTRELLAS}');
    ponerEstrellas();
    filtrar();
    deslizar(antes);
    // Al cambiarla de sitio se pierde el foco, y con el teclado te quedarías fuera.
    boton.focus({{ preventScroll: true }});
  }}
  function guardaFiltro(grupo) {{
    return grupo.dataset.lista === 'alertas' ? '{FILTRO_ALERTAS}' : '{FILTRO}';
  }}
  function filtrar() {{
    var q = sinAcentos(caja.value);
    pintarFiltros();
    var quedan = 0;
    var hay = 0;
    var suyas = tarjetasCon(q);
    var hacer = ordenesCon(q);
    pintarTarjetas(suyas, hacer);
    // Si solo buscas una tarjeta, las filas se quedan: no las buscabas a ellas.
    if ((suyas.length || hacer.length) && ![].some.call(
      document.querySelectorAll('[data-busca]'),
      function (el) {{ return el.dataset.busca.indexOf(q) !== -1; }}
    )) q = '';
    // Buscando, las plegadas se abren: si no, lo que encuentras no se ve.
    document.documentElement.classList.toggle('buscando', q !== '');
    document.querySelectorAll('[data-busca]').forEach(function (el) {{
      var fuera = q !== '' && el.dataset.busca.indexOf(q) === -1;
      // Buscando manda lo que buscas, aunque el filtro la tuviera fuera.
      if (q === '' && el.dataset.sale) {{
        var tarjeta = el.closest('.tarjeta');
        fuera = el.dataset.sale.split(' ').indexOf(tarjeta.dataset.cual) === -1;
        // En las alertas no sale ningún botón vacío: el aviso es de las vigiladas.
        if (!fuera && tarjeta.querySelector('.filtro__nada')) quedan++;
      }}
      el.classList.toggle('fuera', fuera);
      if (!fuera) hay++;
      // El detalle de la cartera va en otro li, justo debajo: se va con su fila.
      var detalle = el.dataset.abre && document.getElementById(el.dataset.abre);
      if (detalle) detalle.classList.toggle('fuera', fuera);
    }});
    document.querySelectorAll('.fila--total').forEach(function (el) {{
      el.classList.toggle('fuera', q !== '');
    }});
    var nada = document.querySelector('.filtro__nada');
    if (nada) nada.hidden = q !== '' || quedan > 0;
    // Sin esto, la primera que queda lleva encima la raya de las que se han ido.
    document.querySelectorAll('.lista').forEach(function (lista) {{
      var primera = lista.querySelector('.fila:not(.fuera)');
      lista.querySelectorAll('.fila--primera').forEach(function (el) {{
        if (el !== primera) el.classList.remove('fila--primera');
      }});
      if (primera) primera.classList.add('fila--primera');
    }});
    pintarVecinas();
    buscador.querySelector('.buscador__cuenta').textContent =
      q === '' ? '' : hay === 0 ? 'ninguna' : hay === 1 ? '1 fila' : hay + ' filas';
  }}
  function buscar() {{
    buscador.hidden = false;
    caja.focus();
    caja.select();
  }}
  function dejarDeBuscar() {{
    caja.value = '';
    filtrar();
    buscador.hidden = true;
  }}
  caja.addEventListener('input', filtrar);
  // Al abrir, por si dejaste puesto un filtro.
  ponerEstrellas();
  filtrar();
  caja.addEventListener('keydown', function (e) {{
    if (e.key === 'Escape') dejarDeBuscar();
    else if (e.key === 'Enter' && !van.hidden) {{
      // Si no, el mismo Intro plegaría la tarjeta al llegar a ella.
      e.preventDefault();
      // Si has encontrado una cripto, Intro no puede ponerse a cambiar cosas.
      var filas = buscador.querySelector('.buscador__cuenta').textContent;
      if (!filas || !van.firstChild.dataset.orden) elegido(van.firstChild);
    }}
  }});
  document.addEventListener('keydown', function (e) {{
    // Con Cmd o Ctrl es del navegador: Cmd+R tiene que seguir recargando.
    if (e.metaKey || e.ctrlKey || e.altKey || e.repeat) return;
    // Escribiendo «tron» en el buscador, la t no puede cambiar el tema.
    if (e.target === caja || e.target.closest('.todos__filtros')) return;
    // En las historias las teclas son suyas: la t no cambia el tema por detrás.
    if (e.target.closest('.historias')) return;
    if (e.key === '/') {{
      // Si no, Firefox abre su búsqueda rápida.
      e.preventDefault();
      buscar();
      return;
    }}
    if (e.key === 'Escape') {{
      medida = null;
      pintarMedida();
      var entera = document.querySelector('.entera');
      if (entera && !entera.hidden && !document.querySelector('dialog[open]')) {{
        entera.click();
      }}
      if (!buscador.hidden) dejarDeBuscar();
      // Con la ayuda abierta, Esc la cierra a ella.
      else if (enTele() && !document.querySelector('dialog[open]')) quitarTele();
    }}
    var tecla = e.key.toLowerCase();
    if (tecla === 'r') refrescar();
    else if (tecla === 'o') alternar();
    else if (tecla === 'b') cambiarTotal();
    else if (tecla === 't') cambiarTema();
    else if (tecla === 'd') cambiarColores();
    else if (tecla === 'c') cambiarCompacto();
    else if (tecla === 'e') elegirTarjetas();
    else if (tecla === 'p') enTele() ? quitarTele() : ponerTele();
    else if (tecla === '?') atajos();
    else if (/^[1-5]$/.test(tecla)) tramoConTecla(+tecla);
    else if (tecla === 'j' || tecla === 'k') tarjetaConTecla(tecla === 'j' ? 1 : -1);
    else if (tecla === 'a' && !e.target.closest('input, select, textarea')) {{
      plegarTodas();
    }}
  }});
  // J y K, como en Gmail: la siguiente y la anterior de las que se ven.
  function tarjetaConTecla(paso) {{
    var donde = document.activeElement;
    if (donde && donde.closest('input, select, textarea, dialog')) return;
    // Por donde se ven: en tres columnas, las pequeñas suben a llenar huecos.
    var lista = tarjetas().filter(seVe).map(function (t) {{
      return [t, t.getBoundingClientRect()];
    }}).sort(function (a, b) {{
      var alto = a[1].top - b[1].top;
      return Math.abs(alto) > 1 ? alto : a[1].left - b[1].left;
    }}).map(function (x) {{ return x[0]; }});
    // Si vienes de una, desde ella: las del final no llegan arriba al bajar.
    var actual = lista.indexOf(donde && donde.closest('[data-tarjeta]'));
    if (actual < 0) {{
      lista.forEach(function (t, i) {{
        var margen = parseFloat(getComputedStyle(t).scrollMarginTop) || 0;
        if (t.getBoundingClientRect().top <= margen + 8) actual = i;
      }});
    }}
    var otra = lista[actual + paso];
    if (!otra) return;
    var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    // Como «Saltar a las tarjetas»: con el foco en ella, el Tab sigue desde ahí.
    otra.setAttribute('tabindex', '-1');
    otra.focus({{ preventScroll: true }});
    otra.scrollIntoView({{ behavior: quieto ? 'auto' : 'smooth' }});
    if (quieto) return;
    // Con animate y no con una clase: las tarjetas ya llevan su animación de
    // entrada, y al quitar la clase volverían a entrar.
    var raiz = getComputedStyle(document.documentElement);
    var sombra = ', ' + raiz.getPropertyValue('--sombra');
    var acento = raiz.getPropertyValue('--acento');
    otra.animate(
      [
        {{ boxShadow: '0 0 0 3px ' + acento + sombra }},
        {{ boxShadow: '0 0 0 3px transparent' + sombra }}
      ],
      {{ duration: 900, easing: raiz.getPropertyValue('--suave-curva') }}
    );
  }}
  // En los números del plan o del depósito, el 3 es un 3 y no la gráfica de 30 días.
  function tramoConTecla(n) {{
    var donde = document.activeElement;
    if (donde && donde.closest('input, select, textarea, dialog')) return;
    // El 5 es el año, y si no hay año no hay quinto botón.
    var boton = document.querySelectorAll('.tramos .tramo')[n - 1];
    if (boton) elegir(boton, 'tramo');
  }}
  function cambiarCompacto() {{
    var raiz = document.documentElement;
    if (raiz.dataset.compacto) {{
      delete raiz.dataset.compacto;
      localStorage.removeItem('{COMPACTO}');
    }} else {{
      raiz.dataset.compacto = '1';
      localStorage.setItem('{COMPACTO}', '1');
    }}
    pintarCompacto();
  }}
  // El botón está en la cabecera, que el refresco cambia: se pinta tras cada uno.
  function pintarCompacto() {{
    var boton = document.querySelector('.compacto');
    var si = !!document.documentElement.dataset.compacto;
    if (boton) boton.setAttribute('aria-pressed', si);
  }}
  pintarCompacto();
  var despierta = null, quieta = 0;
  function enTele() {{
    return document.documentElement.classList.contains('en-tele');
  }}
  function ponerTele() {{
    var raiz = document.documentElement;
    raiz.classList.add('en-tele');
    scrollTo(0, 0);
    // En el iPhone no hay pantalla completa: se queda en grande dentro de la página.
    if (raiz.requestFullscreen) raiz.requestFullscreen().catch(function () {{}});
    sinDormir();
    moverTele();
  }}
  function quitarTele() {{
    document.documentElement.classList.remove('en-tele', 'tele-quieta');
    clearTimeout(quieta);
    if (document.fullscreenElement) document.exitFullscreen().catch(function () {{}});
    if (despierta) despierta.release();
    despierta = null;
  }}
  // Solo con https o en este ordenador; por la wifi sin https el navegador no deja.
  function sinDormir() {{
    if (!navigator.wakeLock) return;
    navigator.wakeLock.request('screen').then(function (w) {{
      // Si has salido mientras lo daba, se devuelve.
      if (enTele()) despierta = w;
      else w.release();
    }}).catch(function () {{}});
  }}
  function moverTele() {{
    if (!enTele()) return;
    document.documentElement.classList.remove('tele-quieta');
    clearTimeout(quieta);
    quieta = setTimeout(function () {{
      document.documentElement.classList.add('tele-quieta');
    }}, 3000);
  }}
  document.addEventListener('pointermove', moverTele);
  document.addEventListener('pointerdown', moverTele);
  // En pantalla completa el Esc se lo queda el navegador: me entero por aquí.
  document.addEventListener('fullscreenchange', function () {{
    if (!document.fullscreenElement && enTele()) quitarTele();
  }});
  // Al cambiar de pestaña el navegador lo suelta: al volver, se pide otra vez.
  document.addEventListener('visibilitychange', function () {{
    if (!document.hidden && enTele()) sinDormir();
  }});
  function cambiarPaleta(cual) {{
    if (cual) {{
      document.documentElement.dataset.paleta = cual;
      localStorage.setItem('{PALETA}', cual);
    }} else {{
      delete document.documentElement.dataset.paleta;
      localStorage.removeItem('{PALETA}');
    }}
    pintarPaleta();
    pintarTema();
  }}
  function pintarPaleta() {{
    var actual = document.documentElement.dataset.paleta || '';
    document.querySelectorAll('.paletas button').forEach(function (b) {{
      b.setAttribute('aria-pressed', b.dataset.color === actual);
    }});
  }}
  pintarPaleta();
  function cambiarColores() {{
    var raiz = document.documentElement;
    if (raiz.dataset.colores) {{
      delete raiz.dataset.colores;
      localStorage.removeItem('{COLORES}');
    }} else {{
      raiz.dataset.colores = 'daltonico';
      localStorage.setItem('{COLORES}', 'daltonico');
    }}
    pintarColores();
  }}
  function pintarColores() {{
    var boton = document.querySelector('.colores');
    var si = !!document.documentElement.dataset.colores;
    if (boton) boton.setAttribute('aria-pressed', si);
  }}
  pintarColores();
  function cambiarLetra() {{
    var raiz = document.documentElement;
    if (raiz.dataset.letra) {{
      delete raiz.dataset.letra;
      localStorage.removeItem('{LETRA}');
    }} else {{
      raiz.dataset.letra = '1';
      localStorage.setItem('{LETRA}', '1');
    }}
    pintarLetra();
    // Al crecer lo de arriba, el botón se iría de debajo del dedo.
    document.querySelector('.letra').scrollIntoView({{ block: 'center' }});
  }}
  function pintarLetra() {{
    document.querySelector('.letra').setAttribute('aria-pressed',
      !!document.documentElement.dataset.letra);
  }}
  pintarLetra();
  // Se tapan y se quedan tapadas: si se destaparan al mover el ratón, las vería
  // cualquiera que se acerque.
  var tocado = Date.now();
  function seTapaSolo() {{ return localStorage.getItem('{SOLO}') === '1'; }}
  function cambiarSolo() {{
    if (seTapaSolo()) localStorage.removeItem('{SOLO}');
    else localStorage.setItem('{SOLO}', '1');
    tocado = Date.now();
    pintarSolo();
  }}
  function pintarSolo() {{
    document.querySelector('.taparse-solo').setAttribute('aria-pressed', seTapaSolo());
  }}
  function taparSiToca() {{
    // En la tele no hay nadie tocando nada: se taparía siempre.
    if (!seTapaSolo() || oculto() || enTele()) return;
    if (Date.now() - tocado < {MINUTOS_SOLO} * 60000) return;
    alternar();
  }}
  var toques = ['pointerdown', 'pointermove', 'keydown', 'wheel', 'touchmove'];
  toques.forEach(function (k) {{
    addEventListener(k, function () {{
      // Si el portátil ha estado dormido, antes de contar este toque hay que mirar.
      taparSiToca();
      tocado = Date.now();
    }}, {{ passive: true, capture: true }});
  }});
  setInterval(taparSiToca, 5000);
  // Con la pestaña detrás el reloj va a tirones: al volver, lo primero es mirar.
  document.addEventListener('visibilitychange', function () {{
    if (!document.hidden) taparSiToca();
  }});
  pintarSolo();
  function cambiarNieve() {{
    var raiz = document.documentElement;
    if (raiz.dataset.nieve) {{
      delete raiz.dataset.nieve;
      localStorage.removeItem('{NIEVE}');
    }} else {{
      raiz.dataset.nieve = 'no';
      localStorage.setItem('{NIEVE}', '1');
    }}
    pintarNieve();
  }}
  function pintarNieve() {{
    var boton = document.querySelector('.quitar-nieve');
    var si = !document.documentElement.dataset.nieve;
    if (boton) boton.setAttribute('aria-pressed', si);
  }}
  pintarNieve();
  // La cuenta atrás de Nochevieja: va con el reloj del móvil, no con el del bot.
  (function () {{
    var cuenta = document.querySelector('.cuenta');
    if (!cuenta) return;
    var hasta = Number(cuenta.dataset.hasta);
    var reloj = cuenta.querySelector('.cuenta__reloj');
    function dos(n) {{ return (n < 10 ? '0' : '') + n; }}
    function pasa() {{
      var falta = Math.ceil((hasta - Date.now()) / 1000);
      if (falta <= 0) {{
        cuenta.textContent = '🥂 ¡Feliz ' + cuenta.dataset.nuevo + '!';
        cuenta.classList.add('cuenta--ya');
        return;
      }}
      reloj.textContent = dos(Math.floor(falta / 3600)) + ':' +
        dos(Math.floor(falta % 3600 / 60)) + ':' + dos(falta % 60);
      setTimeout(pasa, 1000 - Date.now() % 1000);
    }}
    pasa();
  }})();
  // El anillo y su leyenda se señalan el uno al otro, y el % sale en el centro.
  function verTrozo(el) {{
    var anillo = el.closest('.anillo');
    var i = el.dataset.trozo;
    var fila = anillo.querySelector('li[data-trozo="' + i + '"]');
    anillo.classList.add('anillo--viendo');
    anillo.querySelectorAll('[data-trozo]').forEach(function (x) {{
      x.classList.toggle('anillo__activo', x.dataset.trozo === i);
    }});
    var centro = anillo.querySelector('.anillo__centro');
    centro.textContent = fila.querySelector('b').textContent;
    centro.style.setProperty('--c', fila.style.getPropertyValue('--c'));
  }}
  function dejarTrozo() {{
    document.querySelectorAll('.anillo--viendo').forEach(function (a) {{
      a.classList.remove('anillo--viendo');
      a.querySelectorAll('.anillo__activo').forEach(function (x) {{
        x.classList.remove('anillo__activo');
      }});
    }});
  }}
  // Con el dedo también llega un pointerover: tocar otra cosa lo quita.
  document.addEventListener('pointerover', function (e) {{
    var trozo = e.target.closest('.anillo [data-trozo]');
    if (trozo) verTrozo(trozo);
    else dejarTrozo();
  }});
  document.addEventListener('focusin', function (e) {{
    var trozo = e.target.closest('.anillo [data-trozo]');
    if (trozo) verTrozo(trozo);
    else dejarTrozo();
  }});
  function plegadas() {{
    var v = document.documentElement.dataset.plegadas;
    return v ? v.split(' ') : [];
  }}
  function plegar(tarjeta) {{
    var clave = tarjeta.dataset.tarjeta;
    var lista = plegadas();
    var i = lista.indexOf(clave);
    if (i < 0) lista.push(clave);
    else lista.splice(i, 1);
    document.documentElement.dataset.plegadas = lista.join(' ');
    localStorage.setItem('{PLEGADAS}', lista.join(' '));
    pintarPlegadas();
  }}
  function pintarPlegadas() {{
    var lista = plegadas();
    document.querySelectorAll('.plegar').forEach(function (b) {{
      var clave = b.closest('.tarjeta').dataset.tarjeta;
      b.setAttribute('aria-expanded', lista.indexOf(clave) < 0);
    }});
    var todas = document.querySelector('.plegar-todas');
    var que = todasPlegadas() ? 'desplegar' : 'plegar';
    if (todas) todas.textContent = que + ' todas';
  }}
  function plegables() {{
    return [].map.call(document.querySelectorAll('.plegar'), function (b) {{
      return b.closest('.tarjeta').dataset.tarjeta;
    }});
  }}
  function todasPlegadas() {{
    var lista = plegadas();
    return plegables().every(function (k) {{ return lista.indexOf(k) >= 0; }});
  }}
  // Las que no están hoy (el «Tu 2026» de enero, la fantasma) se quedan como las
  // dejaste: si no, al volver a salir ya no estarían plegadas.
  function plegarTodas() {{
    var aqui = plegables();
    var lista = plegadas().filter(function (k) {{ return aqui.indexOf(k) < 0; }});
    if (!todasPlegadas()) lista = lista.concat(aqui);
    document.documentElement.dataset.plegadas = lista.join(' ');
    localStorage.setItem('{PLEGADAS}', lista.join(' '));
    vibrar('pliega');
    pintarPlegadas();
  }}
  pintarPlegadas();
  // El orden que eliges arrastrando. El refresco trae el de siempre, así que
  // se vuelve a poner tras cada uno.
  var deSiempre = [];
  function tarjetas() {{
    var main = document.querySelector('main');
    return [].filter.call(main.children, function (t) {{
      return t.dataset.tarjeta;
    }});
  }}
  function claves() {{
    return tarjetas().map(function (t) {{ return t.dataset.tarjeta; }});
  }}
  function ponerOrden(lista) {{
    var hay = tarjetas();
    var puestas = hay.filter(function (t) {{
      return lista.indexOf(t.dataset.tarjeta) >= 0;
    }}).sort(function (a, b) {{
      return lista.indexOf(a.dataset.tarjeta) - lista.indexOf(b.dataset.tarjeta);
    }});
    // Una que no estaba cuando ordenaste se queda en su sitio de siempre.
    var marcas = hay.map(function (t) {{
      var m = document.createComment('');
      t.before(m);
      return m;
    }});
    marcas.forEach(function (m, i) {{
      var t = hay[i];
      m.replaceWith(lista.indexOf(t.dataset.tarjeta) >= 0 ? puestas.shift() : t);
    }});
  }}
  function ordenar() {{
    deSiempre = claves();
    var guardado = localStorage.getItem('{ORDEN}');
    if (guardado) ponerOrden(guardado.split(' '));
    pintarOrden();
  }}
  function pintarOrden() {{
    var pie = document.querySelector('.de-siempre');
    if (pie) pie.hidden = !localStorage.getItem('{ORDEN}');
  }}
  function guardarOrden() {{
    var ahora = claves();
    if (ahora.join(' ') === deSiempre.join(' ')) localStorage.removeItem('{ORDEN}');
    else localStorage.setItem('{ORDEN}', ahora.join(' '));
    pintarOrden();
  }}
  function volverAlDeSiempre() {{
    localStorage.removeItem('{ORDEN}');
    ponerOrden(deSiempre);
    pintarOrden();
  }}
  // Mueve la tarjeta junto a otra y las demás se deslizan a su sitio nuevo.
  function moverJunto(t, otra) {{
    var lista = tarjetas();
    var antes = lista.map(function (el) {{ return el.getBoundingClientRect(); }});
    if (lista.indexOf(t) < lista.indexOf(otra)) otra.after(t);
    else otra.before(t);
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    lista.forEach(function (el, i) {{
      var r = el.getBoundingClientRect();
      var dx = antes[i].left - r.left;
      var dy = antes[i].top - r.top;
      if (Math.abs(dx) + Math.abs(dy) < 1) return;
      el.animate(
        [
          {{ transform: 'translate(' + dx + 'px,' + dy + 'px)' }},
          {{ transform: 'none' }}
        ],
        {{ duration: 220, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }}
      );
    }});
  }}
  // Las que has quitado no ocupan sitio: con las flechas hay que saltárselas.
  function seVe(t) {{ return t.getClientRects().length > 0; }}
  var elige = document.querySelector('.elige');
  function fuera() {{
    var v = document.documentElement.dataset.fuera;
    return v ? v.split(' ') : [];
  }}
  function guardarFuera(lista) {{
    ponerFuera(lista);
    if (lista.length) localStorage.setItem('{FUERA}', lista.join(' '));
    else localStorage.removeItem('{FUERA}');
    elige.querySelector('.elige__todas').disabled = !lista.length;
    pintarApartados();
  }}
  function ponerApartado(cual) {{
    var raiz = document.documentElement;
    if (cual) {{
      raiz.dataset.apartado = cual;
      localStorage.setItem('{APARTADO}', cual);
    }} else {{
      delete raiz.dataset.apartado;
      localStorage.removeItem('{APARTADO}');
    }}
    pintarApartados();
  }}
  // El botón se va si no queda ninguna suya: las has quitado todas con 🧩.
  function pintarApartados() {{
    var quitadas = fuera(), hay = claves();
    var suyas = {json.dumps({a: k for a, (_, k) in APARTADOS.items()})};
    var raiz = document.documentElement, puesto = raiz.dataset.apartado || '';
    var esta = false;
    document.querySelectorAll('.apartado').forEach(function (b) {{
      var cual = b.dataset.apartado;
      b.hidden = !!cual && !suyas[cual].some(function (k) {{
        return hay.indexOf(k) >= 0 && quitadas.indexOf(k) < 0;
      }});
      if (cual === puesto && !b.hidden) esta = true;
    }});
    // Sin olvidarlo: el de Hacienda puede volver en cuanto compres algo.
    if (!esta) {{
      delete raiz.dataset.apartado;
      puesto = '';
    }}
    document.querySelectorAll('.apartado').forEach(function (b) {{
      var si = b.dataset.apartado === puesto;
      b.setAttribute('aria-pressed', si);
      // En el móvil no caben todos: el elegido, a la vista.
      var nav = b.parentNode;
      if (si) nav.scrollLeft = b.offsetLeft - (nav.clientWidth - b.offsetWidth) / 2;
    }});
  }}
  pintarApartados();
  // Solo el nombre: ni lo de los span (la cuenta, el cambio de hoy) ni el «· 7 d».
  function nombreTarjeta(t) {{
    return [].map.call(t.querySelector('.plegar').childNodes, function (n) {{
      return n.nodeType === 3 ? n.textContent : '';
    }}).join('').split('·')[0].trim();
  }}
  function anchos() {{
    var v = document.documentElement.dataset.anchos;
    return v ? v.split(' ') : [];
  }}
  function esAncha(t) {{
    var suyo = anchos().filter(function (v) {{
      return v.split('-')[0] === t.dataset.tarjeta;
    }})[0];
    return suyo ? suyo.slice(-1) === '2' : t.classList.contains('tarjeta--ancha');
  }}
  function cambiarAncho(t) {{
    var clave = t.dataset.tarjeta, ancha = !esAncha(t);
    var lista = anchos().filter(function (v) {{ return v.split('-')[0] !== clave; }});
    // Si vuelve a como viene, no hay nada que recordar.
    if (ancha !== t.classList.contains('tarjeta--ancha')) {{
      lista.push(clave + (ancha ? '-2' : '-1'));
    }}
    ponerAnchos(lista);
    if (lista.length) localStorage.setItem('{ANCHOS}', lista.join(' '));
    else localStorage.removeItem('{ANCHOS}');
  }}
  function botonAncho(t) {{
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'elige__ancho';
    b.textContent = '↔';
    b.title = 'Más ancha o más estrecha';
    b.setAttribute('aria-label', nombreTarjeta(t) + ', ancha');
    b.setAttribute('aria-pressed', esAncha(t));
    b.addEventListener('click', function () {{
      cambiarAncho(t);
      b.setAttribute('aria-pressed', esAncha(t));
    }});
    return b;
  }}
  function elegirTarjetas() {{
    if (elige.open) return elige.close();
    var quitadas = fuera();
    var lista = elige.querySelector('.elige__lista');
    lista.textContent = '';
    tarjetas().forEach(function (t) {{
      var li = document.createElement('li');
      var fila = document.createElement('label');
      var caja = document.createElement('input');
      caja.type = 'checkbox';
      caja.setAttribute('role', 'switch');
      caja.value = t.dataset.tarjeta;
      caja.checked = quitadas.indexOf(t.dataset.tarjeta) < 0;
      fila.append(nombreTarjeta(t), caja);
      li.append(fila);
      // La gráfica siempre va entera: en medio hueco no se lee.
      if (t.dataset.tarjeta !== 'grafica') li.append(botonAncho(t));
      lista.append(li);
    }});
    guardarFuera(quitadas);
    elige.showModal();
  }}
  elige.addEventListener('change', function (e) {{
    var clave = e.target.value;
    var lista = fuera().filter(function (k) {{ return k !== clave; }});
    if (!e.target.checked) lista.push(clave);
    guardarFuera(lista);
  }});
  elige.addEventListener('click', function (e) {{
    if (e.target === elige || e.target.closest('.elige__listo')) elige.close();
    else if (e.target.closest('.elige__todas')) {{
      guardarFuera([]);
      elige.querySelectorAll('input').forEach(function (c) {{ c.checked = true; }});
    }}
  }});
  var llevar = document.querySelector('.llevar');
  var AJUSTES = {json.dumps(AJUSTES)}, MARCA = 'panel1:';
  function decirLlevar(texto) {{
    llevar.querySelector('.llevar__dice').textContent = texto;
  }}
  function codigoAjustes() {{
    var d = {{}};
    AJUSTES.forEach(function (k) {{
      var v = localStorage.getItem(k);
      if (v !== null) d[k] = v;
    }});
    return MARCA + btoa(JSON.stringify(d));
  }}
  // Lo que se pega puede venir de cualquiera, y las tarjetas quitadas acaban en una
  // hoja de estilos: solo pasan las claves que conozco y con letras de nombre. Vacío
  // vale: así se queda lo plegado cuando lo despliegas todo.
  function leerAjustes(texto) {{
    var t = texto.replace(/\\s+/g, '');
    if (t.indexOf(MARCA) !== 0) return null;
    try {{
      var d = JSON.parse(atob(t.slice(MARCA.length)));
      if (!d || typeof d !== 'object' || Array.isArray(d)) return null;
      var bien = Object.keys(d).every(function (k) {{
        return AJUSTES.indexOf(k) >= 0 && typeof d[k] === 'string' &&
          /^[a-z0-9 -]{{0,2000}}$/i.test(d[k]);
      }});
      return bien ? d : null;
    }} catch (e) {{ return null; }}
  }}
  function abrirLlevar() {{
    llevar.querySelector('.llevar__codigo').value = codigoAjustes();
    llevar.querySelector('.llevar__pegar').value = '';
    decirLlevar('');
    llevar.showModal();
    // Si no, el foco cae en el código y en el móvil sale el teclado.
    llevar.focus();
  }}
  function copiarAjustes() {{
    var caja = llevar.querySelector('.llevar__codigo');
    // Por la wifi, sin https, el navegador no deja copiar: se queda seleccionado.
    function aMano() {{
      caja.focus();
      caja.select();
      decirLlevar('No me deja copiarlo. Lo tienes seleccionado: cópialo tú.');
    }}
    if (!navigator.clipboard) return aMano();
    navigator.clipboard.writeText(caja.value).then(function () {{
      decirLlevar('Copiado. Ábrelo en el otro sitio y pégalo abajo.');
    }}, aMano);
  }}
  function ponerAjustes() {{
    var pegado = llevar.querySelector('.llevar__pegar');
    var d = leerAjustes(pegado.value);
    if (!d) {{
      temblar(pegado);
      return decirLlevar('Ese código no vale. Cópialo entero, empieza por ' + MARCA);
    }}
    AJUSTES.forEach(function (k) {{
      if (k in d) localStorage.setItem(k, d[k]);
      else localStorage.removeItem(k);
    }});
    // Lo que va en la dirección manda sobre lo guardado: fuera, y que lo ponga él.
    var url = new URL(location.href);
    {list(RECORDADOS)}.forEach(function (k) {{ url.searchParams.delete(k); }});
    url.hash = '';
    location.replace(url);
  }}
  llevar.addEventListener('click', function (e) {{
    if (e.target === llevar || e.target.closest('.llevar__cerrar')) llevar.close();
    else if (e.target.closest('.llevar__copiar')) copiarAjustes();
    else if (e.target.closest('.llevar__poner')) ponerAjustes();
  }});
  var todos = document.querySelector('.todos');
  function verTodos() {{
    var dentro = todos.querySelector('.todos__dentro');
    dentro.innerHTML = '<p class="vacio">Cargando…</p>';
    todos.showModal();
    fetch('movimientos.html' + location.search, {{ cache: 'no-store' }})
      .then(function (r) {{ return r.ok ? r.text() : Promise.reject(r.status); }})
      .then(function (html) {{
        dentro.innerHTML = html;
        filtrarTodos();
      }})
      .catch(function () {{
        dentro.innerHTML =
          '<p class="vacio">No he podido cargarlos. ¿Está el panel en marcha?</p>';
      }});
  }}
  function filtrarTodos() {{
    var cuenta = todos.querySelector('.todos__cuenta');
    var pide = {{}};
    todos.querySelectorAll('[data-filtro]').forEach(function (f) {{
      pide[f.dataset.filtro] = f.value;
    }});
    var nota = sinAcentos(pide.nota || '');
    var n = 0, suma = {{ compra: 0, venta: 0 }}, primera = true;
    todos.querySelectorAll('.todos__lista > li').forEach(function (li) {{
      var d = li.dataset;
      var entra = (!pide.cripto || d.cripto === pide.cripto) &&
        (!pide.tipo || d.tipo === pide.tipo) && (!pide.ano || d.ano === pide.ano) &&
        (!nota || sinAcentos(d.nota).indexOf(nota) !== -1);
      li.classList.toggle('fuera', !entra);
      li.classList.toggle('fila--primera', entra && primera);
      if (!entra) return;
      primera = false;
      n++;
      if (d.tipo in suma) suma[d.tipo] += parseFloat(d.coste);
    }});
    cuenta.textContent = n === 0 ? 'Ninguno con eso'
      : n === 1 ? '1 movimiento' : n + ' movimientos';
    [['compra', ' · comprado '], ['venta', ' · vendido ']].forEach(function (par) {{
      if (!suma[par[0]]) return;
      var p = suma[par[0]].toFixed(2).split('.');
      var cifra = document.createElement('span');
      cifra.className = 'dinero';
      cifra.textContent = cuenta.dataset.simbolo +
        p[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.') + ',' + p[1];
      cuenta.append(par[1], cifra);
    }});
    tapar();
  }}
  todos.addEventListener('input', filtrarTodos);
  todos.addEventListener('click', function (e) {{
    if (e.target === todos || e.target.closest('.todos__cerrar')) todos.close();
  }});
  var arrastre = null;
  document.addEventListener('pointerdown', function (e) {{
    var asa = e.target.closest('.asa');
    if (!asa || e.button > 0) return;
    e.preventDefault();
    asa.setPointerCapture(e.pointerId);
    arrastre = {{ t: asa.closest('.tarjeta'), ultima: null }};
    arrastre.t.classList.add('arrastrando');
    vibrar('coge');
  }});
  document.addEventListener('pointermove', function (e) {{
    if (!arrastre) return;
    var bajo = null;
    tarjetas().forEach(function (el) {{
      var r = el.getBoundingClientRect();
      if (e.clientX >= r.left && e.clientX <= r.right &&
          e.clientY >= r.top && e.clientY <= r.bottom) bajo = el;
    }});
    // Tras cambiar con una más alta, el puntero sigue encima de ella: sin esto
    // volverían a cambiarse una y otra vez.
    if (bajo !== arrastre.ultima) arrastre.ultima = null;
    if (bajo && bajo !== arrastre.t && !arrastre.ultima) {{
      moverJunto(arrastre.t, bajo);
      arrastre.ultima = bajo;
      vibrar('hueco');
    }}
    // Cerca del borde la página corre sola: si no, a las de abajo no llegas.
    if (e.clientY < 60) scrollBy(0, -14);
    else if (e.clientY > innerHeight - 60) scrollBy(0, 14);
  }});
  function soltar() {{
    if (!arrastre) return;
    arrastre.t.classList.remove('arrastrando');
    arrastre = null;
    vibrar('suelta');
    guardarOrden();
  }}
  document.addEventListener('pointerup', soltar);
  document.addEventListener('pointercancel', soltar);
  // Con el teclado: el asa enfocada y las flechas, de una en una.
  document.addEventListener('keydown', function (e) {{
    var asa = e.target.closest && e.target.closest('.asa');
    if (!asa) return;
    var atras = e.key === 'ArrowUp' || e.key === 'ArrowLeft';
    var alante = e.key === 'ArrowDown' || e.key === 'ArrowRight';
    if (!atras && !alante) return;
    e.preventDefault();
    var t = asa.closest('.tarjeta');
    var lista = tarjetas().filter(seVe);
    var otra = lista[lista.indexOf(t) + (atras ? -1 : 1)];
    if (!otra) return;
    moverJunto(t, otra);
    asa.focus();
    t.scrollIntoView({{ block: 'nearest' }});
    guardarOrden();
  }});
  ordenar();
  function irA(tarjeta, suave) {{
    // Si la tenías plegada, a lo que vas es a verla.
    if (plegadas().indexOf(tarjeta.dataset.tarjeta) >= 0) plegar(tarjeta);
    // Y si es de otro tema, se ven todas: si no, no habría a dónde bajar.
    if (!seVe(tarjeta)) ponerApartado('');
    var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    tarjeta.scrollIntoView({{ behavior: quieto || !suave ? 'auto' : 'smooth' }});
  }}
  function saltar(e, enlace) {{
    var tarjeta = document.getElementById('t-' + enlace.dataset.salto);
    if (!tarjeta) return;
    e.preventDefault();
    irA(tarjeta, true);
  }}
  // Al entrar por un atajo del icono (#t-alertas). El navegador ya baja solo, pero
  // antes de que las tarjetas se pongan en tu orden, y acaba en otra.
  function entrarPorAtajo() {{
    if (location.hash.indexOf('#t-') !== 0) return;
    var tarjeta = document.getElementById(location.hash.slice(1));
    if (tarjeta) irA(tarjeta, false);
    // Fuera de la dirección: si no, el mismo atajo otra vez no haría nada.
    history.replaceState(history.state, '', location.pathname + location.search);
  }}
  addEventListener('hashchange', entrarPorAtajo);
  // Se enciende la de la tarjeta que tienes delante.
  function marcarSalto() {{
    var enlaces = document.querySelectorAll('[data-salto]');
    var actual = null;
    enlaces.forEach(function (a) {{
      var t = document.getElementById('t-' + a.dataset.salto);
      if (t && seVe(t) && t.getBoundingClientRect().top < innerHeight * 0.4) actual = a;
    }});
    enlaces.forEach(function (a) {{
      a.classList.toggle('saltos--aqui', a === actual);
    }});
  }}
  addEventListener('scroll', marcarSalto, {{ passive: true }});
  marcarSalto();
  // En el móvil no hay title al pasar: al tocar un punto, lo dice la leyenda.
  document.addEventListener('click', function (e) {{
    var marca = e.target.closest('.detalle__zona .mov');
    if (!marca) return;
    var leyenda = marca.closest('.detalle-cripto').querySelector('.detalle__marcas');
    leyenda.textContent = marca.title;
  }});
  // [de, a, tramo]. Aquí fuera para que el refresco del minuto no la borre.
  var medida = null;
  function tramoPuesto() {{
    var b = document.querySelector('.tramo[aria-pressed="true"]');
    return b && b.dataset.tramo;
  }}
  function pintarMedida() {{
    var zona = document.querySelector('.grafica__zona[data-medir]');
    if (!zona) return;
    var banda = zona.querySelector('.medida');
    var d = JSON.parse(zona.dataset.medir), n = d.valores.length - 1;
    var hay = medida && medida[0] !== medida[1] && medida[2] === tramoPuesto() &&
      Math.max(medida[0], medida[1]) <= n;
    banda.hidden = !hay;
    zona.classList.toggle('midiendo', !!hay);
    if (!hay) return;
    // Da igual hacia dónde arrastres: siempre del más viejo al más nuevo.
    var a = Math.min(medida[0], medida[1]), b = Math.max(medida[0], medida[1]);
    var puntos = JSON.parse(zona.dataset.puntos);
    var dif = d.valores[b] - d.valores[a];
    var tono = Math.abs(dif) < 0.005 ? '' : dif > 0 ? 'sube' : 'baja';
    banda.className = 'medida' + (tono && ' medida--' + tono);
    banda.style.left = a / n * 100 + '%';
    banda.style.width = (b - a) / n * 100 + '%';
    var signo = dif < 0 ? '-' : '+';
    var p = Math.abs(dif).toFixed(2).split('.');
    var dinero = signo + d.simbolo +
      p[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.') + ',' + p[1];
    var trozos = oculto() ? [] : [dinero];
    if (d.valores[a]) {{
      trozos.push(signo + Math.abs(dif / d.valores[a] * 100).toFixed(2)
        .replace('.', ',') + ' %');
    }}
    var texto = banda.querySelector('.medida__texto');
    var cuanto = document.createElement('b');
    cuanto.textContent = trozos.join(' · ');
    texto.replaceChildren(cuanto, ' ' + puntos[a][0] + ' → ' + puntos[b][0]);
    // Pegado a un borde, el texto crece hacia dentro.
    texto.style.setProperty('--x', aLaVista((a + b) / 2 / n) * 100 + '%');
  }}
  // [desde, hasta, tramo], de 0 a 1. Fuera, como la medida, para el refresco.
  var acerca = null;
  function vista() {{
    return acerca && acerca[2] === tramoPuesto() ? acerca : [0, 1];
  }}
  // De un sitio de la gráfica entera a lo que es en lo que se ve, de 0 a 1.
  function aLaVista(g) {{
    var v = vista();
    return Math.min(1, Math.max(0, (g - v[0]) / (v[1] - v[0])));
  }}
  pintarTotal();
  tapar();
  // La gráfica se cambia entera en cada refresco: hay que volver a engancharla.
  function enganchar() {{
    var zona = document.querySelector('.grafica__zona[data-puntos]');
    if (!zona) return;
    var puntos = JSON.parse(zona.dataset.puntos);
    var linea = zona.querySelector('.cursor');
    var punto = zona.querySelector('.cursor__punto');
    var texto = zona.querySelector('.cursor__texto');
    var corte = zona.querySelector('.grafica__corte');
    var boton = zona.parentNode.querySelector('.repetir');
    var paso = null;
    function ponerEn(i) {{
      var p = puntos[i];
      var x = (i / (puntos.length - 1) * 100) + '%';
      linea.style.left = punto.style.left = texto.style.left = x;
      texto.style.setProperty('--x', aLaVista(i / (puntos.length - 1)) * 100 + '%');
      punto.style.top = p[2] + '%';
      var btc = p[3] ? ' · en bitcoin ' + (oculto() ? '•••' : p[3]) : '';
      // La compra va debajo: en una línea, en el móvil no cabe.
      var mov = p[4] ? '\\n' + p[4] : '';
      texto.textContent = (oculto() ? '•••' : p[1]) + btc + ' · ' + p[0] + mov;
      texto.classList.toggle('cursor__texto--dos', !!p[4]);
      zona.classList.add('viendo');
    }}
    function parar() {{
      clearTimeout(paso);
      paso = null;
      zona.classList.remove('repitiendo');
      corte.setAttribute('width', {ANCHO});
      boton.textContent = '▶ Ver cómo fue';
    }}
    // La semana en unos seis segundos, dibujándose de izquierda a derecha.
    function repetir() {{
      if (paso !== null) {{
        parar();
        zona.classList.remove('viendo');
        return;
      }}
      var i = 0;
      boton.textContent = '■ Parar';
      medida = null;
      pintarMedida();
      zona.classList.add('repitiendo');
      (function siguiente() {{
        // Si el refresco del minuto ha cambiado la gráfica, esta ya no está.
        if (!zona.isConnected) return;
        corte.setAttribute('width', i / (puntos.length - 1) * {ANCHO});
        ponerEn(i);
        if (i++ < puntos.length - 1) {{
          paso = setTimeout(siguiente, 6000 / puntos.length);
        }} else {{
          paso = null;
          zona.classList.remove('repitiendo');
          boton.textContent = '↻ Otra vez';
        }}
      }})();
    }}
    function enLaZona(x) {{
      var caja = zona.getBoundingClientRect();
      return Math.min(1, Math.max(0, (x - caja.left) / caja.width));
    }}
    function cual(e) {{
      var v = vista();
      var g = v[0] + enLaZona(e.clientX) * (v[1] - v[0]);
      return Math.round(g * (puntos.length - 1));
    }}
    var midiendo = false;
    function mirar(e) {{
      if (pinza) return;
      if (paso !== null) parar();
      var i = cual(e);
      ponerEn(i);
      if (!midiendo) return;
      medida[1] = i;
      pintarMedida();
    }}
    // Un toque sin arrastrar deja los dos en el mismo punto: así se quita.
    function empezar(e) {{
      if (e.button !== 0 || !e.isPrimary) return;
      var i = cual(e);
      midiendo = true;
      medida = [i, i, tramoPuesto()];
      // Para seguir midiendo aunque el ratón se salga de la gráfica.
      zona.setPointerCapture(e.pointerId);
    }}
    zona.addEventListener('pointerdown', empezar);
    zona.addEventListener('pointerup', function () {{ midiendo = false; }});
    zona.addEventListener('pointercancel', function () {{
      // Era para bajar por la página, no para medir.
      if (midiendo) medida = null;
      midiendo = false;
      pintarMedida();
    }});
    boton.addEventListener('click', repetir);
    zona.addEventListener('pointermove', mirar);
    zona.addEventListener('pointerdown', mirar);
    zona.addEventListener('pointerleave', function () {{
      if (paso === null) zona.classList.remove('viendo');
    }});

    // Acercar: con menos de ocho puntos ya no se ve la forma.
    var fechas = zona.parentNode.querySelector('.grafica__fechas');
    var bordes = [fechas.firstElementChild, fechas.lastElementChild];
    var deSiempre = bordes.map(function (b) {{ return b.textContent; }});
    var entera = zona.parentNode.querySelector('.entera');
    var MENOS = Math.min(1, 8 / (puntos.length - 1));
    function pintarAcerca() {{
      var v = vista(), n = puntos.length - 1;
      var dentro = v[1] - v[0] < 1;
      zona.classList.toggle('acercada', dentro);
      zona.style.setProperty('--zoom', 1 / (v[1] - v[0]));
      zona.style.setProperty('--desde', v[0]);
      entera.hidden = !dentro;
      bordes[0].textContent = dentro ? puntos[Math.round(v[0] * n)][0] : deSiempre[0];
      bordes[1].textContent = dentro ? puntos[Math.round(v[1] * n)][0] : deSiempre[1];
    }}
    function acercar(a, ancho) {{
      ancho = Math.min(1, Math.max(MENOS, ancho));
      a = Math.min(1 - ancho, Math.max(0, a));
      acerca = ancho > 0.999 ? null : [a, a + ancho, tramoPuesto()];
      pintarAcerca();
      zona.classList.remove('viendo');
    }}
    // Ctrl + rueda, que es también lo que manda pellizcar en el trackpad del Mac.
    // La rueda sola sigue bajando por la página; de lado, mueve lo acercado.
    zona.addEventListener('wheel', function (e) {{
      var v = vista(), ancho = v[1] - v[0];
      if (e.ctrlKey) {{
        e.preventDefault();
        var f = enLaZona(e.clientX), g = v[0] + f * ancho;
        var nuevo = ancho * Math.exp(Math.max(-1, Math.min(1, e.deltaY * 0.01)));
        acercar(g - f * Math.min(1, Math.max(MENOS, nuevo)), nuevo);
      }} else if (ancho < 1 && Math.abs(e.deltaX) > Math.abs(e.deltaY)) {{
        e.preventDefault();
        acercar(v[0] + e.deltaX / zona.clientWidth * ancho, ancho);
      }}
    }}, {{ passive: false }});
    // Con dos dedos: el sitio de la gráfica que queda entre ellos se queda ahí.
    var pinza = null;
    function dedos(e) {{
      var a = e.touches[0].clientX, b = e.touches[1].clientX;
      return {{ medio: enLaZona((a + b) / 2), separados: Math.abs(a - b) }};
    }}
    zona.addEventListener('touchstart', function (e) {{
      if (e.touches.length !== 2) return;
      // El primer dedo ya había empezado a medir: no era eso.
      midiendo = false;
      medida = null;
      pintarMedida();
      zona.classList.remove('viendo');
      var d = dedos(e), v = vista();
      pinza = {{
        g: v[0] + d.medio * (v[1] - v[0]),
        ancho: v[1] - v[0],
        separados: Math.max(1, d.separados),
      }};
    }}, {{ passive: true }});
    zona.addEventListener('touchmove', function (e) {{
      if (!pinza || e.touches.length !== 2) return;
      // Si no, el navegador se pone a bajar por la página y la corta.
      e.preventDefault();
      var d = dedos(e);
      var ancho = Math.min(1, Math.max(MENOS,
        pinza.ancho * pinza.separados / Math.max(1, d.separados)));
      acercar(pinza.g - d.medio * ancho, ancho);
    }}, {{ passive: false }});
    zona.addEventListener('touchend', function (e) {{
      if (e.touches.length < 2) pinza = null;
    }});
    zona.addEventListener('dblclick', function () {{
      if (acerca) acercar(0, 1);
    }});
    entera.addEventListener('click', function () {{ acercar(0, 1); }});
    pintarAcerca();
    pintarMedida();
  }}
  enganchar();
  // Las tres líneas de la gráfica, por si hay que pasar de unas a otras.
  var LINEAS = ['.grafica__linea', '.grafica__area', '.grafica__btc'];
  var NUMERO = /-?\\d+(?:\\.\\d+)?/g;
  function quieto() {{
    return matchMedia('(prefers-reduced-motion: reduce)').matches;
  }}
  function trazos() {{
    var svg = document.querySelector('.grafica__zona svg');
    if (!svg) return null;
    return LINEAS.map(function (s) {{
      var el = svg.querySelector(s);
      return el ? el.getAttribute('d') : null;
    }});
  }}
  // Suave al principio y frenando al final, como --suave-curva.
  function frena(t) {{ return 1 - Math.pow(1 - t, 3); }}
  function animar(ms, cada, fin) {{
    var desde = performance.now();
    (function paso(ahora) {{
      // El primer fotograma puede traer una hora de justo antes de empezar.
      var t = Math.min(1, Math.max(0, (ahora - desde) / ms));
      cada(frena(t));
      if (t < 1) requestAnimationFrame(paso);
      else if (fin) fin();
    }})(desde);
  }}
  // En papel siempre en claro, y la gráfica entera aunque se esté dibujando. Aquí y
  // no en el botón, para que valga también con Ctrl+P.
  var temaDeAntes = null;
  addEventListener('beforeprint', function () {{
    var raiz = document.documentElement;
    if (temaDeAntes === null) temaDeAntes = raiz.dataset.tema || '';
    raiz.dataset.tema = 'claro';
    var corte = document.querySelector('.grafica__corte');
    if (corte) corte.setAttribute('width', {ANCHO});
  }});
  addEventListener('afterprint', function () {{
    if (temaDeAntes) document.documentElement.dataset.tema = temaDeAntes;
    else delete document.documentElement.dataset.tema;
    temaDeAntes = null;
  }});
  // Se dibuja de izquierda a derecha con el mismo corte que "Ver cómo fue".
  function dibujar() {{
    var corte = document.querySelector('.grafica__corte');
    if (!corte || quieto()) return;
    animar(900, function (t) {{ corte.setAttribute('width', t * {ANCHO}); }});
  }}
  // Al cambiar de tramo la línea vieja se convierte en la nueva, punto a punto.
  // Si no tienen los mismos puntos (una con pocos datos), se dibuja de cero.
  function morfar(antes) {{
    var zona = document.querySelector('.grafica__zona');
    var svg = zona && zona.querySelector('svg');
    if (!svg || !antes || quieto()) return dibujar();
    var pares = [];
    for (var i = 0; i < LINEAS.length; i++) {{
      var el = svg.querySelector(LINEAS[i]);
      if (!el || !antes[i]) continue;
      var nuevo = el.getAttribute('d');
      var a = antes[i].match(NUMERO).map(Number);
      var b = nuevo.match(NUMERO).map(Number);
      if (a.length !== b.length) return dibujar();
      pares.push({{ el: el, a: a, b: b, d: nuevo, trozos: nuevo.split(NUMERO) }});
    }}
    if (!pares.length) return dibujar();
    zona.classList.add('cambiando');
    animar(650, function (t) {{
      pares.forEach(function (p) {{
        var d = p.trozos[0];
        for (var j = 0; j < p.b.length; j++) {{
          d += (p.a[j] + (p.b[j] - p.a[j]) * t).toFixed(1) + p.trozos[j + 1];
        }}
        p.el.setAttribute('d', d);
      }});
    }}, function () {{
      pares.forEach(function (p) {{ p.el.setAttribute('d', p.d); }});
      zona.classList.remove('cambiando');
    }});
  }}
  var antesTramo = null;
  dibujar();
  // Dónde está el ratón dentro de la tarjeta, para el brillo del borde. Una
  // vez por fotograma: pointermove llega muchas más veces.
  if (matchMedia('(hover: hover) and (pointer: fine)').matches) {{
    var raton = null;
    document.addEventListener('pointermove', function (e) {{
      if (raton === null) requestAnimationFrame(function () {{
        var t = raton.target.closest && raton.target.closest('.tarjeta, .cabecera');
        if (t) {{
          var caja = t.getBoundingClientRect();
          t.style.setProperty('--mx', (raton.clientX - caja.left) + 'px');
          t.style.setProperty('--my', (raton.clientY - caja.top) + 'px');
        }}
        raton = null;
      }});
      raton = e;
    }}, {{ passive: true }});
  }}
  // El calendario puede no caber en el móvil: que se vea lo último, no enero.
  function alFinal() {{
    document.querySelectorAll('.cal__scroll').forEach(function (el) {{
      el.scrollLeft = el.scrollWidth;
    }});
  }}
  alFinal();
  // Se mira en cada scroll y no con IntersectionObserver: el refresco cambia
  // la cabecera entera y habría que volver a engancharlo.
  function verFija() {{
    var fija = document.querySelector('.fija');
    var cabecera = document.querySelector('.cabecera');
    if (!fija || !cabecera) return;
    fija.classList.toggle('fija--ver', cabecera.getBoundingClientRect().bottom < 0);
  }}
  addEventListener('scroll', verFija, {{ passive: true }});
  // La raya de lo leído y el botón de volver. Es poca cuenta: va en cada scroll.
  function verLeido() {{
    var alto = document.documentElement.scrollHeight - innerHeight;
    var hecho = alto > 0 ? Math.min(1, scrollY / alto) : 0;
    document.documentElement.style.setProperty('--leido', hecho.toFixed(4));
    var arriba = document.querySelector('.arriba');
    var ver = scrollY > innerHeight * 1.5;
    arriba.classList.toggle('arriba--ver', ver);
    arriba.tabIndex = ver ? 0 : -1;
  }}
  addEventListener('scroll', verLeido, {{ passive: true }});
  addEventListener('resize', verLeido);
  verLeido();
  document.querySelector('.arriba').addEventListener('click', function () {{
    var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    scrollTo({{ top: 0, behavior: quieto ? 'auto' : 'smooth' }});
    // Que el foco no se quede en un botón que desaparece.
    document.querySelector('.saltar').focus({{ preventScroll: true }});
  }});
  // El refresco rehace la cinta y volvería a empezar: la pongo donde toca por la hora.
  function seguirCinta() {{
    var pista = document.querySelector('.cinta__pista');
    if (!pista) return;
    var vuelta = parseFloat(getComputedStyle(pista).animationDuration) * 1000;
    if (vuelta) pista.style.animationDelay = -(Date.now() % vuelta) + 'ms';
  }}
  seguirCinta();
  // Instalada no hay barra del navegador, y con ella se iba la forma de recargar.
  (function () {{
    var app = matchMedia('(display-mode: standalone)').matches || navigator.standalone;
    var bola = document.querySelector('.tirar');
    if (!app || !bola) return;
    var TOPE = 70;
    var desde = null;
    var bajado = 0;
    function poner(y) {{
      bola.style.transform = 'translate(-50%, ' + y + 'px) rotate(' + y * 4 + 'deg)';
      bola.style.opacity = Math.min(y / TOPE, 1);
      bola.classList.toggle('tirar--listo', y >= TOPE);
    }}
    function esperar() {{
      // El refresco cambia la cabecera entera: cuando ya no carga, ha terminado.
      if (document.querySelector('.estado--cargando')) return setTimeout(esperar, 150);
      bola.classList.remove('tirar--gira', 'tirar--listo');
      bola.style.transform = '';
      bola.style.opacity = '';
    }}
    addEventListener('touchstart', function (e) {{
      // En la gráfica, el calendario y los deslizadores el dedo ya hace otra cosa.
      var otro = e.target.closest('.grafica__zona, .cal__scroll, input, dialog');
      desde = scrollY <= 0 && !otro ? e.touches[0].clientY : null;
      bajado = 0;
    }}, {{ passive: true }});
    addEventListener('touchmove', function (e) {{
      if (desde === null) return;
      // Con resistencia: el doble de dedo que de bola, como en las apps.
      bajado = Math.max(0, Math.min((e.touches[0].clientY - desde) / 2, TOPE * 1.3));
      bola.classList.add('tirar--mueve');
      poner(bajado);
    }}, {{ passive: true }});
    addEventListener('touchend', function () {{
      if (desde === null) return;
      desde = null;
      bola.classList.remove('tirar--mueve');
      if (bajado < TOPE) return poner(0);
      poner(TOPE);
      bola.classList.add('tirar--gira');
      refrescar();
      esperar();
    }});
  }})();
  // Solo al abrir: en cada refresco contaría desde cero y marearía.
  function contar() {{
    var el = document.querySelector('.total .dinero');
    var quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!el || oculto() || quieto) return;
    var texto = el.dataset.v;
    var c = leerCifra(texto);
    if (!c) return;
    var inicio = Date.now();
    // Con setTimeout y no requestAnimationFrame: sin fotogramas (pestaña de fondo,
    // Chrome sin ventana) este se quedaba a medias y la página no terminaba de entrar.
    function paso() {{
      // Si lo tapas a mitad, que no siga escribiendo la cifra encima.
      if (oculto() || el.dataset.v !== texto) return;
      var x = Math.min(1, (Date.now() - inicio) / 700);
      var suave = 1 - Math.pow(1 - x, 3);
      el.textContent = x < 1
        ? c.antes + escribirCifra(c.n * suave, c.dec) + c.despues : texto;
      partirTotal(el);
      if (x < 1) setTimeout(paso, 16);
    }}
    paso();
  }}
  contar();
  // El precio de cada fila antes de refrescar, para ver hacia dónde se ha movido.
  function precios() {{
    var mapa = {{}};
    document.querySelectorAll('[data-cotiza]').forEach(function (el) {{
      mapa[el.dataset.pk] = parseFloat(el.dataset.cotiza);
    }});
    return mapa;
  }}
  function destellar(antes) {{
    document.querySelectorAll('[data-cotiza]').forEach(function (el) {{
      var viejo = antes[el.dataset.pk];
      var nuevo = parseFloat(el.dataset.cotiza);
      if (viejo === undefined || nuevo === viejo) return;
      el.classList.add(nuevo > viejo ? 'destello--sube' : 'destello--baja');
    }});
  }}
  // Al cambiar el orden, cada fila sale de donde estaba y se desliza a su sitio
  // nuevo, en vez de saltar.
  var LISTAS = '.lista--cartera > li, .lista--vigilo > li';
  function posiciones() {{
    var mapa = {{}};
    document.querySelectorAll(LISTAS).forEach(function (el) {{
      var k = el.dataset.pk || el.id;
      if (k) mapa[k] = el.getBoundingClientRect().top;
    }});
    return mapa;
  }}
  function deslizar(antes) {{
    // En el refresco de cada minuto, si el orden es el mismo, no se mueve nada:
    // que la cabecera crezca una línea no es motivo para que bailen las filas.
    var ahora = posiciones();
    if (Object.keys(ahora).join() === Object.keys(antes).join()) return;
    var mover = [];
    document.querySelectorAll(LISTAS).forEach(function (el) {{
      var k = el.dataset.pk || el.id;
      var dy = k in antes ? antes[k] - el.getBoundingClientRect().top : 0;
      if (Math.abs(dy) < 1) return;
      el.style.transition = 'none';
      el.style.transform = 'translateY(' + dy + 'px)';
      mover.push(el);
    }});
    if (!mover.length) return;
    // Lee el layout para que el navegador se entere del punto de partida.
    document.body.offsetHeight;
    mover.forEach(function (el) {{
      el.classList.add('deslizando');
      el.style.transition = '';
      el.style.transform = '';
      el.addEventListener('transitionend', function () {{
        el.classList.remove('deslizando');
      }}, {{ once: true }});
    }});
  }}
  function cifras(raiz) {{
    var mapa = {{}};
    raiz.querySelectorAll('[data-k]').forEach(function (el) {{
      mapa[el.dataset.k] = el.textContent.trim();
    }});
    return mapa;
  }}
  // Lo que rueda es solo la cifra: en una fila con su % al lado, el span de dinero.
  function rodable(el) {{
    return el.querySelector('.dinero') || (el.children.length ? null : el);
  }}
  function textos() {{
    var mapa = {{}};
    document.querySelectorAll('[data-k]').forEach(function (el) {{
      var r = rodable(el);
      if (r) mapa[el.dataset.k] = r.textContent;
    }});
    return mapa;
  }}
  // Las cifras van en español: 1.234,56. Solo la primera; el signo, delante.
  function leerCifra(t) {{
    var m = /\\d[\\d.]*(,\\d+)?/.exec(t);
    if (!m) return null;
    return {{
      n: parseFloat(m[0].replace(/\\./g, '').replace(',', '.')),
      dec: m[1] ? m[1].length - 1 : 0,
      antes: t.slice(0, m.index),
      despues: t.slice(m.index + m[0].length),
    }};
  }}
  function escribirCifra(n, dec) {{
    var partes = n.toFixed(dec).split('.');
    partes[0] = partes[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.');
    return partes.join(',');
  }}
  function rodar(antes) {{
    if (oculto() || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    document.querySelectorAll('[data-k]').forEach(function (el) {{
      var r = rodable(el);
      var viejo = r && leerCifra(antes[el.dataset.k] || '');
      var nuevo = r && leerCifra(r.textContent);
      // Si cambia el signo, de -3 a +2 pasaría por un "+0" raro: mejor de golpe.
      if (!viejo || !nuevo || viejo.n === nuevo.n) return;
      if (viejo.antes !== nuevo.antes) return;
      var final = r.textContent, puesta = r.dataset.v;
      var inicio = performance.now();
      (function paso(ahora) {{
        // Si tapas las cifras a medias, que no las vuelva a destapar.
        if (oculto() || !r.isConnected || r.dataset.v !== puesta) return;
        var t = Math.min(1, (ahora - inicio) / 700);
        var suave = 1 - Math.pow(1 - t, 3);
        var n = viejo.n + (nuevo.n - viejo.n) * suave;
        r.textContent = t < 1
          ? nuevo.antes + escribirCifra(n, nuevo.dec) + nuevo.despues
          : final;
        partirTotal(r);
        if (t < 1) requestAnimationFrame(paso);
      }})(inicio);
    }});
  }}
  var ultimo = Date.now();
  function cuenta() {{
    var anillo = document.querySelector('.estado__anillo');
    if (!anillo) return;
    var queda = Math.max(0, 1 - (Date.now() - ultimo) / cada);
    anillo.style.setProperty('--queda', queda.toFixed(3));
    anillo.parentNode.title = queda > 0
      ? 'Actualizar ahora (R) · sola en ' + Math.ceil(queda * cada / 1000) + ' s'
      : 'Actualizar ahora (R)';
  }}
  setInterval(cuenta, 1000);
  function refrescar() {{
    var estado = document.querySelector('.estado');
    // Un segundo toque mientras carga no lanza otra petición.
    if (estado && estado.classList.contains('estado--cargando')) return;
    if (estado) estado.classList.add('estado--cargando');
    ultimo = Date.now();
    fetch(location.href, {{ cache: 'no-store' }})
      .then(function (r) {{ return r.ok ? r.text() : Promise.reject(r.status); }})
      .then(function (html) {{
        var nuevo = new DOMParser().parseFromString(html, 'text/html');
        var antes = cifras(document);
        var antesRueda = textos();
        var antesPrecios = precios();
        var antesSitio = posiciones();
        document.documentElement.classList.add('recargado');
        var seguirEscribiendo = dondeEscribes();
        document.querySelector('main').replaceWith(nuevo.querySelector('main'));
        // El fondo va en body, que no se cambia: el tono del día, a mano.
        document.body.className = nuevo.body.className;
        document.body.style.cssText = nuevo.body.style.cssText;
        ponerHora(new Date());
        titulo = nuevo.title;
        ordenar();
        enganchar();
        if (antesTramo) {{
          morfar(antesTramo);
          antesTramo = null;
        }}
        reabrir();
        pintarVista();
        pintarTinte();
        ponerEstrellas();
        pintarLineas();
        filtrar();
        destellar(antesPrecios);
        deslizar(antesSitio);
        pintarTema();
        pintarCompacto();
        alFinal();
        verFija();
        seguirCinta();
        simular();
        convertir();
        seguirEscribiendo();
        calcularPlan();
        pintarCampana();
        pintarPlegadas();
        pintarApartados();
        avisarNuevos();
        celebrar();
        pintarNumero();
        pintarVisita();
        marcarAsoma();
        document.querySelector('link[rel=icon]').href =
          nuevo.querySelector('link[rel=icon]').href;
        pintarTotal();
        tapar();
        rodar(antesRueda);
        document.querySelectorAll('[data-k]').forEach(function (el) {{
          var k = el.dataset.k;
          if (k in antes && antes[k] !== el.textContent.trim()) {{
            el.classList.add('latido');
          }}
        }});
      }})
      // Si el panel se ha caído, se queda lo último que había, avisando.
      .catch(function () {{
        if (estado) estado.classList.remove('estado--cargando');
        sinConexion();
      }});
  }}
  // Lo que se ha movido lo que tenías la última vez que miraste, con las cantidades
  // de entonces: si compraste entre medias, eso no es que haya subido.
  var VISITA = 'panel-visita', HORA = 3600000;
  function leerVisita(donde) {{
    try {{ return JSON.parse(donde.getItem(VISITA)); }}
    catch (e) {{ return null; }}
  }}
  // Al recargar, pagehide ya ha guardado la foto de ahora: la de comparar se queda
  // en la pestaña, o tirar para actualizar te borraría la línea.
  var visita = leerVisita(sessionStorage) || leerVisita(localStorage);
  if (visita) sessionStorage.setItem(VISITA, JSON.stringify(visita));
  function desdeVisita(antes, ahora) {{
    var mov = 0, base = 0, lista = [];
    Object.keys(antes.c).forEach(function (id) {{
      var a = antes.c[id], b = ahora.c[id];
      if (!b || !a[1]) return;
      mov += a[0] * (b[1] - a[1]);
      base += a[0] * a[1];
      lista.push({{ id: id, pct: (b[1] / a[1] - 1) * 100 }});
    }});
    if (!base) return null;
    lista.sort(function (x, y) {{ return Math.abs(y.pct) - Math.abs(x.pct); }});
    // Por debajo del 1 % no es moverse, es el ruido de siempre.
    var top = lista.filter(function (x) {{ return Math.abs(x.pct) >= 1; }});
    return {{ mov: mov, pct: mov / base * 100, top: top.slice(0, 2) }};
  }}
  function haceCuanto(ms) {{
    var h = Math.floor(ms / HORA), d = Math.floor(h / 24);
    if (h < 24) return h === 1 ? 'hace 1 hora' : 'hace ' + h + ' horas';
    if (d === 1) return 'ayer';
    return d < 60 ? 'hace ' + d + ' días' : 'hace más de dos meses';
  }}
  function guardarVisita() {{
    var el = document.querySelector('[data-visita]');
    if (!el) return;
    var d = JSON.parse(el.dataset.visita);
    d.t = Date.now();
    localStorage.setItem(VISITA, JSON.stringify(d));
  }}
  function pintarVisita() {{
    var el = document.querySelector('[data-visita]');
    if (!el) return;
    var ahora = JSON.parse(el.dataset.visita);
    var r = visita && visita.c && visita.moneda === ahora.moneda &&
      Date.now() - visita.t >= HORA ? desdeVisita(visita, ahora) : null;
    el.hidden = !r;
    if (!r) return;
    var cuando = '👋 Desde tu última visita, ' + haceCuanto(Date.now() - visita.t);
    if (Math.abs(r.pct) < 0.005) {{
      el.textContent = cuando + ', sigue igual';
      return;
    }}
    var p = Math.abs(r.mov).toFixed(2).split('.');
    var dinero = (r.mov < 0 ? '-' : '+') + ahora.simbolo +
      p[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.') + ',' + p[1];
    function pct(x, n) {{
      return (x > 0 ? '+' : '') + x.toFixed(n).replace('.', ',') + ' %';
    }}
    var cifra = document.createElement('span');
    cifra.className = 'dinero';
    cifra.dataset.v = dinero;
    cifra.textContent = oculto() ? '•••' : dinero;
    var b = document.createElement('b');
    b.className = r.mov > 0 ? 'num--sube' : 'num--baja';
    b.append(cifra, ' · ' + pct(r.pct, 2));
    el.replaceChildren(cuando + ': ', b);
    r.top.forEach(function (x) {{
      var fila = document.querySelector('.fila[data-pk="c-' + x.id + '"] small');
      if (!fila) return;
      var marca = document.createElement('span');
      marca.className = 'fila__visita ' + (x.pct > 0 ? 'num--sube' : 'num--baja');
      marca.textContent = pct(x.pct, 1) + ' desde tu visita';
      fila.append(marca);
    }});
  }}
  pintarVisita();
  function marcarAsoma() {{
    if (!window.CSS || !CSS.supports('animation-timeline: view()')) return;
    document.querySelectorAll('.tarjeta.seccion').forEach(function (t) {{
      if (t.getBoundingClientRect().top > innerHeight) t.classList.add('asoma');
    }});
  }}
  marcarAsoma();
  // pagehide por Safari en el móvil, que al cerrar no siempre avisa de lo otro.
  window.addEventListener('pagehide', guardarVisita);
  document.addEventListener('visibilitychange', function () {{
    if (document.hidden) {{
      guardarVisita();
      return;
    }}
    var s = leerVisita(localStorage);
    if (s && Date.now() - s.t >= HORA) {{
      visita = s;
      sessionStorage.setItem(VISITA, JSON.stringify(s));
      pintarVisita();
    }}
  }});
  // «Tu año» en historias. Pasa sola al llenarse la barra, así que con menos
  // movimiento (sin animaciones) no pasa sola: se va tocando.
  var hist = document.querySelector('.historias');
  if (hist) {{
    var pasos = [].slice.call(hist.querySelectorAll('.historia'));
    var rayas = [].slice.call(hist.querySelectorAll('.historias__barras span'));
    var paso = 0, apretado = 0;
    var irHistoria = function (n) {{
      if (n < 0) n = 0;
      if (n >= pasos.length) {{ hist.close(); return; }}
      paso = n;
      pasos.forEach(function (h, i) {{ h.classList.toggle('actual', i === n); }});
      rayas.forEach(function (r, i) {{
        r.classList.remove('actual');
        r.classList.toggle('hecha', i < n);
      }});
      // Quitar y poner en el mismo frame no reinicia la animación: sin el
      // offsetWidth, volver a la misma historia dejaría la barra llena.
      void rayas[n].offsetWidth;
      rayas[n].classList.add('actual');
      hist.classList.remove('historias--parada');
    }};
    var verHistorias = function () {{
      hist.showModal();
      // Si no, Chrome enfoca la ✕ y sale con su anillo, como si fueras a cerrar.
      hist.focus();
      irHistoria(0);
    }};
    document.addEventListener('click', function (e) {{
      if (e.target.closest('.anual__historias')) verHistorias();
    }});
    hist.addEventListener('animationend', function (e) {{
      // La última se queda: tiene los botones.
      if (e.animationName === 'llenar' && paso < pasos.length - 1) irHistoria(paso + 1);
    }});
    hist.addEventListener('pointerdown', function (e) {{
      if (e.target.closest('button')) return;
      apretado = Date.now();
      hist.classList.add('historias--parada');
    }});
    hist.addEventListener('pointerup', function (e) {{
      if (!apretado) return;
      var largo = Date.now() - apretado;
      apretado = 0;
      hist.classList.remove('historias--parada');
      // Dejar el dedo es para leer con calma, no para pasar.
      if (largo > 300) return;
      var caja = hist.getBoundingClientRect();
      irHistoria(paso + (e.clientX - caja.left < caja.width / 3 ? -1 : 1));
    }});
    hist.addEventListener('pointercancel', function () {{
      apretado = 0;
      hist.classList.remove('historias--parada');
    }});
    hist.addEventListener('click', function (e) {{
      if (e.target.closest('.historias__cerrar, .historias__fin')) hist.close();
      else if (e.target.closest('.historias__otra')) irHistoria(0);
    }});
    hist.addEventListener('keydown', function (e) {{
      if (e.key === 'ArrowRight') irHistoria(paso + 1);
      else if (e.key === 'ArrowLeft') irHistoria(paso - 1);
      else if (e.key === ' ') {{
        e.preventDefault();
        hist.classList.toggle('historias--parada');
      }}
    }});
    hist.addEventListener('close', function () {{
      pasos.forEach(function (h) {{ h.classList.remove('actual'); }});
      rayas.forEach(function (r) {{ r.classList.remove('actual', 'hecha'); }});
    }});
  }}
  // Los title salen en una burbuja propia. Con el dedo, se toca lo que la lleva y
  // sale; tocando fuera, se va. Los botones hacen lo suyo, no la sacan.
  var burbuja = document.createElement('div');
  burbuja.className = 'burbuja';
  burbuja.id = 'burbuja';
  burbuja.setAttribute('role', 'tooltip');
  burbuja.hidden = true;
  document.body.appendChild(burbuja);
  var conBurbuja = null;
  var conDedo = false;
  var seVa;
  function deBurbuja(el) {{
    var con = el && el.closest && el.closest('[title], [data-burbuja]');
    if (!con || con === document.documentElement) return null;
    // Se quita en cuanto pasas por encima, antes de que salga la del navegador.
    // Lo que lo vuelve a poner por JS (el banco, el ojo) se pasa en la siguiente.
    if (con.hasAttribute('title')) {{
      var texto = con.getAttribute('title');
      con.removeAttribute('title');
      if (!texto) return null;
      con.dataset.burbuja = texto;
      // Los que solo llevan un emoji se quedarían sin nombre.
      if (!con.hasAttribute('aria-label') && !con.textContent.trim()) {{
        con.setAttribute('aria-label', texto);
      }}
      else con.setAttribute('aria-description', texto);
    }}
    return con.dataset.burbuja ? con : null;
  }}
  // texto es para decir algo una vez, sin cambiar lo que pone la suya.
  function ponerBurbuja(con, texto) {{
    conBurbuja = con;
    clearTimeout(seVa);
    if (texto) seVa = setTimeout(quitarBurbuja, 1500);
    var ficha = !texto && con.querySelector(':scope > template');
    burbuja.classList.toggle('burbuja--ficha', !!ficha);
    if (ficha) burbuja.replaceChildren(ficha.content.cloneNode(true));
    else burbuja.textContent = texto || con.dataset.burbuja;
    burbuja.hidden = false;
    var r = con.getBoundingClientRect();
    var b = burbuja.getBoundingClientRect();
    var x = Math.min(Math.max(8, r.left + r.width / 2 - b.width / 2),
                     innerWidth - b.width - 8);
    var arriba = r.top - b.height - 9;
    var abajo = arriba < 8;
    burbuja.classList.toggle('burbuja--abajo', abajo);
    burbuja.style.left = x + 'px';
    // Una pieza grande del mosaico no deja sitio en ningún lado: va encima de ella.
    var tope = innerHeight - b.height - 8, cabe = !abajo || r.bottom + 9 <= tope;
    burbuja.classList.toggle('burbuja--suelta', !cabe);
    burbuja.style.top = (!abajo ? arriba : cabe ? r.bottom + 9 : tope) + 'px';
    // La flecha apunta al centro de lo que la saca, aunque la burbuja se arrime.
    var punta = Math.min(Math.max(12, r.left + r.width / 2 - x), b.width - 12);
    burbuja.style.setProperty('--flecha', punta + 'px');
    burbuja.classList.remove('burbuja--sale');
    void burbuja.offsetWidth;
    burbuja.classList.add('burbuja--sale');
  }}
  function quitarBurbuja() {{
    conBurbuja = null;
    burbuja.hidden = true;
  }}
  document.addEventListener('pointerdown', function (e) {{
    conDedo = e.pointerType !== 'mouse';
  }}, true);
  document.addEventListener('pointerover', function (e) {{
    if (e.pointerType !== 'mouse') return;
    var con = deBurbuja(e.target);
    if (con && con !== conBurbuja) ponerBurbuja(con);
    else if (!con) quitarBurbuja();
  }});
  document.addEventListener('pointerout', function (e) {{
    if (conBurbuja && !conBurbuja.contains(e.relatedTarget)) quitarBurbuja();
  }});
  document.addEventListener('focusin', function (e) {{
    var con = e.target.matches && e.target.matches('[title], [data-burbuja]') ?
      deBurbuja(e.target) : null;
    if (con && e.target.matches(':focus-visible')) ponerBurbuja(con);
  }});
  document.addEventListener('focusout', quitarBurbuja);
  // En captura: si toca una pastilla de una fila que se abre, sale la burbuja y la
  // fila no se abre, que no es lo que querías.
  document.addEventListener('click', function (e) {{
    if (!conDedo) return;
    var con = deBurbuja(e.target);
    var hace = e.target.closest('a, button, input, select, label, [data-dia], .pieza');
    if (!con || (hace && hace.contains(con)) || con.contains(hace)) {{
      quitarBurbuja();
      return;
    }}
    e.stopPropagation();
    if (con === conBurbuja) quitarBurbuja();
    else ponerBurbuja(con);
  }}, true);
  addEventListener('scroll', quitarBurbuja, {{ passive: true, capture: true }});
  addEventListener('resize', quitarBurbuja);
  document.addEventListener('keydown', function (e) {{
    if (e.key === 'Escape') quitarBurbuja();
  }});
  entrarPorAtajo();
  // Con la pestaña de fondo no pido nada (salvo con los avisos puestos); al volver,
  // si toca, refresco al momento.
  // Con los avisos puestos sí, aunque esté de fondo: es justo cuando sirven.
  setInterval(function () {{
    if (!document.hidden || avisando()) refrescar();
  }}, cada);
  document.addEventListener('visibilitychange', function () {{
    if (!document.hidden && Date.now() - ultimo >= cada) refrescar();
  }});
}})();
"""

# Para instalarlo como app en el móvil.
MANIFIESTO = {
    "name": "CryptoPriceTracker",
    "short_name": "Cartera",
    "lang": "es",
    "display": "standalone",
    "background_color": "#0d0b16",
    "theme_color": "#0d0b16",
    "icons": [
        {
            "src": f"icono-{lado}.png",
            "sizes": f"{lado}x{lado}",
            "type": "image/png",
            "purpose": "any maskable",
        }
        for lado in (192, 512)
    ],
}


# Manteniendo pulsado el icono, en Android y en el ordenador. El iPhone no los saca.
ATAJOS_ICONO = {
    "cartera": "Cartera",
    "alertas": "Alertas",
    "fechas": "Próximas fechas",
}


def manifiesto(ruta: str) -> dict:
    """El de arriba, abriendo donde lo instalaste: con la clave, si la llevaba.
    Del resto de la dirección no copia nada."""
    clave = parse_qs(urlsplit(ruta).query).get("clave", [""])[0]
    inicio = "./?" + urlencode({"clave": clave}) if clave else "./"
    atajos = [
        {
            "name": nombre,
            "url": f"{inicio}#t-{clave_tarjeta}",
            "icons": MANIFIESTO["icons"][:1],
        }
        for clave_tarjeta, nombre in ATAJOS_ICONO.items()
    ]
    return {**MANIFIESTO, "start_url": inicio, "shortcuts": atajos}


# Guarda la última página que viste para abrirla con el panel apagado. Solo la
# página: /ver, el CSV y la API van siempre al servidor. Los navegadores solo lo
# dejan en https o en este mismo ordenador, no en la wifi de casa por http.
SERVICE_WORKER = r"""
var CACHE = 'panel-1';
var PAGINA = new URL('./', location).href;

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) {
  e.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', function (e) {
  var r = e.request;
  var url = new URL(r.url);
  var estatico = /\/(manifest\.webmanifest|icono-\d+\.png)$/.test(url.pathname);
  if (r.method !== 'GET' || url.origin !== location.origin) return;
  // Sin el #: los atajos del icono lo llevan y es la misma página.
  if (url.origin + url.pathname !== PAGINA && !estatico) return;
  // Una sola copia de la página: con otro tramo u orden sigue siendo la última.
  var clave = estatico ? url.pathname : PAGINA;
  e.respondWith(fetch(r).then(function (resp) {
    if (resp.ok) {
      var copia = resp.clone();
      caches.open(CACHE).then(function (c) { c.put(clave, copia); });
    }
    return resp;
  }).catch(function (error) {
    // Al refrescar por debajo, que falle: la página ya sabe quedarse como está.
    if (r.mode !== 'navigate' && !estatico) throw error;
    return caches.match(clave).then(function (guardada) {
      if (!guardada) throw error;
      if (estatico) return guardada;
      return guardada.text().then(function (html) {
        return new Response(
          html.replace('<html lang="es"', '<html lang="es" data-sin-conexion'),
          { headers: { 'Content-Type': 'text/html; charset=utf-8' } }
        );
      });
    });
  }));
});
"""


# Lo que abre el botón de /panel: Telegram firma quién eres y con eso entra.
APP = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Tu cartera</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
body {
  margin: 0; min-height: 100vh; display: grid; place-items: center;
  font: 16px system-ui, sans-serif; background: #f4f1fb; color: #1c1830;
}
@media (prefers-color-scheme: dark) {
  body { background: #0d0b16; color: #ece9f6; }
}
</style>
</head>
<body>
<p id="aviso">Abriendo tu panel…</p>
<script>
(function () {
  function decir(texto) { document.getElementById('aviso').textContent = texto; }
  var tg = window.Telegram && Telegram.WebApp;
  if (!tg || !tg.initData) {
    decir('Ábrelo con el botón de /panel en Telegram.');
    return;
  }
  tg.ready();
  tg.expand();
  // Rutas relativas: así vale aunque el panel cuelgue de una subcarpeta.
  fetch('app/entrar', { method: 'POST', body: tg.initData })
    .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
    .then(function (d) {
      location.replace('app/panel?sesion=' + encodeURIComponent(d.sesion));
    })
    .catch(function (e) {
      decir(e === 403 ? 'Este panel no es tuyo.'
                      : 'No llego al panel. ¿Está en marcha?');
    });
})();
</script>
</body>
</html>
"""


# --- La página de /enlace: para enseñar, solo con porcentajes ---


def _fila_compartida(f: Fila) -> str:
    return f"""
<li class="fila">
  <div class="fila__nombre"><strong>{_enlace(f.coin_id)}</strong></div>
  {_mini(f.linea, _tono(f.cambio_24h))}
  <span class="num num--{_tono(f.cambio_24h)}">{_pct(f.cambio_24h)}
    <small>24 h</small></span>
  <span class="num num--{_tono(f.porcentaje)} ganancia">{_pct(f.porcentaje)}
    <small>desde la compra</small></span>
  <div class="peso">
    <div class="peso__barra"><span style="width:{f.peso:.1f}%"></span></div>
    <small>{_pct(f.peso, signo=False)} del total</small>
  </div>
</li>"""


def _grafica_compartida(p: Panel) -> str:
    if len(p.serie) < 2:
        return ""
    puntos = muestrear(p.serie, PUNTOS_GRAFICA)
    valores = [v for _, v in puntos]
    # Sin cifras en el eje ni puntos con valor: la forma no dice cuánto tienes.
    linea = trazo(valores, ANCHO, ALTO)
    area = f"{linea} L{ANCHO},{ALTO} L0,{ALTO} Z"
    desde, hasta = puntos[0][0].astimezone(), puntos[-1][0].astimezone()
    semana = cambio(valores[-1], valores[0])
    cuerpo = f"""
<div class="grafica grafica--{_tono(semana)}">
  <div class="grafica__zona">
  <svg viewBox="0 0 {ANCHO} {ALTO}" preserveAspectRatio="none" role="img"
       aria-label="Cómo ha ido la cartera en los últimos días">
    <defs>
      <linearGradient id="relleno" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" class="grafica__luz"/>
        <stop offset="1" class="grafica__sombra"/>
      </linearGradient>
    </defs>
    <path class="grafica__area" d="{area}"/>
    <path class="grafica__linea" d="{linea}" vector-effect="non-scaling-stroke"/>
  </svg>
  </div>
  <div class="grafica__fechas">
    <span>{_dia_del_punto(desde, _es_largo(desde, hasta))}</span>
    <span>{_dia_del_punto(hasta, _es_largo(desde, hasta))}</span>
  </div>
</div>"""
    titulo = (
        "Los últimos 7 días · "
        f'<span class="h2__cambio num--{_tono(semana)}">{_pct(semana)}</span>'
    )
    return _tarjeta(titulo, cuerpo, 1, "grafica")


def _lo_grande(p: Panel) -> tuple[float | None, str]:
    if p.porcentaje is None:
        return p.cambio_24h, "en 24 h"
    return p.porcentaje, "desde que compró"


def vista_previa(p: Panel) -> tuple[str, str]:
    """El título y la línea de debajo cuando pegas el enlace en un chat."""
    grande, nota = _lo_grande(p)
    titulo = "Una cartera" if grande is None else f"Una cartera: {_pct(grande)} {nota}"
    partes = []
    if p.porcentaje is not None and p.cambio_24h is not None:
        partes.append(f"{_pct(p.cambio_24h)} en 24 h")
    if p.filas:
        n = len(p.filas)
        partes.append("1 cripto" if n == 1 else f"{n} criptos")
    partes.append("Solo porcentajes, sin dinero")
    return titulo, " · ".join(partes)


# Lo que mide la imagen de /tarjeta: así el chat sabe el hueco antes de bajarla.
LADO_TARJETA = 1080


def _metas_compartida(p: Panel, imagen: str | None) -> str:
    titulo, linea = (escape(x) for x in vista_previa(p))
    metas = [
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="CryptoPriceTracker">',
        f'<meta property="og:title" content="{titulo}">',
        f'<meta property="og:description" content="{linea}">',
        f'<meta name="description" content="{linea}">',
    ]
    if imagen:
        metas += [
            f'<meta property="og:image" content="{escape(imagen)}">',
            f'<meta property="og:image:width" content="{LADO_TARJETA}">',
            f'<meta property="og:image:height" content="{LADO_TARJETA}">',
            '<meta property="og:image:alt" content="Cómo va la cartera, en %">',
            '<meta name="twitter:card" content="summary_large_image">',
        ]
    return "\n".join(metas)


# Por el motivo, que es lo que sabe el servidor: (icono, título, qué hacer).
ERRORES = {
    "Falta la clave del panel": (
        "🔑",
        "Falta la clave, o no es esa",
        "Ábrelo con la dirección entera, la que acaba en <code>?clave=…</code> con "
        "tu PANEL_CLAVE. Si lo usas desde Telegram, manda /panel al bot.",
    ),
    "La sesión ha caducado: vuelve a /panel": (
        "⌛",
        "La sesión ha caducado",
        "Manda /panel al bot y vuelve a abrirlo con su botón.",
    ),
    "Este enlace ha caducado o no vale": (
        "⌛",
        "Este enlace ya no vale",
        "Puede que haya caducado o que esté a medio copiar. Pídele otro a quien "
        "te lo pasó.",
    ),
    "No se pudo leer la base de datos": (
        "🛠️",
        "No he podido leer los datos",
        "Suele ser cosa de un momento. Si sigue igual, mira lo que dice el panel "
        'donde lo arrancaste.</p><p><a href="">Volver a probar</a>',
    ),
}


def pagina_error(codigo: int, motivo: str | None) -> str:
    """La de cuando algo falla. No repite la dirección pedida, que puede llevar la
    clave."""
    icono, titulo, ayuda = ERRORES.get(
        motivo or "",
        ("🔭", "Aquí no hay nada", "Mira si la dirección está bien escrita.")
        if codigo == 404
        else ("🛠️", "Algo no ha ido bien", "Vuelve a intentarlo en un momento."),
    )
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>{titulo} · CryptoPriceTracker</title>
<style>{CSS}</style>
</head>
<body>
<main class="error">
  <section class="tarjeta">
    <p class="error__icono" aria-hidden="true">{icono}</p>
    <h1>{titulo}</h1>
    <p>{ayuda}</p>
    <p class="nota">Error {codigo}</p>
  </section>
</main>
</body>
</html>"""


def pagina_compartida(p: Panel, caduca: datetime, imagen: str | None = None) -> str:
    """Lo que ve quien abre tu enlace: cómo te va, pero ni una cifra de dinero.

    imagen es la dirección entera de su /tarjeta, para la vista previa del chat."""
    grande, nota = _lo_grande(p)
    dia = ""
    if p.porcentaje is not None and p.cambio_24h is not None:
        dia = (
            f'<span class="pastilla pastilla--{_tono(p.cambio_24h)}">'
            f'{_pct(p.cambio_24h)}</span><span class="detalle__nota">en 24 h</span>'
        )
    cabecera = f"""
<header class="cabecera seccion" style="--i:0">
  <div class="cabecera__fila"><span class="marca">CryptoPriceTracker</span></div>
  <p class="etiqueta">Una cartera, en porcentajes</p>
  <p class="total num--{_tono(grande)}">{_pct(grande)}</p>
  <p class="detalle"><span class="detalle__nota">{nota}</span>{dia}</p>
  {_animo(p)}
</header>"""
    filas = "".join(_fila_compartida(f) for f in p.filas)
    reparto = (
        _tarjeta(
            f"Lo que lleva{_cuenta(len(p.filas))}",
            f'<ul class="lista lista--cartera">{filas}</ul>',
            2,
            "ancha",
        )
        if p.filas
        else ""
    )
    hasta = caduca.astimezone()
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<meta name="referrer" content="no-referrer">
{_metas_compartida(p, imagen)}
<title>Una cartera · CryptoPriceTracker</title>
<style>{CSS}</style>
</head>
<body{_fondo(p)}>
{DEGRADADOS}
<main class="panel panel--enlace">
{cabecera}{_grafica_compartida(p)}{reparto}</main>
<footer class="pie">
  Solo porcentajes: ni cantidades ni dinero. Este enlace caduca el
  {hasta:%d/%m} a las {hasta:%H:%M}.
</footer>
</body>
</html>"""
