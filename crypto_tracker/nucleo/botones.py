"""Los botones que van debajo de cada aviso."""

from datetime import datetime

from ..avisos import voto
from ..avisos.alerts import ALTO, SIMBOLOS, Alert, _num
from ..avisos.puntuales import CARTERA, Puntual
from ..indicadores.tendencias import Tendencia
from ..informes.mes import MESES
from ..inversion.emocion import EMOCIONES
from ..inversion.gratis import Gratis
from .atajos import Atajo
from .comandos import MAX_DATOS

# Con mas filas el aviso se queda en segundo plano detras de tanto boton.
MAX_CRIPTOS = 3

CALLAR = ("🔕 Callar 1 h", "/mute 1h")

# Cuando salta una /alerta, la siguiente se ofrece un 5 % mas alla.
OTRA = 5

VOLVER = ("🔔 Volver a avisar", "/unmute")

# Lo que mas se usa: un rato, una tarde y hasta que te levantas.
TIEMPOS = [
    ("1 h", "/mute 1h"),
    ("4 h", "/mute 4h"),
    ("🌙 Hasta las 8:00", "/mute hasta 8:00"),
]

# En el movil, con mas de dos por fila los nombres se cortan.
POR_FILA = 2

# Además de los 🔄, estos enseñan lo mismo de otra forma: con un mensaje por
# toque el chat se llenaba de listas casi iguales.
EN_SU_SITIO = (
    "/top",
    "/avisos ",
    "/calendario ",
    "/movimientos ",
    "/resumen con ",
    "/resumen sin ",
)

# Con mas, el mensaje se convierte en un muro de botones. El resto, con /quitar.
MAX_ALERTAS = 10


def para_avisos(
    avisos: list[Alert], currency: str, ahora: datetime | None = None
) -> list[list[tuple[str, str]]]:
    """Filas de (texto, comando). Pulsar un boton es como escribir el comando.

    Con ahora, la hora del aviso, lleva también los 👍 y 👎 para /ruido.
    """
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    # Si una cripto sale dos veces (nivel y brusco), la primera manda.
    primeros, vistas = [], set()
    for a in avisos:
        if a.coin_id not in vistas:
            vistas.add(a.coin_id)
            primeros.append(a)
    solo_una = len(primeros) == 1

    filas = []
    for a in primeros[:MAX_CRIPTOS]:
        nombre = a.coin_id.replace("-", " ").title()
        # Con coma: puntuales.numero leeria "1.234" como 1234.
        precio = repr(a.threshold).replace(".", ",")
        grafica = "/cartera" if a.coin_id == CARTERA else f"/historico {a.coin_id}"
        fila = [
            ("📈 Gráfica" if solo_una else f"📈 {nombre}", grafica),
            (
                f"🎯 Si vuelve a {simbolo}{_num(a.threshold)}",
                f"/alerta {a.coin_id} {precio}",
            ),
        ]
        filas.append([b for b in fila if _cabe(b)])
        if a.puntual:
            filas.append([b for b in [_otra(a, nombre, solo_una)] if _cabe(b)])

    if ahora is not None and solo_una and _se_vota(primeros[0]):
        coin_id = primeros[0].coin_id
        votar = [
            ("👍 Me sirve", voto.datos(coin_id, True, ahora)),
            ("👎 Sobraba", voto.datos(coin_id, False, ahora)),
        ]
        if all(_cabe(b) for b in votar):
            filas.append(votar)
    # La cartera no: su botón de arriba ya la enseña como esté en ese momento.
    ids = [a.coin_id for a in primeros[:MAX_CRIPTOS] if a.coin_id != CARTERA]
    filas.append([*para_luego(ids), CALLAR])
    return [f for f in filas if f]


def para_luego(ids: list[str], texto: str = "⏰ En 1 h") -> list[tuple[str, str]]:
    """El de «ahora no puedo mirarlo». Vacío si no hay ninguna o no caben."""
    boton = (texto, f"/luego {' '.join(ids)} 1h")
    return [boton] if ids and _cabe(boton) else []


def otra_vez_luego(ids: list[str]) -> list[list[tuple[str, str]]]:
    """Debajo de lo que se repite: las gráficas, y dejarlo para luego otra vez."""
    graficas = [
        (f"📈 {c.replace('-', ' ').title()}", f"/historico {c}")
        for c in ids[:MAX_CRIPTOS]
    ]
    graficas = [b for b in graficas if _cabe(b)]
    filas = [graficas[i : i + POR_FILA] for i in range(0, len(graficas), POR_FILA)]
    filas.append(para_luego(ids, "⏰ Otra vez en 1 h"))
    return [f for f in filas if f]


def elegir(ordenes: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """Un botón por cripto con lo que hace, para cuando no sé de cuál hablas."""
    suyos = [(c.replace("-", " ").title(), orden) for c, orden in ordenes]
    suyos = [b for b in suyos if _cabe(b)][:MAX_ALERTAS]
    return [suyos[i : i + POR_FILA] for i in range(0, len(suyos), POR_FILA)]


def partes_resumen(
    partes: dict[str, str], quitadas: frozenset[str]
) -> list[list[tuple[str, str]]]:
    """Un interruptor por parte: al pulsarlo hace lo contrario de como está."""
    suyos = [
        (f"⬜ {nombre}", f"/resumen con {clave}")
        if clave in quitadas
        else (f"✅ {nombre}", f"/resumen sin {clave}")
        for clave, nombre in partes.items()
    ]
    return [suyos[i : i + POR_FILA] for i in range(0, len(suyos), POR_FILA)]


def para_interruptores(
    avisos: dict[str, tuple[str, bool]],
) -> list[list[tuple[str, str]]]:
    """avisos es {clave: (nombre, si está encendido)}. Pulsarlo lo cambia."""
    suyos = [
        (
            f"{'✅' if puesto else '⬜'} {nombre}",
            f"/avisos {clave} {'no' if puesto else 'si'}",
        )
        for clave, (nombre, puesto) in avisos.items()
    ]
    return [suyos[i : i + POR_FILA] for i in range(0, len(suyos), POR_FILA)]


def para_top(tramo: str) -> list[list[tuple[str, str]]]:
    """Los otros tramos, y el de ahora para actualizar."""
    nombres = {"1h": "1 h", "24h": "Hoy", "7d": "7 días", "30d": "30 días"}
    otros = [(n, f"/top {t}") for t, n in nombres.items() if t != tramo]
    orden = "/top" if tramo == "24h" else f"/top {tramo}"
    return [otros, *actualizar(orden)]


def para_atajos(lista: list[Atajo]) -> list[list[tuple[str, str]]]:
    suyos = [(f"⚡ {a.nombre}", f"/{a.nombre}") for a in lista]
    return [suyos[i : i + POR_FILA] for i in range(0, len(suyos), POR_FILA)]


def _se_vota(a: Alert) -> bool:
    # Solo los de /vigilar, que son los que /ruido sabe afinar. Una /alerta la
    # pediste tú tal cual, y con varias criptos no se sabría a cuál va el voto.
    return (
        not a.puntual
        and a.minutos is None
        and a.extremo_dias is None
        and a.coin_id != CARTERA
    )


def _otra(a: Alert, nombre: str, solo_una: bool) -> tuple[str, str]:
    """Otra /alerta un poco mas alla, en la misma direccion en que ha saltado."""
    signo = "+" if a.estado == ALTO else "-"
    texto = f"🔁 Otra a {signo}{OTRA}%" if solo_una else f"🔁 {nombre} {signo}{OTRA}%"
    return texto, f"/alerta {a.coin_id} {signo}{OTRA}%"


def _cabe(boton: tuple[str, str]) -> bool:
    return len(boton[1].encode()) <= MAX_DATOS


def actualizar(comando: str) -> list[list[tuple[str, str]]]:
    """Un solo boton que repite el comando, para ver los precios de ahora."""
    return [[("🔄 Actualizar", comando)]]


def cambia_el_mensaje(mensaje: dict, datos: str) -> bool:
    """Si al pulsar ese botón se cambia el mensaje donde está, en vez de mandar otro."""
    if datos.startswith(EN_SU_SITIO):
        return True
    filas = (mensaje.get("reply_markup") or {}).get("inline_keyboard") or []
    return any(
        b.get("callback_data") == datos and b.get("text", "").startswith("🔄")
        for fila in filas
        for b in fila
    )


def para_aleatoria(coin_id: str) -> list[list[tuple[str, str]]]:
    fila = [("🎲 Otra", "/aleatoria")]
    if len(f"/precio {coin_id}".encode()) <= MAX_DATOS:
        fila.append(("📈 Su precio", f"/precio {coin_id}"))
    return [fila]


def para_tendencias(lista: list[Tendencia]) -> list[list[tuple[str, str]]]:
    """Un boton por cripto: /alerta a secas dice el precio y pone un ejemplo."""
    botones = [
        (f"🎯 {t.simbolo or t.nombre}", f"/alerta {t.coin_id}")
        for t in lista
        if len(f"/alerta {t.coin_id}".encode()) <= MAX_DATOS
    ]
    return [botones[i : i + POR_FILA] for i in range(0, len(botones), POR_FILA)]


def para_vigilar(coin_ids: list[str]) -> list[list[tuple[str, str]]]:
    """Un ✖ por cripto para /vigilar, que es como escribir /dejar."""
    # Con una sola no: /dejar no deja quitar la ultima y el boton no haria nada.
    if len(coin_ids) < 2:
        return []
    botones = [
        (f"✖ {c.replace('-', ' ').title()}", f"/dejar {c}")
        for c in coin_ids[:MAX_ALERTAS]
    ]
    botones = [b for b in botones if _cabe(b)]
    return [botones[i : i + POR_FILA] for i in range(0, len(botones), POR_FILA)]


def para_atr(
    coin_id: str, stops: list[float], currency: str
) -> list[list[tuple[str, str]]]:
    """Un botón por stop de /atr, que pone la /alerta a ese precio."""
    simbolo = SIMBOLOS.get(currency.lower(), currency.upper() + " ")
    botones = [
        (
            f"🔔 Avisar a {simbolo}{_num(precio)}",
            f"/alerta {coin_id} {repr(precio).replace('.', ',')}",
        )
        for precio in stops
    ]
    botones = [b for b in botones if _cabe(b)]
    return [botones[i : i + POR_FILA] for i in range(0, len(botones), POR_FILA)]


def para_precio(coin_id: str, grafica: bool = False) -> list[list[tuple[str, str]]]:
    """Una /alerta un 5 % arriba o abajo de lo que vale ahora, sin escribirla."""
    fila = [
        (f"🔔 Si sube un {OTRA}%", f"/alerta {coin_id} +{OTRA}%"),
        (f"🔔 Si baja un {OTRA}%", f"/alerta {coin_id} -{OTRA}%"),
    ]
    # Con un id larguísimo no caben: mejor sin botones que con uno a medias.
    filas = [fila] if all(_cabe(b) for b in fila) else []
    # Sin precios guardados /historico no tendria nada que dibujar.
    boton = ("📈 Gráfica", f"/historico {coin_id}")
    if grafica and _cabe(boton):
        filas.append([boton])
    return filas


def para_alertas(alertas: list[Puntual]) -> list[list[tuple[str, str]]]:
    """Cada alerta con su 🗑 y su ⏸, y al final actualizar y quitarlas todas."""
    filas = []
    for a in alertas[:MAX_ALERTAS]:
        nombre = "Cartera" if a.coin_id == CARTERA else a.coin_id.replace("-", " ")
        pausa = (
            (f"▶️ Reanudar {a.id}", f"/reanudar {a.id}")
            if a.pausada
            else (f"⏸ Pausar {a.id}", f"/pausar {a.id}")
        )
        filas.append([(f"🗑 {a.id} {nombre.title()}", f"/quitar {a.id}"), pausa])

    ultima = actualizar("/alertas")[0]
    if len(alertas) > 1:
        ultima.append(("🗑 Quitar todas", "/quitar todas"))
    filas.append(ultima)
    return filas


def para_caducar(alertas: list[Puntual]) -> list[list[tuple[str, str]]]:
    """Una semana más a la que va a caducar, sin buscar su número."""
    if len(alertas) == 1:
        return [[("⌛ 7 días más", f"/alargar {alertas[0].id} 7d")]]
    botones = []
    for a in alertas[:MAX_ALERTAS]:
        nombre = "Cartera" if a.coin_id == CARTERA else a.coin_id.replace("-", " ")
        botones.append((f"⌛ {a.id} {nombre.title()} +7 días", f"/alargar {a.id} 7d"))
    return [botones[i : i + POR_FILA] for i in range(0, len(botones), POR_FILA)]


def para_mute(ya_callado: bool = False) -> list[list[tuple[str, str]]]:
    """Cuanto tiempo callar; si ya lo estaba, primero el boton para deshacerlo."""
    filas = [TIEMPOS[i : i + POR_FILA] for i in range(0, len(TIEMPOS), POR_FILA)]
    return [[VOLVER], *filas] if ya_callado else filas


def deshacer_mute() -> list[list[tuple[str, str]]]:
    return [[VOLVER]]


def para_calendario(
    coin_id: str,
    año: int,
    mes: int | None,
    antes: tuple[int, int | None] | None,
    despues: tuple[int, int | None] | None,
) -> list[list[tuple[str, str]]]:
    """El mes o el año de al lado, y pasar de ver el mes a ver el año."""

    def boton(cual: tuple[int, int | None], texto: str) -> tuple[str, str]:
        a, m = cual
        nombre = f"{MESES[m - 1]} {a}" if m else str(a)
        corto = MESES[m - 1].capitalize() if m else str(a)
        return texto.format(corto), f"/calendario {coin_id} {nombre}"

    fila = []
    if antes:
        fila.append(boton(antes, "⬅️ {}"))
    if despues:
        fila.append(boton(despues, "{} ➡️"))
    filas = [fila, [boton((año, None), "🗓 Todo {}")] if mes else []]
    return [f for f in filas if f and all(_cabe(b) for b in f)]


def paginas(comando: str, cual: int, hay: int) -> list[list[tuple[str, str]]]:
    """Las flechas de una lista larga, con lo más nuevo en la primera."""
    fila = []
    if cual > 1:
        fila.append(("⬅️ Más nuevas", f"{comando} p{cual - 1}"))
    if cual < hay:
        fila.append(("Más antiguas ➡️", f"{comando} p{cual + 1}"))
    return [fila] if fila and all(_cabe(b) for b in fila) else []


def deshacer_movimiento(
    movimiento_id: int, texto: str = "↩️ Deshacer"
) -> list[list[tuple[str, str]]]:
    # Con el numero: si luego apuntas otra, este boton ya no deshace la nueva.
    return [[(texto, f"/deshacer {movimiento_id}")]]


def para_borrar(movimiento_id: int) -> list[list[tuple[str, str]]]:
    return [
        [
            ("🗑️ Sí, fuera", f"/borrar {movimiento_id} si"),
            ("❌ Déjalo", f"/borrar {movimiento_id} no"),
        ]
    ]


def deshacer_quitar(primera: int) -> list[list[tuple[str, str]]]:
    # Con la primera: el botón de un /quitar viejo no recupera las del último.
    return [[("↩️ Deshacer", f"/quitar deshacer {primera}")]]


def para_pienso(comando: str, coin_id: str) -> list[list[tuple[str, str]]]:
    """Apuntar la compra al precio de ahora, o dejarlo estar."""
    filas = [
        [("✅ La he comprado", comando)],
        [("❌ Al final no", f"/pienso {coin_id} no")],
    ]
    return [f for f in filas if all(_cabe(b) for b in f)]


def para_renta(año: int) -> list[list[tuple[str, str]]]:
    return [
        [
            ("📄 Informe en PDF", f"/informe {año}"),
            ("📊 Ventas en CSV", f"/impuestos {año} csv"),
        ]
    ]


def tarjeta_anual(año: int) -> list[list[tuple[str, str]]]:
    return [[("🖼️ En imagen para enseñar", f"/anual {año} tarjeta")]]


def para_gratis(g: Gratis) -> list[list[tuple[str, str]]]:
    """Si ya llega, mirar esa venta; si no, que le avise al llegar."""
    if g.ya:
        return []
    if g.llega:
        cantidad = f"{g.con_hacienda or g.vender:.8f}".rstrip("0").rstrip(".")
        boton = (
            "🤔 ¿Y si la vendo?",
            f"/sivendo {g.coin_id} {cantidad.replace('.', ',')}",
        )
    else:
        # Seis cifras de las que cuentan: con todas no cabría en el botón.
        precio = f"{float(f'{g.objetivo:.6g}'):.10f}".rstrip("0").rstrip(".")
        boton = (
            "🎯 Avísame al llegar",
            f"/alerta {g.coin_id} {precio.replace('.', ',')}",
        )
    return [[boton]] if _cabe(boton) else []


def para_tesis(numero: int) -> list[list[tuple[str, str]]]:
    return [
        [("✅ Se cumplió", f"/tesis si {numero}"), ("❌ No", f"/tesis no {numero}")]
    ]


def emociones(movimiento_id: int) -> list[list[tuple[str, str]]]:
    """Con qué ánimo la has hecho: un toque y queda apuntado para /emociones."""
    botones = [
        (f"{icono} {nombre}", f"/emocion {movimiento_id} {clave}")
        for clave, (icono, nombre) in EMOCIONES.items()
    ]
    # De tres en tres: con los cinco en una fila no se leen en el móvil.
    return [botones[:3], botones[3:]]


def para_recordatorio(comando: str, coin_id: str) -> list[list[tuple[str, str]]]:
    """Apuntar la compra con lo que sale al precio del aviso, o dejar de recordarla."""
    # Si el precio al final es otro, se deshace y se escribe a mano.
    filas = [
        [("✅ Ya la he hecho", comando)],
        [("🔕 No recordar más", f"/recordar {coin_id} no")],
    ]
    return [f for f in filas if all(_cabe(b) for b in f)]
