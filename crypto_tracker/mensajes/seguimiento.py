"""Alertas puestas, stops, recordatorios y lo que vigilas."""

from datetime import date, datetime, time

from ..avisos.alerta_media import AlertaMedia
from ..avisos.alertaratio import AlertaRatio
from ..avisos.aviso_maximo import EJEMPLO as EJEMPLO_MAXIMO
from ..avisos.aviso_maximo import AvisoMaximo
from ..avisos.aviso_racha import EJEMPLO as EJEMPLO_RACHA
from ..avisos.aviso_racha import AvisoRacha
from ..avisos.cada import EJEMPLO as EJEMPLO_CADA
from ..avisos.cada import Programado
from ..avisos.calma import VENTANA as VENTANA_CALMA
from ..avisos.calma import Calma
from ..avisos.condicion import Condicion
from ..avisos.escalera import Escalera, EscaleraCompra
from ..avisos.juntas import CORTA as CORTA_JUNTAS
from ..avisos.juntas import EJEMPLO as EJEMPLO_JUNTAS
from ..avisos.juntas import Medida, Pareja
from ..avisos.luego import EJEMPLO as EJEMPLO_LUEGO
from ..avisos.luego import Luego
from ..avisos.puntuales import CARTERA, MARGEN, Puntual, Saltada, ejemplo, progreso
from ..avisos.recordar import Recordatorio
from ..avisos.rezagada import EJEMPLO as EJEMPLO_REZAGADA
from ..avisos.rezagada import Rezagada
from ..avisos.stop import Stop
from ..curiosidades.encuesta import BANDA as BANDA_ENCUESTA
from ..curiosidades.encuesta import Encuesta, limites, se_cierra
from ..curiosidades.liga import Puesto, posiciones
from ..curiosidades.prediccion import Marcador, Prediccion
from ..indicadores.maximo import Maximo, hace
from ..indicadores.miedo import Indice
from ..indicadores.miedo import nombre as nombre_miedo
from ..indicadores.racha import Racha
from ..inversion.emocion import EMOCIONES, Emociones, en_frase
from ..inversion.emocion import Grupo as GrupoEmocion
from ..inversion.fantasma import BITCOIN as BITCOIN_FANTASMA
from ..inversion.fantasma import EMPATE as EMPATE_FANTASMA
from ..inversion.fantasma import Fantasma
from ..inversion.herencia import Linea
from ..inversion.movimientos import texto_cantidad
from ..inversion.pienso import IGUAL as IGUAL_PIENSO
from ..inversion.pienso import SUBIDON, Pienso
from ..inversion.tesis import EJEMPLO as EJEMPLO_TESIS
from ..inversion.tesis import Tesis, marcador, pendientes
from ..nucleo.atajos import EJEMPLO as EJEMPLO_ATAJO
from ..nucleo.atajos import Atajo
from ..nucleo.config import Watch
from ..nucleo.telegram import escape
from .base import (
    SIMBOLOS,
    _barra_progreso,
    _falta,
    _flecha,
    _ganancia,
    _nombre,
    _num,
    _pct,
    _quien_condicion,
    _signo,
    describir,
)


def _hora(hora: time) -> str:
    return f"{hora.hour}:{hora.minute:02d}"


def formatear_recordatorio(
    r: Recordatorio, precio: float, currency: str, hora: time
) -> str:
    """Respuesta al poner un /recordar."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    return (
        f"📅 Cada <b>{r.nombre_dia}</b> a las {_hora(hora)} te recuerdo comprar "
        f"<b>{simbolo}{_num(r.importe)}</b> de <b>{_nombre(r.coin_id)}</b>.\n"
        f"A precio de hoy ({simbolo}{_num(precio)}) serían "
        f"{texto_cantidad(r.importe / precio)}.\n"
        f"Para quitarlo: /recordar {escape(r.coin_id)} no"
    )


def formatear_recordatorios(
    lista: list[Recordatorio], currency: str, hora: time
) -> str:
    """/recordar a secas."""
    if not lista:
        return (
            "No tienes ningún recordatorio. Para que te avise cada semana de tu "
            "compra: /recordar lunes 50 btc"
        )
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = [f"📅 <b>Tus compras de cada semana</b> <i>(a las {_hora(hora)})</i>", ""]
    for r in lista:
        lineas.append(
            f"<b>{r.nombre_dia.capitalize()}</b>: {simbolo}{_num(r.importe)} "
            f"de {_nombre(r.coin_id)}"
        )
    lineas += ["", "Para quitar uno: /recordar btc no"]
    return "\n".join(lineas)


def formatear_toca_comprar(r: Recordatorio, precio: float, currency: str) -> str:
    """El aviso del día que toca."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    return (
        f"📅 <b>Toca tu compra de {_nombre(r.coin_id)}</b>\n"
        f"Tus {simbolo}{_num(r.importe)} de cada {r.nombre_dia}: a "
        f"{simbolo}{_num(precio)} son <b>{texto_cantidad(r.importe / precio)}</b>.\n"
        "Cuando la hagas, dale al botón y la apunto en la cartera."
    )


def formatear_pienso(
    p: Pienso,
    currency: str,
    cambio_24h: float | None,
    indice: Indice | None,
    rsi: float | None,
) -> str:
    """Respuesta a /pienso: lo que hay ahora, para pensarlo con calma."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        "🧊 <b>Vale, lo pensamos 24 h</b>",
        f"Quieres meter {simbolo}{_num(p.importe)} en <b>{_nombre(p.coin_id)}</b>, "
        f"que está a {simbolo}{_num(p.precio)}.",
        "",
    ]
    if cambio_24h is not None:
        linea = f"{_flecha(cambio_24h)} {cambio_24h:+.2f}% en 24 h"
        if cambio_24h >= SUBIDON:
            linea += ": comprar justo después de un subidón suele salir caro"
        texto.append(linea)
    if indice is not None:
        emoji, nombre = nombre_miedo(indice)
        texto.append(f"{emoji} Miedo y codicia: {indice.valor} ({nombre.lower()})")
    if rsi is not None:
        zona = ": sobrecompra" if rsi >= 70 else ": sobreventa" if rsi <= 30 else ""
        texto.append(f"📊 RSI {rsi:.0f}{zona}")
    if texto[-1]:
        texto.append("")

    texto.append(
        f"Mañana a las {p.pregunta.astimezone():%H:%M} te pregunto otra vez con el "
        f"precio de entonces. Si lo descartas antes: /pienso {escape(p.coin_id)} no"
    )
    return "\n".join(texto)


def documento_herencia(
    lista: list[Linea], nota: str | None, hoy: date, currency: str
) -> str:
    """El papel para tu familia, en texto sin formato para guardarlo o imprimirlo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"LO QUE TENGO EN CRIPTOMONEDAS · a {hoy:%d/%m/%Y}",
        "",
        "Este papel NO lleva ninguna clave ni contraseña. Dice qué hay y dónde.",
        "",
    ]
    for li in lista:
        valor = (
            f" (unos {simbolo}{_num(li.valor)} a {hoy:%d/%m/%Y})" if li.valor else ""
        )
        texto += [
            f"- {li.coin_id.replace('-', ' ').title()}: "
            f"{texto_cantidad(li.cantidad)}{valor}",
            f"  Dónde: {li.donde or 'sin apuntar'}",
        ]
    total = sum(li.valor for li in lista if li.valor)
    if total:
        texto += ["", f"En total, unos {simbolo}{_num(total)} a {hoy:%d/%m/%Y}."]
    if nota:
        texto += ["", f"Nota: {nota}"]
    texto += ["", "QUÉ HACER", *PASOS_HERENCIA]
    return "\n".join(texto)


PASOS_HERENCIA = [
    "1. No se lo des a nadie que te escriba ofreciendo ayuda para recuperarlo: es "
    "la estafa más común. Ninguna empresa seria te pedirá la frase de recuperación.",
    "2. Lo que esté en un exchange (Binance, Coinbase, Kraken...): escribe a su "
    "soporte con el certificado de defunción. Los grandes suelen tener un proceso "
    "para herederos.",
    "3. Lo que esté en una cartera propia (Ledger, Trezor, una app del móvil): "
    "hace falta su frase de recuperación, que no está aquí. Búscala donde dice "
    "cada línea.",
    "4. El valor de arriba es orientativo: los precios cambian cada día.",
    "5. Entra en el impuesto de sucesiones como cualquier otro bien: díselo a "
    "quien lleve la herencia.",
]


def pie_herencia(lista: list[Linea], hoy: date) -> str:
    sin = sum(1 for li in lista if not li.donde)
    texto = (
        "📜 <b>Lo que tienes y dónde, para tu familia</b>\n"
        "Guárdalo o imprímelo junto a tus papeles. No lleva ninguna clave."
    )
    if sin:
        cual = "1 cripto" if sin == 1 else f"{sin} criptos"
        texto += (
            f"\n⚠️ {cual} sin decir dónde está. Apúntalo así: "
            "/herencia btc Ledger en el cajón del escritorio"
        )
    return texto + f"\n<i>Vuelve a pedirlo cuando cambie la cartera ({hoy:%d/%m})</i>"


def formatear_aviso_calma(coin_id: str, c: Calma, currency: str) -> str:
    """El aviso de cuando una se queda mucho más quieta de lo normal."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"🤫 <b>{_nombre(coin_id)}</b> lleva {VENTANA_CALMA} días muy quieta",
        f"Entre {simbolo}{_num(c.suelo)} y {simbolo}{_num(c.techo)}: se ha movido "
        f"un {c.rango:.1f}%, cuando lo normal en una semana es un {c.normal:.1f}%.",
    ]
    if c.despues is not None:
        texto.append(
            f"Las otras {c.veces} veces que estuvo así, la semana siguiente se movió "
            f"un {c.despues:.1f}% de media, hacia un lado u otro."
        )
    texto.append(
        "<i>Se dice que una calma así va antes de un movimiento fuerte, pero no "
        "hacia dónde, y no siempre se cumple: mira la línea de arriba. Si quieres "
        "enterarte: /alerta</i>"
    )
    return "\n".join(texto)


def formatear_calma(lista: list[tuple[str, Calma | None]]) -> str:
    """/tormenta: cuánto se mueven esta semana las que vigilas, contra lo normal."""
    texto = [f"🤫 <b>Lo quietas que están</b> · últimos {VENTANA_CALMA} días", ""]
    for coin_id, c in lista:
        if c is None:
            texto.append(f"<b>{_nombre(coin_id)}</b>: aún no tengo historia bastante")
            continue
        linea = (
            f"<b>{_nombre(coin_id)}</b>: {c.rango:.1f}% (lo normal, {c.normal:.1f}%)"
        )
        if c.quieta:
            linea += " · 🤫 muy quieta"
        texto.append(linea)
    texto.append(
        "\n<i>Lo que se ha movido entre lo más alto y lo más bajo de la semana. "
        "Muy quieta es de las semanas más tranquilas de lo guardado; se dice que va "
        "antes de un movimiento fuerte. Para que te avise: AVISO_CALMA=si</i>"
    )
    return "\n".join(texto)


def formatear_emociones(e: Emociones) -> str:
    """/emociones: con qué ánimo compras y vendes, y cómo te ha ido con cada uno."""
    texto = ["🎭 <b>Con qué ánimo compras y vendes</b>"]
    if e.compras:
        texto += ["", "<b>Compras</b>", *(_grupo_emocion(g, "hoy") for g in e.compras)]
    if e.ventas:
        texto += [
            "",
            "<b>Ventas</b>",
            *(_grupo_emocion(g, "hoy valdría") for g in e.ventas),
        ]

    par = e.mejor_y_peor()
    if par:
        mejor, peor = par
        texto += [
            "",
            f"👉 Tus mejores compras son con {en_frase(mejor.emocion)} "
            f"({mejor.cambio:+.1f}%) y las peores con {en_frase(peor.emocion)} "
            f"({peor.cambio:+.1f}%)",
        ]
    texto.append(
        "\n<i>En las compras, lo que valen hoy contra lo que pagaste. En las "
        "ventas, lo que valdría hoy lo vendido contra lo que te dieron: si sube, "
        "vendiste antes de tiempo</i>"
    )
    if e.sin:
        cuantos = "1 movimiento" if e.sin == 1 else f"{e.sin} movimientos"
        texto.append(f"<i>{cuantos} sin ánimo apuntado: /emocion 12 miedo</i>")
    return "\n".join(texto)


def _grupo_emocion(g: GrupoEmocion, como: str) -> str:
    icono, nombre = EMOCIONES[g.emocion]
    linea = f"{icono} {nombre}: {g.veces}"
    if g.cambio is not None:
        linea += f" · {como} {_flecha(g.cambio)} {g.cambio:+.1f}%"
    return linea


def formatear_fantasma(f: Fantasma, precios: dict[str, float], currency: str) -> str:
    """/fantasma a secas: cómo va la cartera de mentira."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"👻 <b>Tu cartera fantasma</b> · desde el {f.inicio.astimezone():%d/%m/%Y}",
        "",
    ]
    for coin_id, h in sorted(f.posiciones.items()):
        precio = precios.get(coin_id)
        linea = f"<b>{_nombre(coin_id)}</b> {texto_cantidad(h.cantidad)}"
        if precio is not None and h.invertido:
            vale = h.cantidad * precio
            cambio = _redondo((vale / h.invertido - 1) * 100)
            linea += (
                f" · {simbolo}{_num(h.invertido)} → {simbolo}{_num(vale)} "
                f"({_flecha(cambio)} {cambio:+.1f}%)"
            )
        texto.append(linea)
    texto.append(f"💶 Sin invertir: {simbolo}{_num(f.caja)}")

    valor = f.valor(precios)
    if valor is None:
        texto.append("\n<i>Ahora no tengo el precio de todas: sin total</i>")
        return "\n".join(texto)
    cambio = _redondo((valor / f.importe - 1) * 100)
    texto += [
        "",
        f"Total: <b>{simbolo}{_num(valor)}</b> de {simbolo}{_num(f.importe)} "
        f"({_flecha(cambio)} {cambio:+.1f}%)",
    ]
    btc = precios.get(BITCOIN_FANTASMA)
    en_btc = f.en_bitcoin(btc) if btc else None
    if en_btc is not None:
        cambio_btc = _redondo((en_btc / f.importe - 1) * 100)
        texto.append(
            f"Dejándolo todo en bitcoin el primer día: {simbolo}{_num(en_btc)} "
            f"({_flecha(cambio_btc)} {cambio_btc:+.1f}%)"
        )
        if f.operaciones:
            diferencia = (valor / en_btc - 1) * 100
            if abs(diferencia) < EMPATE_FANTASMA:
                texto.append("👉 Vas igual que si no hubieras hecho nada con bitcoin")
            elif diferencia > 0:
                texto.append("👉 Le ganas a no hacer nada con bitcoin")
            else:
                texto.append("👉 No hacer nada con bitcoin te habría ido mejor")
    veces = "1 operación" if f.operaciones == 1 else f"{f.operaciones} operaciones"
    texto.append(
        f"\n<i>Dinero de mentira, sin comisiones · {veces}. "
        "/fantasma compra btc 200 · /fantasma vende btc todo</i>"
    )
    return "\n".join(texto)


def _redondo(cambio: float) -> float:
    """Sin el -0.0% con flecha roja que sale de un céntimo de diferencia."""
    return round(cambio, 1) + 0.0


def formatear_fantasma_nueva(importe: float, currency: str) -> str:
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    return (
        f"👻 Cartera fantasma nueva con {simbolo}{_num(importe)} de mentira. "
        "Prueba: /fantasma compra btc 200"
    )


def formatear_operacion_fantasma(
    compra: bool,
    coin_id: str,
    euros: float,
    precio: float,
    f: Fantasma,
    currency: str,
) -> str:
    """Respuesta a /fantasma compra o vende."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    verbo = "Comprado" if compra else "Vendido"
    return (
        f"👻 {verbo}: {simbolo}{_num(euros)} de <b>{_nombre(coin_id)}</b> a "
        f"{simbolo}{_num(precio)} ({texto_cantidad(euros / precio)})\n"
        f"Te quedan {simbolo}{_num(f.caja)} sin invertir. Cómo va: /fantasma"
    )


def formatear_prediccion(p: Prediccion, currency: str) -> str:
    """Respuesta a /prediccion btc 70000."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    cambio = (p.predicho / p.entonces - 1) * 100
    verbo = "sube" if cambio > 0 else "baja"
    return (
        f"🔮 Apuntado: <b>{_nombre(p.coin_id)}</b> a "
        f"<b>{simbolo}{_num(p.predicho)}</b> el domingo "
        f"{p.cierre.astimezone():%d/%m a las %H:%M}\n"
        f"Ahora está a {simbolo}{_num(p.entonces)}: dices que {verbo} un "
        f"{abs(cambio):.1f}%.\n"
        "Ese día te digo cómo ha quedado y lo sumo a tu marcador. Hasta un día "
        "antes la puedes cambiar con otra /prediccion."
    )


def formatear_predicciones(
    pendientes: list[Prediccion], m: Marcador | None, currency: str
) -> str:
    """/prediccion a secas: lo que tienes en juego y tu marcador."""
    if not pendientes and m is None:
        return (
            "No has hecho ninguna. Di a cuánto estará el domingo: "
            "/prediccion btc 70000, y llevo la cuenta de cuánto aciertas"
        )
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = []
    if pendientes:
        texto.append("🔮 <b>En juego</b>")
        texto += [
            f"<b>{_nombre(p.coin_id)}</b> a {simbolo}{_num(p.predicho)} el "
            f"{p.cierre.astimezone():%d/%m}"
            for p in pendientes
        ]
    if m is not None:
        if texto:
            texto.append("")
        texto += _marcador(m)
    return "\n".join(texto)


def formatear_resultado(hechas: list[Prediccion], m: Marcador, currency: str) -> str:
    """El domingo: cómo han quedado y el marcador."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = ["🔮 <b>Tus predicciones del domingo</b>"]
    for p in hechas:
        lado = "subía" if p.predicho > p.entonces else "bajaba"
        acierto = (
            f"✅ acertaste que {lado}" if p.acierta_lado else f"❌ dijiste que {lado}"
        )
        quieto = "le ganas" if p.gana_al_quieto else "te gana"
        texto += [
            "",
            f"<b>{_nombre(p.coin_id)}</b>: dijiste {simbolo}{_num(p.predicho)} y quedó "
            f"en <b>{simbolo}{_num(p.real)}</b>",
            f"Te fuiste un {p.error:.1f}% · {acierto} (estaba a "
            f"{simbolo}{_num(p.entonces)})",
            f"<i>Decir «se queda igual» se iba un {p.error_quieto:.1f}%: {quieto}</i>",
        ]
    return "\n".join([*texto, "", *_marcador(m)])


def _marcador(m: Marcador) -> list[str]:
    domingos = "1 predicción" if m.total == 1 else f"{m.total} predicciones"
    lineas = [
        f"📊 <b>Tu marcador</b> ({domingos})",
        f"Hacia dónde iba: <b>{m.lado} de {m.total}</b> (una moneda, la mitad)",
        f"Te vas de media un {m.error_medio:.1f}%",
        f"Más cerca que «se queda igual»: {m.al_quieto} de {m.total}",
    ]
    if m.mejor_que_moneda is None:
        lineas.append("<i>Con menos de 4 aún es pronto para saber si tienes ojo</i>")
    elif m.mejor_que_moneda:
        lineas.append("👉 Le ganas a una moneda al aire")
    else:
        lineas.append("👉 Una moneda al aire lo haría igual o mejor")
    return lineas


def pregunta_encuesta(e: Encuesta, currency: str) -> str:
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = e.coin_id.replace("-", " ").title()
    # Sin HTML: Telegram enseña la pregunta tal cual.
    return (
        f"🔮 ¿Dónde estará {nombre} el domingo {e.cierre.astimezone():%d/%m} a las "
        f"{e.cierre.astimezone():%H:%M}? Ahora está a {simbolo}{_num(e.entonces)}"
    )


def opciones_encuesta(e: Encuesta, currency: str) -> list[str]:
    """Las cuatro, de la que más baja a la que más sube."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    bajo, alto = (f"{simbolo}{_num(v)}" for v in limites(e.entonces))
    ahora = f"{simbolo}{_num(e.entonces)}"
    return [
        f"📉 Por debajo de {bajo} (-{BANDA_ENCUESTA}% o más)",
        f"↘️ Entre {bajo} y {ahora}",
        f"↗️ Entre {ahora} y {alto}",
        f"🚀 Por encima de {alto} (+{BANDA_ENCUESTA}% o más)",
    ]


def formatear_encuesta_puesta(e: Encuesta) -> str:
    """Respuesta de /encuesta, con la primera ya mandada."""
    hasta = se_cierra(e.cierre).astimezone()
    return (
        "🗳️ Hecho. Ahí tienes la primera: se cierra sola el "
        f"{hasta:%d/%m a las %H:%M} y el domingo te digo cómo ha quedado.\n"
        "Cada lunes te mando la de esa semana. Para quitarla: /encuesta no"
    )


def formatear_voto_encuesta(p: Prediccion, opcion: str, currency: str) -> str:
    """Lo que se contesta al votar. opcion es el texto de lo que elegiste."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    # Sin el emoji de delante ni el paréntesis del %.
    tramo = escape(opcion.split(" ", 1)[1].split(" (")[0].lower())
    corto = p.coin_id
    return (
        f"🔮 Apuntado: <b>{_nombre(p.coin_id)}</b> {tramo} el domingo "
        f"{p.cierre.astimezone():%d/%m}.\n"
        f"Lo cuento como <b>{simbolo}{_num(p.predicho)}</b>, el centro de ese "
        f"tramo. Para afinar más: /prediccion {corto} y el precio"
    )


_MEDALLAS = {1: "🥇", 2: "🥈", 3: "🥉"}


def formatear_liga(tabla: list[Puesto], jornada: datetime | None) -> str:
    """Respuesta de /liga. Con jornada, la de ese domingo; sin ella, la general."""
    if not tabla:
        return (
            "Todavía no se ha cerrado ninguna predicción. Haz la tuya con "
            "/prediccion btc 70000: el domingo a las 20:00 se mira quién acertó"
        )
    if jornada is None:
        texto = ["🏆 <b>La liga de predicciones</b>", ""]
    else:
        texto = [f"🏆 <b>La jornada del {jornada.astimezone():%d/%m}</b>", ""]

    for lugar, p in zip(posiciones(tabla), tabla, strict=True):
        marca = _MEDALLAS.get(lugar, f"{lugar}.")
        yo = " 👈" if p.yo else ""
        cuantos = "1 punto" if p.puntos == 1 else f"{p.puntos} puntos"
        hechas = "1 predicción" if p.total == 1 else f"{p.total} predicciones"
        error = f"{p.error_medio:.1f}".replace(".", ",")
        texto += [
            f"{marca} <b>{escape(p.nombre)}</b>{yo} · {cuantos}",
            f"   <i>{hechas} · acierta el lado en {p.lado} · se va un {error}%</i>",
        ]

    pie = (
        "Un punto por acertar si sube o baja y otro por acercarte más que decir "
        "«se queda igual»."
    )
    if jornada is None:
        pie += " Solo la del último domingo: /liga semana"
    texto += ["", f"<i>{pie}</i>"]
    return "\n".join(texto)


def formatear_piensos(lista: list[Pienso], currency: str) -> str:
    """/pienso a secas."""
    if not lista:
        return (
            "No te estás pensando ninguna compra. Antes de la próxima: /pienso btc "
            "500, y te pregunto otra vez a las 24 h"
        )
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = ["🧊 <b>Lo que te estás pensando</b>", ""]
    for p in lista:
        lineas.append(
            f"<b>{_nombre(p.coin_id)}</b> {simbolo}{_num(p.importe)} · te pregunto el "
            f"{p.pregunta.astimezone():%d/%m a las %H:%M}"
        )
    return "\n".join(lineas)


def formatear_pensado(p: Pienso, precio: float, currency: str) -> str:
    """La pregunta de las 24 h."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    cambio = p.cambio(precio)
    texto = (
        f"🧊 <b>¿Sigues queriendo {_nombre(p.coin_id)} por "
        f"{simbolo}{_num(p.importe)}?</b>\n"
        f"Ayer {simbolo}{_num(p.precio)} → ahora <b>{simbolo}{_num(precio)}</b> "
        f"({_flecha(cambio)} {cambio:+.2f}%)\n"
    )
    if cambio <= -IGUAL_PIENSO:
        texto += (
            f"Esperar te ha salido bien: con lo mismo te llevas un "
            f"{(p.precio / precio - 1) * 100:.1f}% más."
        )
    elif cambio >= IGUAL_PIENSO:
        texto += "Ha seguido subiendo. Si aún lo ves claro, adelante."
    else:
        texto += "Está más o menos igual: pensarlo no te ha costado nada."
    return texto + "\nSi la haces, dale al botón y la apunto en la cartera."


def _cuando_luego(cuando: datetime, ahora: datetime) -> str:
    """Solo la hora si es hoy: un «13/12 a las 18:05» para dentro de un rato sobra."""
    cuando = cuando.astimezone()
    if cuando.date() == ahora.astimezone().date():
        return f"a las {cuando:%H:%M}"
    return f"el {cuando:%d/%m a las %H:%M}"


def formatear_luego(lista: list[Luego], ahora: datetime) -> str:
    """Respuesta a /luego con una o varias criptos."""
    nombres = " y ".join(f"<b>{_nombre(x.coin_id)}</b>" for x in lista)
    return (
        f"⏰ Vale, {_cuando_luego(lista[0].toca, ahora)} te vuelvo a decir cómo "
        f"va {nombres}."
    )


def formatear_luegos(lista: list[Luego], ahora: datetime) -> str:
    """/luego a secas."""
    if not lista:
        return (
            "No tienes nada para luego. Con el botón ⏰ de los avisos te lo repito "
            f"en una hora, o escribe {EJEMPLO_LUEGO}"
        )
    lineas = ["⏰ <b>Para luego</b>", ""]
    for x in lista:
        lineas.append(f"<b>{_nombre(x.coin_id)}</b> · {_cuando_luego(x.toca, ahora)}")
    lineas += ["", f"Para quitar una: /luego {escape(lista[0].coin_id)} no"]
    return "\n".join(lineas)


def formatear_toca_luego(
    tocan: list[tuple[Luego, float]], currency: str, ahora: datetime
) -> str:
    """Lo que dejaste para luego, con lo que ha hecho el precio mientras."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = ["⏰ <b>Lo que dejaste para luego</b>"]
    for x, precio in tocan:
        cambio = x.cambio(precio)
        lineas += [
            "",
            f"<b>{_nombre(x.coin_id)}</b> está a <b>{simbolo}{_num(precio)}</b>",
            f"{_flecha(cambio)} {cambio:+.2f}% desde los {simbolo}{_num(x.precio)} "
            f"que valía {_cuando_luego(x.desde, ahora)}",
        ]
    return "\n".join(lineas)


def _cita(texto: str, largo: int | None = None) -> str:
    if largo and len(texto) > largo:
        texto = texto[: largo - 1].rstrip() + "…"
    return f"«{escape(texto)}»"


def _aciertos(aciertos: int, juzgadas: int) -> str:
    return f"Aciertas {aciertos} de {juzgadas} ({aciertos / juzgadas * 100:.0f}%)"


def formatear_tesis_nueva(t: Tesis, currency: str) -> str:
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    return (
        f"🧐 <b>Apuntada, tesis {t.numero}</b>\n"
        f"<b>{_nombre(t.coin_id)}</b> a {simbolo}{_num(t.precio)}:\n"
        f"{_cita(t.texto)}\n\n"
        f"El {t.vence.astimezone():%d/%m} te la recuerdo con el precio de entonces "
        "y me dices si acertaste.\n"
        f"Para quitarla: /tesis quitar {t.numero}"
    )


def formatear_tesis_vencida(t: Tesis, precio: float, currency: str) -> str:
    """La pregunta cuando se cumple el plazo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    cambio = t.cambio(precio)
    return (
        f"🧐 <b>¿Acertaste con {_nombre(t.coin_id)}?</b>\n"
        f"Hace {t.dias} días escribiste:\n"
        f"{_cita(t.texto)}\n\n"
        f"Entonces {simbolo}{_num(t.precio)} → ahora <b>{simbolo}{_num(precio)}</b> "
        f"({_flecha(cambio)} {_signo(cambio)})\n"
        f"<i>{_matiz(cambio)} Tú decides.</i>"
    )


def _matiz(cambio: float) -> str:
    # El precio no es el juez: puedes acertar en el porqué y que baje igual.
    if cambio >= IGUAL_PIENSO:
        return "Que haya subido no quiere decir que fuera por lo que pensabas."
    if cambio <= -IGUAL_PIENSO:
        return "Que haya bajado no quiere decir que te equivocaras en el fondo."
    return "El precio está igual: lo que cuenta es si pasó lo que decías."


def formatear_tesis_juzgada(t: Tesis, aciertos: int, juzgadas: int) -> str:
    if t.acerto:
        texto = f"✅ Apuntado: la {t.numero} se cumplió."
    else:
        texto = f"❌ Apuntado: la {t.numero} no se cumplió. De estas se aprende más."
    return f"{texto}\n{_aciertos(aciertos, juzgadas)}. Todas en /tesis"


def formatear_tesis(lista: list[Tesis]) -> str:
    """/tesis a secas."""
    if not lista:
        return (
            "No tienes ninguna tesis. La próxima vez que compres, apunta por qué: "
            f"{EJEMPLO_TESIS}\nTe la recuerdo a los 30 días y vemos si acertaste."
        )
    lineas = ["🧐 <b>Tus tesis</b>"]
    aciertos, juzgadas = marcador(lista)
    if juzgadas:
        lineas.append(_aciertos(aciertos, juzgadas))

    esperando = pendientes(lista)
    if esperando:
        lineas += ["", "<b>Esperando</b>"]
        lineas += [
            f"{t.numero}. <b>{_nombre(t.coin_id)}</b>, te pregunto el "
            f"{t.vence.astimezone():%d/%m} · {_cita(t.texto, 50)}"
            for t in esperando
        ]
    sin_contestar = [t for t in lista if t.preguntada and t.acerto is None]
    if sin_contestar:
        lineas += ["", "<b>Por contestar</b>"]
        lineas += [
            f"{t.numero}. <b>{_nombre(t.coin_id)}</b> {_signo(t.cambio(t.final))} · "
            f"/tesis si {t.numero} o /tesis no {t.numero}"
            for t in sin_contestar
        ]
    # Las últimas: con meses de uso, todas juntas serían un muro.
    juzgadas_ya = [t for t in lista if t.acerto is not None][-5:]
    if juzgadas_ya:
        lineas += ["", "<b>Las últimas</b>"]
        lineas += [
            f"{'✅' if t.acerto else '❌'} {t.numero}. <b>{_nombre(t.coin_id)}</b> "
            f"{_signo(t.cambio(t.final))} · {_cita(t.texto, 50)}"
            for t in juzgadas_ya
        ]
    lineas += ["", f"Para quitar una: /tesis quitar {lista[-1].numero}"]
    return "\n".join(lineas)


def texto_condicion(c: Condicion) -> str:
    """'el miedo por debajo de 20', para /alerta y /alertas."""
    quien = _quien_condicion(c).lower().replace("rsi", "RSI")
    return f"{quien} por {'debajo' if c.menor else 'encima'} de {c.valor:g}"


def formatear_puntual(alerta: Puntual, precio: float, currency: str) -> str:
    """Respuesta al crear una /alerta."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    verbo = "suba" if alerta.sube else "baje"
    una_vez = "Solo te aviso una vez."
    if alerta.caduca:
        una_vez = (
            f"Solo te aviso una vez, y si no llega, se borra el "
            f"{alerta.caduca.astimezone():%d/%m a las %H:%M}."
        )
    if alerta.repite:
        una_vez = (
            "🔁 Te aviso cada vez que llegue. Después de un aviso espero a que se "
            f"aleje un {_pct(MARGEN)}% para no repetirme."
        )
        if alerta.caduca:
            una_vez += f" Se borra el {alerta.caduca.astimezone():%d/%m a las %H:%M}."
    if alerta.coin_id == CARTERA:
        texto = (
            f"🎯 Te aviso cuando <b>tu cartera</b> {verbo} a "
            f"<b>{simbolo}{_num(alerta.objetivo)}</b>.\n"
            f"Ahora vale {simbolo}{_num(precio)}. {una_vez}"
        )
        hecho = progreso(alerta, precio)
        if hecho is not None:
            texto += f"\n{_barra_progreso(hecho)} del camino"
    else:
        nombre = escape(alerta.coin_id.replace("-", " ").title())
        texto = (
            f"🎯 Te aviso cuando <b>{nombre}</b> {verbo} a "
            f"<b>{simbolo}{_num(alerta.objetivo)}</b>.\n"
            f"Ahora está a {simbolo}{_num(precio)}. {una_vez}"
        )
    if alerta.condicion:
        texto += (
            f"\n🔗 Y solo si además está {texto_condicion(alerta.condicion)}. Si "
            "llega al precio antes, espero a que se cumplan las dos"
        )
    if alerta.nota:
        texto += f"\n📝 {escape(alerta.nota)}"
    return texto


def _vuelve(a: Puntual) -> str:
    """Hasta cuándo está en pausa: la hora si la dijiste y, si no, el comando."""
    if a.pausada_hasta:
        return f"el {a.pausada_hasta.astimezone():%d/%m a las %H:%M}"
    return f"/reanudar {a.id}"


def formatear_movida(
    antes: Puntual, movida: Puntual, precio: float, currency: str
) -> str:
    """Respuesta a /mover: de dónde venía y cómo queda."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    cabecera = f"✏️ Movida la {movida.id}: estaba en {simbolo}{_num(antes.objetivo)}."
    texto = f"{cabecera}\n{formatear_puntual(movida, precio, currency)}"
    if movida.pausada:
        texto += f"\n⏸ Sigue en pausa: no avisa hasta {_vuelve(movida)}"
    return texto


def formatear_nota_alerta(alerta: Puntual, nota: str | None) -> str:
    """Respuesta a /nota."""
    if nota is None:
        if not alerta.nota:
            return f"La {alerta.id} ya no tenía nota."
        return f"🗒 Quitada la nota de la {alerta.id}. El precio sigue igual."
    texto = f"🗒 La {alerta.id} ahora dice: <i>{escape(nota)}</i>"
    if alerta.nota:
        texto += f"\nAntes: <s>{escape(alerta.nota)}</s>"
    return texto + "\nEl precio sigue igual."


def formatear_pareja(
    arriba: Puntual, abajo: Puntual, precio: float, currency: str
) -> str:
    """Respuesta a /alerta bitcoin 60000 o 80000."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if arriba.coin_id == CARTERA:
        nombre, ahora = "tu cartera", "Ahora vale"
    else:
        nombre = escape(arriba.coin_id.replace("-", " ").title())
        ahora = "Ahora está a"
    texto = (
        f"🎯 Te aviso cuando <b>{nombre}</b> suba a "
        f"<b>{simbolo}{_num(arriba.objetivo)}</b> o baje a "
        f"<b>{simbolo}{_num(abajo.objetivo)}</b>, lo que pase antes.\n"
        f"{ahora} {simbolo}{_num(precio)}. Cuando salte una, quito la otra."
    )
    if arriba.caduca:
        cuando = arriba.caduca.astimezone()
        texto += f"\n⌛ Si no llega ninguna, se borran el {cuando:%d/%m a las %H:%M}."
    if arriba.condicion:
        texto += f"\n🔗 Y solo si además está {texto_condicion(arriba.condicion)}"
    if arriba.nota:
        texto += f"\n📝 {escape(arriba.nota)}"
    return texto


def formatear_pareja_quitada(quitadas: list[Puntual], currency: str) -> str:
    """Debajo del aviso: la otra de la pareja, que ya no hace falta."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    precios = " y ".join(f"{simbolo}{_num(a.objetivo)}" for a in quitadas)
    return f"🔗 Quito la otra de la pareja, la de {precios}."


def formatear_programados(lista: list[Programado]) -> str:
    """Respuesta de /cada a secas."""
    if not lista:
        return f"No tienes nada programado. Por ejemplo: {escape(EJEMPLO_CADA)}"
    lineas = ["⏰ <b>Lo que te mando solo</b>", ""]
    for p in lista:
        lineas.append(f"<code>{p.numero}</code>  {p.cuando}: {escape(p.comando)}")
    lineas.append(f"\nPara quitar uno: /cada quitar {lista[0].numero}")
    return "\n".join(lineas)


def formatear_atajos(lista: list[Atajo]) -> str:
    """Respuesta de /atajo a secas."""
    if not lista:
        return f"No tienes ningún atajo. Por ejemplo: {EJEMPLO_ATAJO}"
    lineas = ["⚡ <b>Tus atajos</b>", ""]
    for a in lista:
        lineas.append(f"/{a.nombre}: {escape(' + '.join(a.comandos))}")
    lineas.append(f"\nPara quitar uno: /atajo quitar {lista[0].nombre}")
    return "\n".join(lineas)


def formatear_rezagadas(lista: list[Rezagada]) -> str:
    """Respuesta de /rezagada a secas."""
    if not lista:
        return f"No vigilas ninguna así. Por ejemplo: {EJEMPLO_REZAGADA}"
    lineas = ["🐢 <b>Te aviso si se quedan atrás</b>", ""]
    for r in lista:
        lineas.append(
            f"<b>{_nombre(r.coin_id)}</b> contra {_nombre(r.contra)}: "
            f"{_pct(r.porcentaje)}% peor en 7 días"
        )
    primera = lista[0]
    lineas.append(f"\nPara quitar una: /rezagada {primera.coin_id} {primera.contra} no")
    return "\n".join(lineas)


def formatear_juntas(lista: list[Pareja]) -> str:
    """Respuesta de /juntas a secas."""
    if not lista:
        return (
            "No vigilas ninguna pareja. Dime dos que suelan ir a la vez y te aviso "
            f"si se separan: {EJEMPLO_JUNTAS}"
        )
    lineas = ["🔗 <b>Te aviso si dejan de ir juntas</b>", ""]
    for p in lista:
        linea = f"<b>{_nombre(p.una)}</b> y <b>{_nombre(p.otra)}</b>"
        lineas.append(linea + (" · separadas ahora" if p.avisada else ""))
    primera = lista[0]
    lineas.append(f"\nPara quitar una: /juntas {primera.una} {primera.otra} no")
    return "\n".join(lineas)


def _correlacion(valor: float) -> str:
    return f"{valor:+.2f}".replace(".", ",")


def formatear_aviso_juntas(p: Pareja, m: Medida) -> str:
    """Cuando dos que iban a la vez llevan unos días cada una por su lado."""
    una, otra = _nombre(p.una), _nombre(p.otra)
    lineas = [
        f"💔 <b>{una} y {otra} han dejado de ir juntas</b>",
        f"Estos {CORTA_JUNTAS} días: <b>{_correlacion(m.corta.valor)}</b> "
        "(+1 es moverse igual; 0, cada una a lo suyo)",
    ]
    if m.larga is not None:
        lineas.append(f"En el mes: {_correlacion(m.larga.valor)}")
    if m.cambio_una is not None and m.cambio_otra is not None:
        lineas.append(
            f"En {CORTA_JUNTAS} días: {una} {_pct_signo(m.cambio_una)} · "
            f"{otra} {_pct_signo(m.cambio_otra)}"
        )
    lineas.append(
        "Suele ser que a una le pasa algo que a la otra no. Míralas: "
        f"/comparar {p.una} {p.otra} {CORTA_JUNTAS}d"
    )
    return "\n".join(lineas)


def _pct_signo(valor: float) -> str:
    return f"{valor:+.1f}%".replace(".", ",")


def formatear_aviso_rezagada(
    r: Rezagada, dif: float, propia: float, contra: float
) -> str:
    """Cuando una lleva la semana haciéndolo mucho peor que la otra."""
    una, otra = _nombre(r.coin_id), _nombre(r.contra)
    return (
        f"🐢 <b>{una}</b> se queda atrás: en 7 días va un "
        f"<b>{dif:+.1f}%</b> frente a {otra}\n"
        f"<i>{una} {propia:+.1f}% · {otra} {contra:+.1f}%</i>"
    )


def _en(a: AlertaRatio) -> str:
    flecha = "🔺" if a.sube else "🔻"
    return f"1 <b>{_nombre(a.coin_id)}</b> {flecha} {_num(a.objetivo)}"


def formatear_alerta_ratio(a: AlertaRatio, ahora: float) -> str:
    """Respuesta al poner una /alerta eth/btc."""
    otra = _nombre(a.contra)
    return (
        f"⚖️ Hecho: te aviso cuando 1 <b>{_nombre(a.coin_id)}</b> "
        f"{'suba' if a.sube else 'baje'} a {_num(a.objetivo)} {otra}.\n"
        f"Ahora vale {_num(ahora)} {otra}.\n"
        f"Para quitarla: /alerta {escape(a.coin_id)}/{escape(a.contra)} no"
    )


def formatear_ratio_ahora(coin_id: str, contra: str, ahora: float) -> str:
    """/alerta eth/btc sin número: a cuánto está, para saber qué poner."""
    return (
        f"⚖️ 1 <b>{_nombre(coin_id)}</b> vale ahora {_num(ahora)} {_nombre(contra)}.\n"
        f"Ponle un número detrás: /alerta {escape(coin_id)}/{escape(contra)} "
        f"{_num(ahora * 1.1)}"
    )


def formatear_alertas_ratio(lista: list[AlertaRatio]) -> str:
    """Debajo de /alertas, las de una cripto en otra."""
    lineas = ["⚖️ <b>De una en otra</b>", ""]
    lineas += [f"{_en(a)} {_nombre(a.contra)}" for a in lista]
    primera = lista[0]
    lineas.append(
        f"\nPara quitar una: /alerta {escape(primera.coin_id)}/"
        f"{escape(primera.contra)} no"
    )
    return "\n".join(lineas)


def formatear_alerta_media(
    a: AlertaMedia, precio: float, media: float, currency: str
) -> str:
    """Respuesta al poner /alerta btc media200."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lado = "debajo" if a.sube else "encima"
    hacia = "la pase hacia arriba" if a.sube else "la pierda hacia abajo"
    return (
        f"🔔 La media de {a.dias} días de <b>{_nombre(a.coin_id)}</b> está en "
        f"<b>{simbolo}{_num(media)}</b> y el precio, por {lado} "
        f"({simbolo}{_num(precio)}).\n"
        f"Te aviso una vez cuando {hacia}. La media se mueve cada día, así que no "
        "es un precio fijo.\n"
        f"Para quitarla: /alerta {escape(a.coin_id)} media{a.dias} no"
    )


def formatear_alertas_media(lista: list[AlertaMedia]) -> str:
    """Debajo de /alertas, las de cruzar una media."""
    lineas = ["📈 <b>De cruzar una media</b>", ""]
    for a in lista:
        hacia = "pase por encima de" if a.sube else "caiga por debajo de"
        lineas.append(f"{_nombre(a.coin_id)}: que {hacia} la de {a.dias} días")
    primera = lista[0]
    lineas.append(
        f"\nPara quitar una: /alerta {escape(primera.coin_id)} media{primera.dias} no"
    )
    return "\n".join(lineas)


def formatear_aviso_media(
    a: AlertaMedia, precio: float, media: float, currency: str
) -> str:
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if a.sube:
        cabecera = f"📈 <b>{_nombre(a.coin_id)}</b> ha pasado por encima de su media"
    else:
        cabecera = f"📉 <b>{_nombre(a.coin_id)}</b> ha caído por debajo de su media"
    return (
        f"{cabecera} de {a.dias} días\n"
        f"Está a {simbolo}{_num(precio)} y la media, a {simbolo}{_num(media)}.\n"
        "<i>Ya he quitado la alerta.</i>"
    )


def formatear_maximo_puesto(a: AvisoMaximo, m: Maximo) -> str:
    """Respuesta al poner /ath btc avisa."""
    simbolo = SIMBOLOS.get(a.moneda.lower(), a.moneda.upper() + " ")
    falta = m.falta()
    como = f"le falta un +{falta:.2f}%" if falta else "ahora mismo está ahí"
    return (
        f"🔔 Te aviso cuando <b>{_nombre(a.coin_id)}</b> pase de "
        f"{simbolo}{_num(a.maximo)}, su máximo histórico ({como}).\n"
        "<i>Y de los siguientes, uno al día como mucho.</i>\n"
        f"Para quitarlo: /ath {escape(a.coin_id)} avisa no"
    )


def formatear_avisos_maximo(lista: list[AvisoMaximo]) -> str:
    """/ath avisa a secas: las que tienes puestas."""
    if not lista:
        return f"No tienes ningún aviso de máximos. Ponlo así: {EJEMPLO_MAXIMO}"
    lineas = ["🏔 <b>Avisos de máximo histórico</b>", ""]
    for a in lista:
        simbolo = SIMBOLOS.get(a.moneda.lower(), a.moneda.upper() + " ")
        lineas.append(f"{_nombre(a.coin_id)}: al pasar de {simbolo}{_num(a.maximo)}")
    lineas += ["", "<i>Para quitar uno: /ath btc avisa no</i>"]
    return "\n".join(lineas)


def formatear_aviso_maximo(antes: AvisoMaximo, ahora: AvisoMaximo, m: Maximo) -> str:
    """El aviso cuando una marca un nuevo máximo histórico."""
    simbolo = SIMBOLOS.get(ahora.moneda.lower(), ahora.moneda.upper() + " ")
    texto = (
        f"🏔 <b>{_nombre(ahora.coin_id)}</b> ha marcado un nuevo máximo histórico: "
        f"{simbolo}{_num(ahora.maximo)}\n"
        f"El que tenía apuntado era {simbolo}{_num(antes.maximo)}."
    )
    # Si lo marcó hace unas horas, puede que ya no esté ahí.
    if m.falta():
        texto += f" Ahora está a {simbolo}{_num(m.precio)}."
    return texto + (
        "\n<i>Si marca más, te aviso mañana. "
        f"Para quitarlo: /ath {escape(ahora.coin_id)} avisa no</i>"
    )


def formatear_racha_puesta(a: AvisoRacha) -> str:
    """Respuesta al poner /racha btc avisa 5."""
    return (
        f"🔔 Te aviso cuando <b>{_nombre(a.coin_id)}</b> lleve {a.dias} días "
        "seguidos subiendo o bajando, una vez por racha.\n"
        "<i>Cuento días ya cerrados: el de hoy, a medias, aún puede darse la "
        f"vuelta.</i>\nPara quitarlo: /racha {escape(a.coin_id)} avisa no"
    )


def formatear_avisos_racha(lista: list[AvisoRacha]) -> str:
    """/racha avisa a secas: las que tienes puestas."""
    if not lista:
        return f"No tienes ningún aviso de racha. Ponlo así: {EJEMPLO_RACHA}"
    lineas = ["🔥 <b>Avisos de racha</b>", ""]
    for a in lista:
        lineas.append(f"{_nombre(a.coin_id)}: al llevar {a.dias} días seguidos")
    lineas += ["", "<i>Para quitar uno: /racha btc avisa no</i>"]
    return "\n".join(lineas)


def formatear_aviso_racha(coin_id: str, r: Racha, currency: str) -> str:
    """El aviso cuando una llega a los días de racha que pediste."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if r.sube:
        cabecera = f"🔥 <b>{_nombre(coin_id)}</b> lleva {r.dias} días seguidos subiendo"
    else:
        cabecera = f"🧊 <b>{_nombre(coin_id)}</b> lleva {r.dias} días seguidos bajando"
    cambio = f"{r.cambio:+.1f}".replace(".", ",")
    return (
        f"{cabecera}\n"
        f"Desde el {r.desde:%d/%m}: de {simbolo}{_num(r.antes)} a "
        f"{simbolo}{_num(r.ahora)}, un {cambio}%.\n"
        f"<i>No te vuelvo a avisar de esta racha. Más en /racha {escape(coin_id)}</i>"
    )


def formatear_aviso_ratio(a: AlertaRatio, ahora: float) -> str:
    una, otra = _nombre(a.coin_id), _nombre(a.contra)
    verbo = "ha subido" if a.sube else "ha bajado"
    return (
        f"⚖️ <b>{una}</b> {verbo} a <b>{_num(ahora)}</b> {otra}\n"
        f"<i>Tu alerta era de {_num(a.objetivo)}. Ya la he quitado.</i>"
    )


def _stop_quien(s: Stop) -> tuple[str, str, str]:
    """El nombre, lo que costó y cómo se dice lo de ahora, para /stop."""
    if s.coin_id == CARTERA:
        return "tu cartera", "lo que metiste", "Ahora vale"
    return (
        escape(s.coin_id.replace("-", " ").title()),
        "lo que te costó",
        "Ahora está a",
    )


def formatear_stop(s: Stop, numero: int, currency: str) -> str:
    """Respuesta al crear un /stop."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre, coste, ahora = _stop_quien(s)
    emoji, verbo, lado = (
        ("🎯", "sube", "por encima") if s.sube else ("🛑", "baja", "por debajo")
    )
    media = "" if s.coin_id == CARTERA else " de media"
    texto = (
        f"{emoji} Te aviso si <b>{nombre}</b> {verbo} a "
        f"<b>{simbolo}{_num(s.objetivo)}</b>, un {_pct(abs(s.porcentaje))}% {lado} "
        f"de {coste} ({simbolo}{_num(s.coste)}{media}).\n"
        f"{ahora} {simbolo}{_num(s.ahora)}: vas {_signo(s.llevas)}. "
        "Solo te aviso una vez.\n"
        f"Es la número {numero} de /alertas."
    )
    if s.coin_id != CARTERA:
        texto += "\n<i>Si compras o vendes, lo muevo solo a tu nuevo precio medio.</i>"
    return texto


def formatear_stop_movil(
    coin_id: str,
    porcentaje: float,
    ahora: float,
    objetivo: float,
    numero: int,
    currency: str,
) -> str:
    """Respuesta al crear un /stop movil."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    es_cartera = coin_id == CARTERA
    nombre = "tu cartera" if es_cartera else escape(coin_id.replace("-", " ").title())
    esta = "vale" if es_cartera else "está a"
    return (
        f"🛑 Te aviso si <b>{nombre}</b> baja un {_pct(abs(porcentaje))}% desde lo "
        "más alto que toque.\n"
        f"Ahora {esta} {simbolo}{_num(ahora)}, así que hoy saltaría a "
        f"<b>{simbolo}{_num(objetivo)}</b>. Si sube, el aviso sube con ella; si "
        "baja, se queda donde estaba.\n"
        f"Es la número {numero} de /alertas."
    )


def formatear_stop_pasado(s: Stop) -> str:
    """/stop a un % por el que ya has pasado: saltaría en el siguiente ciclo."""
    nombre, coste, _ = _stop_quien(s)
    return (
        f"Con <b>{nombre}</b> ya vas {_signo(s.llevas)} sobre {coste}, "
        f"más allá del {_pct(s.porcentaje)}%. Ponlo más lejos o mira /cartera"
    )


def formatear_escalera(e: Escalera, numeros: list[int], currency: str) -> str:
    """Respuesta al poner una /escalera."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(e.coin_id.replace("-", " ").title())
    cuanto = "todo lo que tienes"
    if e.porcentaje < 100:
        cuanto = f"el {_pct(e.porcentaje)}%"
    lineas = [
        f"🪜 <b>Escalera de venta de {nombre}</b>",
        f"Vendes {cuanto} ({texto_cantidad(e.vendido)}) en "
        f"{len(e.escalones)} escalones:",
        "",
    ]
    for i, x in enumerate(e.escalones, 1):
        linea = (
            f"{i}. A <b>{simbolo}{_num(x.precio)}</b>: vende "
            f"{texto_cantidad(x.cantidad)} → {simbolo}{_num(x.cobrado)}"
        )
        if x.ganancia is not None:
            linea += f"  <i>({_ganancia(x.ganancia, simbolo)}"
            if x.hacienda and x.hacienda > 0:
                linea += f", a Hacienda {simbolo}{_num(x.hacienda)}"
            linea += ")</i>"
        lineas.append(linea)

    lineas += ["", f"Si llega arriba del todo, cobrarías {simbolo}{_num(e.cobrado)}"]
    if e.ganancia is None:
        lineas.append("No sé lo que te costó, así que no saco lo que ganarías.")
    else:
        lineas.append(
            f"{_flecha(e.ganancia)} Le sacarías <b>{_ganancia(e.ganancia, simbolo)}</b>"
        )
        if e.hacienda and e.hacienda > 0:
            lineas.append(f"💸 A Hacienda, unos <b>{simbolo}{_num(e.hacienda)}</b>")
    if e.queda > 0:
        lineas.append(f"Te quedarían {texto_cantidad(e.queda)}")

    cuales = ", ".join(str(n) for n in numeros[:-1]) + f" y {numeros[-1]}"
    lineas += [
        "",
        f"Te aviso al llegar a cada uno: son las alertas {cuales} de /alertas.",
        "<i>No vendo ni apunto nada. Hacienda, con FIFO, sin comisiones y "
        "como si todos los escalones cayeran este año.</i>",
    ]
    if currency.lower() != "eur":
        lineas.append(
            f"<i>Ojo: va en {currency.upper()}, y Hacienda lo quiere en euros.</i>"
        )
    return "\n".join(lineas)


def formatear_escalera_compra(
    e: EscaleraCompra, numeros: list[int], currency: str
) -> str:
    """Respuesta al poner una /escalera compra."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(e.coin_id.replace("-", " ").title())
    lineas = [f"🪜 <b>Escalera de compra de {nombre}</b>"]
    if e.gasto is None:
        lineas.append(f"Te aviso al bajar, en {len(e.escalones)} escalones:")
    else:
        lineas.append(
            f"Metes {simbolo}{_num(e.gasto)} en {len(e.escalones)} escalones:"
        )
    lineas.append("")
    for i, x in enumerate(e.escalones, 1):
        bajada = (x.precio / e.ahora - 1) * 100
        linea = f"{i}. A <b>{simbolo}{_num(x.precio)}</b> ({_signo(bajada)})"
        if x.gasto is not None:
            # Redondeo a satoshis: 300/60000 sale con colas de 17 decimales.
            cantidad = texto_cantidad(round(x.cantidad, 8))
            linea += f": mete {simbolo}{_num(x.gasto)} → {cantidad}"
        lineas.append(linea)

    lineas += ["", f"Ahora está a {simbolo}{_num(e.ahora)}."]
    if e.comprado is not None:
        lineas.append(
            f"Si baja hasta abajo del todo, tendrías "
            f"{texto_cantidad(round(e.comprado, 8))} más, a "
            f"<b>{simbolo}{_num(e.media)}</b> de media"
        )
        if e.media_antes is not None and e.media_despues is not None:
            lineas.append(
                f"Tu precio medio pasaría de {simbolo}{_num(e.media_antes)} "
                f"a <b>{simbolo}{_num(e.media_despues)}</b>"
            )

    cuales = ", ".join(str(n) for n in numeros[:-1]) + f" y {numeros[-1]}"
    lineas += [
        "",
        f"Te aviso al llegar a cada uno: son las alertas {cuales} de /alertas.",
        "<i>No compro nada. Cuando compres, apúntalo con /compra.</i>",
    ]
    return "\n".join(lineas)


def formatear_sin_objetivo(coin_id: str, precio: float, currency: str) -> str:
    """/alerta con la cripto pero sin precio: a cuanto esta y un ejemplo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if coin_id == CARTERA:
        ahora = f"💰 <b>Tu cartera</b> vale {simbolo}{_num(precio)}."
    else:
        nombre = escape(coin_id.replace("-", " ").title())
        ahora = f"💰 <b>{nombre}</b> está a {simbolo}{_num(precio)}."
    comando = f"/alerta {escape(coin_id)}"
    return (
        f"{ahora}\n¿A cuánto te aviso? Por ejemplo {comando} {ejemplo(precio)} "
        f"o {comando} +10%"
    )


def formatear_puntuales(
    alertas: list[Puntual],
    currency: str,
    precios: dict[str, float] | None = None,
    ahora: datetime | None = None,
    parejas: dict[int, int] | None = None,
    de: str | None = None,
) -> str:
    """Respuesta de /alertas. Con precios, dice cuanto le falta a cada una. Con de,
    solo hay las de esa cripto."""
    titulo = escape((de or "").replace("-", " ").title())
    if de == CARTERA:
        titulo = "tu cartera"
    if not alertas and de:
        return f"No tienes alertas de {titulo}. Todas en /alertas"
    if not alertas:
        return "No tienes alertas puestas. Crea una con /alerta bitcoin 70000"

    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = [f"🎯 <b>Tus alertas{f' de {titulo}' if de else ''}</b>", ""]
    puestas = {a.id for a in alertas}
    for a in alertas:
        nombre = (
            "Tu cartera"
            if a.coin_id == CARTERA
            else escape(a.coin_id.replace("-", " ").title())
        )
        flecha = "🔺" if a.sube else "🔻"
        linea = (
            f"<code>{a.id}</code>  <b>{nombre}</b> {flecha} {simbolo}{_num(a.objetivo)}"
        )
        if a.repite:
            linea += "  🔁"
        if a.caduca:
            linea += f"  ⌛ {a.caduca.astimezone():%d/%m}"
        falta = _falta((precios or {}).get(a.coin_id), a)
        if a.dormida:
            falta = "ya avisó, vuelve a vigilar al alejarse"
        if a.pausada:
            linea += "  ⏸"
            con = "" if a.pausada_hasta else "con "
            falta = f"en pausa, vuelve {con}{_vuelve(a)}"
        lineas.append(f"{linea}  <i>{falta}</i>" if falta else linea)
        hecho = progreso(a, (precios or {}).get(a.coin_id))
        if hecho is not None:
            lineas.append(f"      {_barra_progreso(hecho)}")
        if a.creada:
            puesta = hace(a.creada, ahora or datetime.now(a.creada.tzinfo))
            lineas.append(f"      🕐 <i>puesta {puesta}</i>")
        if a.condicion:
            lineas.append(f"      🔗 si {texto_condicion(a.condicion)}")
        otra = (parejas or {}).get(a.id)
        # Si quitaste la otra a mano, esta ya va sola aunque quede la fila.
        if otra in puestas:
            lineas.append(
                f"      🔗 <i>va con la {otra}: si salta una, quito la otra</i>"
            )
        if a.nota:
            lineas.append(f"      📝 {escape(a.nota)}")
    lineas.append(f"\nPara quitar una: /quitar {alertas[0].id}")
    # Filtradas, "todas" borraría también las de las demás.
    if len(alertas) > 1:
        lineas[-1] += f" · todas: /quitar {escape(de) if de else 'todas'}"
    if de:
        lineas.append("Las de todas: /alertas")
    return "\n".join(lineas)


def formatear_saltadas(
    lista: list[Saltada],
    currency: str,
    precios: dict[str, float],
    total: int,
    de: str | None = None,
    ahora: datetime | None = None,
) -> str:
    """/alertas saltadas: cuándo avisó cada una y lo que se ha movido desde entonces."""
    titulo = escape((de or "").replace("-", " ").title())
    if de == CARTERA:
        titulo = "tu cartera"
    if not lista:
        return (
            f"Aún no ha saltado ninguna{f' de {titulo}' if de else ''}, o fue antes de "
            "que empezara a apuntarlas. Las que tienes puestas: /alertas"
        )
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = [f"🎯 <b>Las que ya saltaron{f' de {titulo}' if de else ''}</b>"]
    for s in lista:
        nombre = (
            "Tu cartera"
            if s.coin_id == CARTERA
            else escape(s.coin_id.replace("-", " ").title())
        )
        momento = s.cuando.astimezone()
        cuanto = hace(s.cuando, ahora or datetime.now(momento.tzinfo))
        # "hoy" son las últimas 24 h: puede ser de ayer por la noche.
        cuando = f"{momento:%d/%m a las %H:%M}"
        if cuanto != "hoy":
            cuando = f"{cuanto}, el {cuando}"
        flecha = "🔺" if s.sube else "🔻"
        lineas += [
            "",
            f"<b>{nombre}</b> {flecha} {simbolo}{_num(s.objetivo)}  <i>{cuando}</i>",
        ]
        cambio = s.desde_entonces(precios.get(s.coin_id))
        if cambio is not None:
            lineas.append(
                f"      Ahora {simbolo}{_num(precios[s.coin_id])}  ·  "
                f"desde entonces {cambio:+.2f}%"
            )
        if s.nota:
            lineas.append(f"      📝 {escape(s.nota)}")
    if total > len(lista):
        lineas.append(f"\n<i>Las {len(lista)} últimas de {total}.</i>")
    return "\n".join(lineas)


def formatear_cerca(cerca: list[tuple[Puntual, float]], currency: str) -> str:
    """Las /alerta que estan a punto, para el resumen del dia."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    lineas = ["🎯 <b>A punto de saltar</b>"]
    for a, falta in cerca:
        nombre = (
            "Tu cartera"
            if a.coin_id == CARTERA
            else escape(a.coin_id.replace("-", " ").title())
        )
        flecha = "🔺" if a.sube else "🔻"
        lineas.append(
            f"<b>{nombre}</b> {flecha} {simbolo}{_num(a.objetivo)}  "
            f"<i>(falta {falta:+.2f}%)</i>"
        )
        if a.nota:
            lineas.append(f"      📝 {escape(a.nota)}")
    return "\n".join(lineas)


def formatear_lejos(cuantas: int, a: Puntual, falta: float, currency: str) -> str:
    """Si ninguna esta a punto, una linea para que no se te olvide que las tienes."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = (
        "Tu cartera"
        if a.coin_id == CARTERA
        else escape(a.coin_id.replace("-", " ").title())
    )
    flecha = "🔺" if a.sube else "🔻"
    tienes = "Tienes 1 alerta" if cuantas == 1 else f"Tienes {cuantas} alertas"
    cual = "" if cuantas == 1 else ", la más cerca"
    return (
        f"🎯 {tienes}{cual}: <b>{nombre}</b> {flecha} {simbolo}{_num(a.objetivo)}  "
        f"<i>(falta {falta:+.2f}%)</i>"
    )


def formatear_olvidadas(
    lista: list[tuple[Puntual, float]], currency: str, ahora: datetime
) -> str:
    """Las de hace meses que siguen lejos, por si ya no te sirven."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if len(lista) == 1:
        lineas = ["🕸️ Esta alerta lleva meses puesta y le queda mucho:"]
    else:
        lineas = ["🕸️ Estas alertas llevan meses puestas y les queda mucho:"]
    for a, falta in lista:
        nombre = (
            "Tu cartera"
            if a.coin_id == CARTERA
            else escape(a.coin_id.replace("-", " ").title())
        )
        flecha = "🔺" if a.sube else "🔻"
        puesta = hace(a.creada, ahora) if a.creada else ""
        lineas.append(
            f"<code>{a.id}</code>  <b>{nombre}</b> {flecha} {simbolo}{_num(a.objetivo)}"
            f"  <i>(falta {falta:+.0f}%, {puesta})</i>"
        )
    ids = " ".join(str(a.id) for a, _ in lista)
    lineas.append(f"¿Siguen valiendo? Si no: /quitar {ids}")
    return "\n".join(lineas)


def _linea_caduca(a: Puntual, currency: str) -> str:
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = (
        "Tu cartera"
        if a.coin_id == CARTERA
        else escape(a.coin_id.replace("-", " ").title())
    )
    flecha = "🔺" if a.sube else "🔻"
    linea = f"<b>{nombre}</b> {flecha} {simbolo}{_num(a.objetivo)}"
    return f"{linea}  📝 {escape(a.nota)}" if a.nota else linea


def formatear_por_caducar(alertas: list[Puntual], currency: str) -> str:
    """El día de antes, para que puedas alargarlas."""
    titulo = "Está a punto" if len(alertas) == 1 else "Están a punto"
    lineas = [f"⏳ <b>{titulo} de caducar</b>", ""]
    for a in alertas:
        hasta = f"{a.caduca.astimezone():%d/%m a las %H:%M}"
        lineas.append(f"{_linea_caduca(a, currency)}\nSe borra el {hasta}")
    lineas.append(f"\n<i>Si quieres otro rato, /alargar {alertas[0].id} 2d</i>")
    return "\n".join(lineas)


def formatear_alargadas(
    alargadas: list[Puntual], sin_fecha: list[int], no_estan: list[int]
) -> str:
    """Respuesta de /alargar, cada una con su fecha nueva."""
    lineas = [
        f"⌛ La {a.id} caduca ahora el {a.caduca.astimezone():%d/%m/%Y a las %H:%M}."
        for a in alargadas
    ]
    if sin_fecha:
        cuales = _numeros(sin_fecha)
        caduca = "caducan" if len(sin_fecha) > 1 else "caduca"
        lineas.append(f"{cuales[0].upper()}{cuales[1:]} no {caduca}, no hace falta.")
    if no_estan:
        lineas.append(f"No tengo {_numeros(no_estan)}. Mira /alertas")
    return "\n".join(lineas)


def formatear_caducadas(alertas: list[Puntual], currency: str) -> str:
    """Las de /alerta que se han borrado por tiempo sin llegar a su precio."""
    titulo = "Ha caducado" if len(alertas) == 1 else "Han caducado"
    lineas = [f"⌛ <b>{titulo} sin llegar</b>", ""]
    lineas += [_linea_caduca(a, currency) for a in alertas]
    lineas.append("\n<i>Si te sigue interesando, vuelve a ponerla con /alerta</i>")
    return "\n".join(lineas)


def formatear_quitadas(quitadas: list[int], no_estaban: list[int]) -> str:
    """Respuesta de /quitar con los numeros que habia y los que no."""
    lineas = []
    if len(quitadas) == 1:
        lineas.append("🗑 Alerta quitada.")
    elif quitadas:
        lineas.append(f"🗑 {len(quitadas)} alertas quitadas.")

    if len(no_estaban) == 1:
        lineas.append(
            f"No tengo ninguna alerta con el número {no_estaban[0]}. Mira /alertas"
        )
    elif no_estaban:
        numeros = ", ".join(str(n) for n in no_estaban[:-1])
        lineas.append(
            f"No tengo ninguna alerta con los números {numeros} y {no_estaban[-1]}. "
            "Mira /alertas"
        )
    return "\n".join(lineas)


def formatear_recuperadas(numeros: list[int]) -> str:
    """Respuesta al botón de deshacer un /quitar."""
    if not numeros:
        return "Esas ya no las puedo recuperar: solo guardo las del último /quitar."
    if len(numeros) == 1:
        return f"↩️ Vuelve a estar puesta la {numeros[0]}. Mírala en /alertas"
    return f"↩️ Vuelven a estar puestas las {len(numeros)}. Míralas en /alertas"


def formatear_pausadas(
    cambian: list[Puntual],
    ya_estaban: list[int],
    no_estan: list[int],
    pausada: bool,
    llegadas: list[int] | None = None,
    hasta: datetime | None = None,
) -> str:
    """Respuesta de /pausar y /reanudar. llegadas son las que ya están en su precio."""
    lineas = []
    cuales = _numeros([a.id for a in cambian])
    varias = len(cambian) > 1
    if cambian and pausada:
        reanudar = f"/reanudar {' '.join(str(a.id) for a in cambian)}"
        if hasta:
            lineas.append(
                f"⏸ En pausa {cuales} hasta el {hasta.astimezone():%d/%m a las %H:%M}. "
                f"Luego {'vuelven solas' if varias else 'vuelve sola'}; antes, con "
                f"{reanudar}"
            )
        else:
            lineas.append(
                f"⏸ En pausa {cuales}. No {'avisan' if varias else 'avisa'} hasta que "
                f"mandes {reanudar}"
            )
        if any(a.caduca for a in cambian):
            lineas.append("⌛ La caducidad sigue corriendo aunque esté en pausa.")
    elif cambian:
        lineas.append(f"▶️ {'Vuelven' if varias else 'Vuelve'} a avisar {cuales}.")
    if llegadas:
        han = "han" if len(llegadas) > 1 else "ha"
        lineas.append(
            f"Ojo, {_numeros(llegadas)} ya {han} llegado a su precio: te aviso en "
            "la próxima consulta."
        )
    if ya_estaban:
        estaba = "estaban" if len(ya_estaban) > 1 else "estaba"
        como = "en pausa" if pausada else "avisando"
        ya = _numeros(ya_estaban)
        lineas.append(f"{ya[0].upper()}{ya[1:]} ya {estaba} {como}.")
    if no_estan:
        lineas.append(f"No tengo {_numeros(no_estan)}. Mira /alertas")
    return "\n".join(lineas)


def _numeros(ids: list[int]) -> str:
    """[3] -> 'la 3'; [2, 5, 7] -> 'las 2, 5 y 7'."""
    if len(ids) == 1:
        return f"la {ids[0]}"
    return f"las {', '.join(str(n) for n in ids[:-1])} y {ids[-1]}" if ids else ""


def formatear_vigiladas(
    watchlist: list[Watch], currency: str, desde_telegram: set[str]
) -> str:
    """Respuesta de /vigilar a secas."""
    lineas = ["👀 <b>Lo que vigilo</b>", ""]
    for w in watchlist:
        nombre = escape(w.coin_id.replace("-", " ").title())
        linea = f"<b>{nombre}</b>  {describir(w, currency)}"
        # Si no, no hay forma de saber por que no cuadra con el .env
        if w.coin_id in desde_telegram:
            linea += "  <i>(desde Telegram)</i>"
        lineas.append(linea)

    lineas.append("\nPara cambiarlo: /vigilar solana %5 o /dejar solana")
    return "\n".join(lineas)
