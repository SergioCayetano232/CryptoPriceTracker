"""Los mensajes de objetivos, planes de compra y metas."""

from datetime import date, datetime, timedelta

from ..indicadores.rango import barra
from ..informes.mes import MESES
from ..informes.panel import Hito
from ..inversion.apy import Tramo
from ..inversion.constancia import AÑOS as AÑOS_CONSTANCIA
from ..inversion.constancia import Constancia
from ..inversion.limite import Limite
from ..inversion.liquidacion import MANTENIMIENTO, Liquidacion
from ..inversion.meta import Meta, MetaCripto
from ..inversion.movimientos import texto_cantidad
from ..inversion.municion import Municion
from ..inversion.objetivo import Escenario
from ..inversion.plan import MAX_AÑOS as MAX_AÑOS_PLAN
from ..inversion.plan import POR_AÑO, Aguante, Camino, para_que_dure
from ..inversion.plan import TEXTO as TEXTO_PLAN
from ..inversion.plan import cuanto as cuanto_plan
from ..inversion.posicion import Entrada
from ..inversion.promediar import Promedio
from ..inversion.volver import Volver
from ..nucleo import periodo
from ..nucleo.telegram import escape
from .base import (
    SIMBOLOS,
    _barra_progreso,
    _es,
    _flecha,
    _ganancia,
    _hace,
    _nombre,
    _num,
    _signo,
)


def formatear_objetivo(e: Escenario, currency: str) -> str:
    """Respuesta de /objetivo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(e.coin_id.replace("-", " ").title())
    diferencia = e.despues - e.ahora

    texto = (
        f"🎯 Si <b>{nombre}</b> llega a <b>{simbolo}{_num(e.objetivo)}</b> "
        f"({e.cambio:+.2f}%), tu cartera valdría <b>{simbolo}{_num(e.despues)}</b>\n"
        f"{_flecha(diferencia)} {_ganancia(diferencia, simbolo)} respecto a hoy "
        f"({simbolo}{_num(e.ahora)})"
    )
    if e.invertido:
        ganancia = e.despues - e.invertido
        texto += (
            f"\nSobre lo invertido, {_ganancia(ganancia, simbolo)} "
            f"({ganancia / e.invertido * 100:+.2f}%)"
        )
    return texto + (
        f"\n<i>Tus {texto_cantidad(e.cantidad)} {nombre} pasarían de "
        f"{simbolo}{_num(e.cantidad * e.precio)} a "
        f"{simbolo}{_num(e.cantidad * e.objetivo)}</i>"
    )


def _lado_volver(v: Volver, que: str, simbolo: str) -> list[str]:
    """Las que más dinero mueven primero."""
    a = {f.coin_id: getattr(f, que) for f in v.filas}
    lineas = []
    for f in sorted(v.filas, key=lambda f: -abs(f.cambia(a[f.coin_id]))):
        punto = a[f.coin_id]
        if punto.precio == f.precio:
            lineas.append(f"<b>{_nombre(f.coin_id)}</b>  ya está ahí")
            continue
        lineas.append(
            f"<b>{_nombre(f.coin_id)}</b>  {_ganancia(f.cambia(punto), simbolo)} · "
            f"{_signo(f.porcentaje(punto))}\n"
            f"   <i>a {simbolo}{_num(punto.precio)}, como el "
            f"{punto.cuando.astimezone():%d/%m/%Y}</i>"
        )
    return lineas


def formatear_volver(
    v: Volver, horas: float, currency: str, cortas: list[str] | None = None
) -> str:
    """Respuesta de /volver. cortas son las que no tienen el tramo entero guardado."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [
        f"↩️ <b>Si cada una volviera a…</b> · {periodo.nombre(horas)}",
        f"Hoy tu cartera vale {simbolo}{_num(v.ahora)}",
    ]
    for icono, nombre, que, total in (
        ("🏔️", "su máximo", "maximo", v.arriba),
        ("🕳️", "su mínimo", "minimo", v.abajo),
    ):
        texto += [
            "",
            f"{icono} <b>A {nombre}: {simbolo}{_num(total)}</b> "
            f"({_signo((total / v.ahora - 1) * 100)})",
            *_lado_volver(v, que, simbolo),
        ]

    notas = ["Cada una tuvo el suyo un día distinto: no es lo que llegaste a tener"]
    if v.quietas:
        notas.append(f"{', '.join(map(_nombre, v.quietas))}: se queda como está")
    if v.sin_precios:
        nombres = ", ".join(map(_nombre, v.sin_precios))
        notas.append(f"Sin precios guardados, no la muevo: {nombres}")
    if cortas:
        nombres = ", ".join(map(_nombre, cortas))
        notas.append(f"No tengo el tramo entero de {nombres}: se baja con /rellenar")
    return "\n".join([*texto, "", f"<i>{'. '.join(notas)}</i>"])


HITOS = {
    "primera": ("🌱", "Tu primera compra: {}"),
    "grande": ("🐋", "Tu compra más grande: {}"),
    "venta": ("👋", "Tu primera venta: {}"),
    "recompensa": ("🪙", "Tu primera recompensa: {}"),
    "numero": ("🔁", "Tu compra número {n}: {}"),
    "nueva": ("✨", "Entra {} en tu cartera"),
    "record": ("🏔️", "Lo más que ha valido tu cartera"),
}


def formatear_historia(
    hitos: list[Hito], valor: float | None, hoy: date, currency: str
) -> str:
    """Respuesta de /historia."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = ["📖 <b>Tu historia</b>"]
    for h in hitos:
        icono, titular = HITOS[h.que]
        dia = h.cuando.astimezone().date()
        nombre = _nombre(h.coin_id) if h.coin_id else ""
        debajo = []
        if h.dinero:
            # El récord es lo que valía, y una recompensa no la pagaste.
            por = {"record": "", "recompensa": "valía "}.get(h.que, "por ")
            debajo.append(f"{por}{simbolo}{_num(h.dinero)}")
        if h.cambio is not None:
            debajo.append(f"{_flecha(h.cambio)} {_signo(h.cambio)} desde entonces")
        texto += [
            "",
            f"<i>{dia.day} de {MESES[dia.month - 1]} de {dia.year}</i>",
            f"{icono} <b>{titular.format(nombre, n=h.numero)}</b>",
        ]
        if debajo:
            texto.append(" · ".join(debajo))
    dias = (hoy - hitos[0].cuando.astimezone().date()).days
    van = "Hoy" if dias < 1 else f"Hoy, {cuanto_plan(dias)} después"
    vale = f", tu cartera vale {simbolo}{_num(valor)}" if valor else ""
    return "\n".join([*texto, "", f"📍 <b>{van}</b>{vale}"])


def formatear_municion(m: Municion, currency: str) -> str:
    """Respuesta de /municion."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = _nombre(m.coin_id)
    parte = f"{m.porcentaje:.1f}".replace(".", ",")
    texto = [
        f"💣 <b>Tu munición: {simbolo}{_num(m.total)}</b>",
        f"Es el {parte}% de tu cartera",
    ]
    if len(m.estables) > 1:
        texto += [
            f"   {_nombre(v.coin_id)}  {simbolo}{_num(v.valor)}" for v in m.estables
        ]
    texto += ["", f"Si la metes toda en <b>{nombre}</b>:"]
    for d in m.disparos:
        cuando = f"si cae un {d.caida}%" if d.caida else "hoy"
        # Ocho decimales de ethereum no los lee nadie.
        cuanto = texto_cantidad(round(d.compras, 6) or d.compras)
        linea = f"• {cuando}, a {simbolo}{_num(d.precio)}: <b>{cuanto}</b>"
        if d.medio is not None:
            linea += f"\n   <i>te quedaría a {simbolo}{_num(d.medio)} de media</i>"
        texto.append(linea)

    hoy, peor = m.disparos[0], m.disparos[-1]
    mas = f"{(peor.compras / hoy.compras - 1) * 100:.0f}"
    notas = [f"Con un {peor.caida}% menos de precio compras un {mas}% más"]
    if m.medio is not None:
        notas.append(f"Ahora te sale a {simbolo}{_num(m.medio)} de media")
    notas.append("Sin comisiones, y cambiar estables también cuenta para Hacienda")
    return "\n".join([*texto, "", f"<i>{'. '.join(notas)}</i>"])


def formatear_promediar(p: Promedio, currency: str) -> str:
    """Respuesta de /promediar."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(p.coin_id.replace("-", " ").title())
    medio = f"{simbolo}{_num(p.medio)}"
    objetivo = f"{simbolo}{_num(p.objetivo)}"
    ahora = f"{simbolo}{_num(p.precio)}"

    if p.ya_esta:
        return (
            f"🟢 <b>{nombre}</b> ya te sale a {medio}, que no pasa de {objetivo}. "
            "No te hace falta comprar más."
        )
    if p.imposible:
        return (
            f"🔴 <b>{nombre}</b> está a {ahora}: comprando a ese precio, tu medio "
            f"baja hacia ahí pero nunca de ahí. Pide uno entre {ahora} y {medio}."
        )

    despues = p.cantidad + p.comprar
    return (
        f"⚖️ <b>Para que {nombre} te salga a {objetivo}</b>\n\n"
        f"Compra <b>{texto_cantidad(p.comprar)} {nombre}</b> por "
        f"<b>{simbolo}{_num(p.dinero)}</b> al precio de ahora ({ahora})\n"
        f"<i>Tienes {texto_cantidad(p.cantidad)} a {medio} de media; después "
        f"tendrías {texto_cantidad(despues)} a {objetivo}. Sin comisiones.</i>"
    )


def formatear_posicion(e: Entrada, currency: str) -> str:
    """Respuesta de /posicion."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    capital = f"{simbolo}{_num(e.capital)}"
    riesgo = f"{e.riesgo:g}".replace(".", ",")
    stop = f"-{e.stop:.2f}".rstrip("0").rstrip(".").replace(".", ",")

    texto = ["📐 <b>Cuánto meter</b>", ""]
    if e.todo:
        real = f"{e.perdida / e.capital * 100:.2f}".rstrip("0").rstrip(".")
        texto.append(
            f"Con el stop tan cerca ({stop}%) puedes meter los <b>{capital}</b> "
            f"enteros: si salta, pierdes {simbolo}{_num(e.perdida)}, un "
            f"{real.replace('.', ',')}%, dentro del {riesgo}% que aceptas"
        )
    else:
        texto.append(
            f"Con {capital} y aceptando perder un {riesgo}%, mete "
            f"<b>{simbolo}{_num(e.dinero)}</b>"
        )
        texto.append(
            f"Si salta el stop ({stop}%), pierdes {simbolo}{_num(e.perdida)} y no más"
        )

    if e.coin_id and e.cantidad is not None:
        nombre = escape(e.coin_id.replace("-", " ").title())
        texto.append(
            f"\nSon <b>{texto_cantidad(e.cantidad)} {nombre}</b> a "
            f"{simbolo}{_num(e.precio)}; el stop, a "
            f"<b>{simbolo}{_num(e.precio_stop)}</b>"
        )
    texto.append("<i>Sin contar comisiones ni que el stop salte algo más abajo</i>")
    return "\n".join(texto)


def formatear_liquidacion(
    liq: Liquidacion, currency: str, alerta: int | None, pedida: bool
) -> str:
    """Respuesta de /liquidacion. alerta es el número de la que se ha puesto."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(liq.coin_id.replace("-", " ").title())
    veces = f"{liq.apalancamiento:g}".replace(".", ",")
    lado = "largo" if liq.largo else "corto"
    hacia = "por debajo" if liq.largo else "por encima"
    aguanta = f"{liq.aguanta:.1f}".replace(".", ",")

    texto = [
        "💥 <b>Liquidación</b>",
        "",
        f"{nombre} en {lado} x{veces} desde {simbolo}{_num(liq.entrada)}: te "
        f"liquidan a <b>{simbolo}{_num(liq.liquida)}</b>, un {aguanta}% {hacia} "
        "de la entrada",
    ]
    if liq.liquidado:
        texto.append(
            f"A {simbolo}{_num(liq.precio)}, que es lo de ahora, ya te habrían "
            "liquidado"
        )
    elif liq.entrada != liq.precio:
        falta = f"{abs(liq.falta):.1f}".replace(".", ",")
        texto.append(f"Ahora está a {simbolo}{_num(liq.precio)}: le queda un {falta}%")
    texto.append("Si llega, pierdes todo lo que pusiste de margen en esa posición")

    if alerta is not None:
        texto.append(
            f"\n🔔 Te aviso a <b>{simbolo}{_num(liq.aviso)}</b>, a tres cuartos del "
            f"camino. Es la alerta {alerta}: la quitas con /quitar {alerta}"
        )
    elif pedida and not liq.liquidado:
        texto.append(
            f"\nNo te pongo el aviso: a {simbolo}{_num(liq.precio)} ya ha pasado de "
            f"{simbolo}{_num(liq.aviso)}, donde iría"
        )
    elif not pedida:
        texto.append(
            "\nCon <code>avisa</code> al final te pongo una alerta antes de llegar"
        )
    mantenimiento = f"{MANTENIMIENTO:g}".replace(".", ",")
    texto.append(
        f"<i>Con margen aislado, un {mantenimiento}% de mantenimiento y sin "
        "comisiones ni funding: el de tu exchange puede variar un poco</i>"
    )
    return "\n".join(texto)


def formatear_plan(c: Camino, currency: str, hoy: date) -> str:
    """Respuesta de /plan."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    p = c.peticion
    meta = f"{simbolo}{_num(p.meta)}"
    if c.veces == 0:
        return f"🎉 Ya está: tu cartera vale {simbolo}{_num(c.inicio)}, más que {meta}"

    aporte = f"{simbolo}{_num(p.aporte)} {TEXTO_PLAN[p.frecuencia]}"
    anual = f"{p.anual:g}".replace(".", ",")
    if c.veces is None:
        texto = [f"🐌 Con {aporte} no llegas a {meta} ni en {MAX_AÑOS_PLAN} años"]
        if p.anual < 0:
            perdida = f"{-p.anual:g}".replace(".", ",")
            texto.append(f"Perdiendo un {perdida}% al año, se come lo que metes")
        else:
            texto.append("Mete algo más o apunta a una cifra más baja")
        return "\n".join(texto)

    fecha = c.fecha(hoy)
    texto = [
        f"🗓️ <b>Hacia {meta}</b>",
        "",
        f"Metiendo {aporte}, llegas en <b>{cuanto_plan(c.dias)}</b>, "
        f"hacia {MESES[fecha.month - 1]} de {fecha.year}",
    ]
    linea = f"Habrás metido {simbolo}{_num(c.metido)}"
    if p.anual and abs(c.intereses) >= 0.01:
        signo = "pone" if c.intereses > 0 else "quita"
        linea += f" y el {anual}% al año {signo} {simbolo}{_num(abs(c.intereses))}"
    texto.append(linea)
    if c.inicio:
        texto.append(f"Contando los {simbolo}{_num(c.inicio)} que ya tienes en cartera")
    if p.anual:
        texto.append(
            "<i>Lo del % al año es suponer mucho: la cripto no va en línea recta</i>"
        )
    return "\n".join(texto)


def formatear_retirar(a: Aguante, currency: str, hoy: date) -> str:
    """Respuesta de /retirar."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    p = a.peticion
    saca = f"{simbolo}{_num(p.saca)} {TEXTO_PLAN[p.frecuencia]}"
    tienes = f"{simbolo}{_num(a.inicio)}"
    if a.veces == 0:
        return f"🪫 Tu cartera vale {tienes}: no da ni para sacar {saca} una vez"

    texto = [f"🚰 <b>Sacando {saca}</b>", ""]
    if a.veces is None:
        texto.append(f"Tus {tienes} te duran <b>más de {MAX_AÑOS_PLAN} años</b>")
    else:
        fecha = hoy + timedelta(days=a.dias)
        texto += [
            f"Tus {tienes} te duran <b>{cuanto_plan(a.dias)}</b>, "
            f"hasta {MESES[fecha.month - 1]} de {fecha.year}",
            f"En total sacarías {simbolo}{_num(a.sacado)}",
        ]
    # Los años redondos que aún no aguanta, para que veas cuánto habría que bajar.
    años = next(
        (
            n
            for n in (5, 10, 20, 30)
            if a.veces is not None and a.veces < n * POR_AÑO[p.frecuencia]
        ),
        None,
    )
    if años:
        menos = (
            f"{simbolo}{_num(para_que_dure(p, a.inicio, años))} "
            f"{TEXTO_PLAN[p.frecuencia]}"
        )
        texto.append(f"Para que te dure {años} años, como mucho {menos}")
    pie = "Sin contar lo que se lleva Hacienda al vender"
    if p.anual:
        pie += ", y lo del % al año es suponer mucho"
    else:
        pie += " y como si el precio no se moviera"
    texto += ["", f"<i>{pie}. Para una venta suelta: /neto</i>"]
    return "\n".join(texto)


def formatear_apy(
    unidad: str,
    cantidad: float,
    apy: float,
    tramos: list[Tramo],
    precio: float | None,
    currency: str,
    de_cartera: bool = False,
) -> str:
    """Respuesta de /apy. unidad es ETH, o el nombre si no tiene símbolo conocido."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    unidad = escape(unidad)
    pct = f"{apy:g}".replace(".", ",")
    tuyos = " (lo de tu cartera)" if de_cartera else ""
    texto = [
        f"🌱 <b>{texto_cantidad(cantidad)} {unidad} al {pct}% al año</b>{tuyos}",
        "",
    ]
    for t in tramos:
        años = "1 año" if t.años == 1 else f"{t.años} años"
        linea = (
            f"En {años}: <b>{_cifras(t.cantidad)} {unidad}</b> (+{_cifras(t.ganado)})"
        )
        if precio:
            linea += f" · {simbolo}{_num(t.cantidad * precio)}"
        texto.append(linea)

    if precio:
        texto.append(
            f"\n<i>A {simbolo}{_num(precio)}, el precio de hoy. Lo que gana el "
            "staking es en cripto: si el precio baja, puedes tener más y que "
            "valga menos</i>"
        )
    return "\n".join(texto)


def _cifras(cantidad: float) -> str:
    # Con 8 decimales, 2,96048857 ETH; para hacerse una idea sobra con 6 cifras.
    return texto_cantidad(float(f"{cantidad:.6g}"))


def formatear_limite(
    lim: Limite, currency: str, hoy: date, puesto: bool = False
) -> str:
    """Respuesta de /limite. Con puesto, es que se acaba de poner."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    mes = MESES[hoy.month - 1]
    texto = ["✅ Hecho, te aviso al comprar si te pasas", ""] if puesto else []
    texto += [
        f"🧮 <b>Tu límite: {simbolo}{_num(lim.limite)} al mes</b>",
        f"En {mes} llevas {simbolo}{_num(lim.gastado)} en compras",
        _barra_progreso(min(lim.hecho, 100)),
    ]
    if lim.pasado:
        texto.append(f"⚠️ Te has pasado {simbolo}{_num(-lim.falta)}")
    else:
        texto.append(f"Te quedan {simbolo}{_num(lim.falta)} hasta fin de mes")
    texto.append("<i>/limite no lo quita</i>")
    return "\n".join(texto)


def linea_limite(lim: Limite, currency: str) -> str | None:
    """Lo que se añade a /compra si te pasas o te acercas. None si vas bien."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    if lim.pasado:
        return (
            f"⚠️ Con esta, este mes llevas <b>{simbolo}{_num(lim.gastado)}</b> en "
            f"compras: {simbolo}{_num(-lim.falta)} por encima de tu límite de "
            f"{simbolo}{_num(lim.limite)}"
        )
    if lim.cerca:
        return (
            f"🧮 Llevas {simbolo}{_num(lim.gastado)} de tus "
            f"{simbolo}{_num(lim.limite)} de este mes: te quedan "
            f"{simbolo}{_num(lim.falta)}"
        )
    return None


def linea_racha(meses: int) -> str:
    """Lo que se añade a la primera /compra del mes si llevas racha."""
    return f"🔥 Llevas <b>{meses} meses seguidos</b> comprando"


def formatear_constancia(c: Constancia, hoy: date, coin_id: str | None) -> str:
    """Respuesta de /constancia."""
    veces = dict(c.meses)
    de = f" con {_nombre(coin_id)}" if coin_id else ""
    texto = [f"🗓️ <b>Tu constancia{de}</b>", ""]
    for año in range(hoy.year, c.meses[0][0].year - 1, -1)[:AÑOS_CONSTANCIA][::-1]:
        cuadros = ""
        for mes in range(1, 13):
            n = veces.get(date(año, mes, 1))
            # Lo de antes de empezar y lo que queda de año no son fallos.
            cuadros += "▫️" if n is None else "🟩" if n else "⬜"
        texto.append(f"{año} {cuadros}")
    texto.append("")
    if c.contados:
        parte = f"{c.con / c.contados * 100:.0f}"
        texto.append(
            f"Has comprado en <b>{c.con} de {_cuantos_meses(c.contados)}</b>, "
            f"un {parte}%"
        )
    r = c.mejor
    cuando = _mes_año(r.desde)
    if r.meses > 1:
        cuando = f"de {cuando} a {_mes_año(r.hasta)}"
    texto.append(f"🏅 Tu mejor racha: <b>{_cuantos_meses(r.meses)}</b>, {cuando}")
    if c.ahora > 1:
        texto.append(f"🔥 Ahora llevas <b>{c.ahora} meses seguidos</b>")
    if not c.este:
        texto.append("Este mes aún no has comprado, así que no cuenta")
    return "\n".join(
        [
            *texto,
            "",
            "<i>Cada cuadro es un mes, de enero a diciembre. Cuenta lo "
            "apuntado con /compra, sin las recompensas</i>",
        ]
    )


def _cuantos_meses(n: int) -> str:
    return "1 mes" if n == 1 else f"{n} meses"


def _mes_año(mes: date) -> str:
    return f"{MESES[mes.month - 1]} de {mes.year}"


def formatear_meta(m: Meta, currency: str) -> str:
    """Respuesta de /meta."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [f"🏁 <b>Tu cartera hacia {simbolo}{_num(m.meta)}</b>"]
    if m.falta <= 0:
        texto.append(
            f"🎉 Ya está: vale {simbolo}{_num(m.valor)}, "
            f"{simbolo}{_num(-m.falta)} por encima"
        )
        return "\n".join(texto)

    texto.append(f"Vale {simbolo}{_num(m.valor)}")
    texto.append(f"{barra(m.hecho)}  {m.hecho:.0f}% del camino")
    texto.append(
        f"Te faltan <b>{simbolo}{_num(m.falta)}</b>: tiene que subir un "
        f"<b>{m.cambio:+.2f}%</b>"
    )
    # Desde x2 se entiende mejor así que con un +250%.
    if m.veces >= 2:
        texto.append(f"<i>O sea, multiplicarse por {_es(f'{m.veces:,.1f}')}</i>")
    return "\n".join(texto)


def pie_meta(guardada: bool) -> str:
    """Lo de debajo de /meta: si te aviso o si ya llegaste."""
    if guardada:
        return "\n\n🔔 Te aviso cuando llegue. Para quitarla: /meta no"
    return "\n\n<i>Ya la tienes, así que no te aviso. Ponte otra más alta.</i>"


def formatear_aviso_meta(cifra: float, valor: float, currency: str) -> str:
    """El aviso de que la cartera ha llegado a tu /meta."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    return (
        f"🏁 <b>¡Meta cumplida! Tu cartera llega a {simbolo}{_num(cifra)}</b>\n"
        f"Ahora vale <b>{simbolo}{_num(valor)}</b>\n"
        "<i>¿La siguiente? /meta y la cifra</i>"
    )


def formatear_meta_cripto(
    m: MetaCripto, tengo: float, precio: float | None, currency: str
) -> str:
    """Una de /meta btc 0.1. Sin precio sale igual, pero sin lo que cuesta."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    texto = [f"🏁 <b>{texto_cantidad(m.cantidad)} de {_nombre(m.coin_id)}</b>"]
    if m.llega(tengo):
        return "\n".join([*texto, f"🎉 Ya está: tienes {texto_cantidad(tengo)}"])
    falta = m.cantidad - tengo
    cuesta = (
        f", unos {simbolo}{_num(falta * precio)} a lo que vale hoy" if precio else ""
    )
    texto.append(f"Tienes {texto_cantidad(tengo)}")
    texto.append(f"{barra(m.hecho(tengo))}  {m.hecho(tengo):.0f}% del camino")
    texto.append(f"Te faltan <b>{texto_cantidad(falta)}</b>{cuesta}")
    return "\n".join(texto)


def formatear_aviso_meta_cripto(m: MetaCripto, tengo: float) -> str:
    return (
        f"🏁 <b>¡Meta cumplida! Ya tienes {texto_cantidad(m.cantidad)} de "
        f"{_nombre(m.coin_id)}</b>\n"
        f"En total, {texto_cantidad(tengo)}\n"
        f"<i>¿La siguiente? /meta {m.coin_id} y la cantidad</i>"
    )


def formatear_hubiera(
    cantidad: float,
    coin_id: str,
    antes: float,
    ahora: float,
    horas: float,
    desde: datetime | None,
    currency: str,
    ultimo: datetime | None = None,
) -> str:
    """Respuesta de /si. desde va si no hay precios de todo el tramo pedido,
    y ultimo si el precio de "ahora" es viejo."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    valor = cantidad * ahora / antes
    porcentaje = (ahora / antes - 1) * 100
    cuando = f"el {desde.astimezone():%d/%m}" if desde else _hace(horas)

    texto = (
        f"🔮 Si hubieras metido {simbolo}{_num(cantidad)} en <b>{nombre}</b> "
        f"{cuando}, hoy tendrías <b>{simbolo}{_num(valor)}</b>\n"
        f"{_flecha(porcentaje)} {porcentaje:+.2f}% "
        f"({_ganancia(valor - cantidad, simbolo)})\n"
        f"<i>Habrías comprado {texto_cantidad(cantidad / antes)} {nombre}</i>\n"
        f"<i>Entonces {simbolo}{_num(antes)} · ahora {simbolo}{_num(ahora)}</i>"
    )
    if desde:
        texto += f"\n<i>Solo tengo precios desde entonces, no de {_hace(horas)}</i>"
    if ultimo:
        fecha = ultimo.astimezone()
        texto += f"\n<i>El último precio que tengo es del {fecha:%d/%m a las %H:%M}</i>"
    return texto


def formatear_dca(
    cantidad: float,
    coin_id: str,
    cada: str,
    compras: int,
    cripto: float,
    valor: float,
    horas: float,
    desde: datetime | None,
    currency: str,
    ultimo: datetime | None = None,
    de_golpe: float | None = None,
) -> str:
    """Respuesta de /dca. desde y ultimo, como en /si."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    nombre = escape(coin_id.replace("-", " ").title())
    invertido = cantidad * compras
    porcentaje = (valor / invertido - 1) * 100
    cuando = f"desde el {desde.astimezone():%d/%m}" if desde else _hace(horas)
    veces = "1 compra" if compras == 1 else f"{compras} compras"

    texto = (
        f"🔁 Metiendo {simbolo}{_num(cantidad)} en <b>{nombre}</b> {cada} "
        f"{cuando}, hoy tendrías <b>{simbolo}{_num(valor)}</b>\n"
        f"{_flecha(porcentaje)} {porcentaje:+.2f}% "
        f"({_ganancia(valor - invertido, simbolo)})\n"
        f"<i>{veces}, {simbolo}{_num(invertido)} en total · "
        f"precio medio {simbolo}{_num(invertido / cripto)}</i>"
    )
    # Con una compra sola es lo mismo, no hay nada que comparar.
    if de_golpe and compras > 1:
        diferencia = valor - de_golpe
        texto += (
            f"\n\n📦 Todo de golpe en la primera: {simbolo}{_num(de_golpe)} "
            f"({(de_golpe / invertido - 1) * 100:+.2f}%)\n"
        )
        if abs(diferencia) < 0.01:
            texto += "Te habría dado lo mismo"
        elif diferencia > 0:
            texto += f"Mejor poco a poco, por {simbolo}{_num(diferencia)}"
        else:
            texto += f"Mejor de golpe, por {simbolo}{_num(-diferencia)}"
    if desde:
        texto += f"\n<i>Solo tengo precios desde entonces, no de {_hace(horas)}</i>"
    if ultimo:
        fecha = ultimo.astimezone()
        texto += f"\n<i>El último precio que tengo es del {fecha:%d/%m a las %H:%M}</i>"
    return texto
