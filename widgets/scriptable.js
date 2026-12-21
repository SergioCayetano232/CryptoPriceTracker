// Widget del panel de CryptoPriceTracker para Scriptable (iPhone y iPad).
//
// 1. Arranca el panel abierto a tu red: python main.py --panel --red
// 2. Copia aquí la dirección que te dice al arrancar, con tu PANEL_CLAVE.
// 3. En Scriptable, pega este script; luego añade un widget de Scriptable a la
//    pantalla de inicio (pequeño, mediano o grande) o a la de bloqueo y elige este script.
//
// Solo funciona con el móvil en la misma wifi que el ordenador del panel.

const URL = "http://192.168.1.20:8000/api.json?clave=TU_PANEL_CLAVE"

// En la pantalla de bloqueo lo ve cualquiera que coja el móvil: solo sale el %.
// Con true, también lo que vale.
const TOTAL_EN_BLOQUEO = false

// Las que caben a la derecha en el mediano.
const FILAS = 4
// Y en el grande, debajo de la línea de la semana.
const FILAS_GRANDE = 5

const SIMBOLOS = { eur: "€", usd: "$", gbp: "£" }
const VERDE = new Color("#3fd6a0")
const ROJO = new Color("#ff6b81")
const SUAVE = new Color("#9a94b4")

function dinero(valor, moneda) {
  const simbolo = SIMBOLOS[moneda] || moneda.toUpperCase() + " "
  const [entero, decimales] = Math.abs(valor).toFixed(2).split(".")
  const conPuntos = entero.replace(/\B(?=(\d{3})+(?!\d))/g, ".")
  return (valor < 0 ? "-" : "") + simbolo + conPuntos + "," + decimales
}

function pct(valor) {
  return (valor > 0 ? "+" : "") + valor.toFixed(2).replace(".", ",") + " %"
}

function hace(iso) {
  const minutos = Math.round((Date.now() - new Date(iso).getTime()) / 60000)
  if (minutos < 1) return "ahora mismo"
  if (minutos < 60) return `hace ${minutos} min`
  if (minutos < 48 * 60) return `hace ${Math.round(minutos / 60)} h`
  return `hace ${Math.round(minutos / 1440)} días`
}

function texto(widget, contenido, tamaño, color, negrita) {
  const t = widget.addText(contenido)
  t.font = negrita ? Font.boldSystemFont(tamaño) : Font.systemFont(tamaño)
  t.textColor = color
  t.minimumScaleFactor = 0.6
  t.lineLimit = 1
  return t
}

function nombreDe(c) {
  return c.id.charAt(0).toUpperCase() + c.id.slice(1).replace(/-/g, " ")
}

function movidas(d) {
  return d.criptos
    .filter((c) => c.cambio_24h !== null)
    .sort((a, b) => Math.abs(b.cambio_24h) - Math.abs(a.cambio_24h))
}

// A la derecha del mediano: lo que más pesa y cómo va hoy.
function lista(columna, d) {
  const criptos = [...d.criptos].sort((a, b) => b.valor - a.valor).slice(0, FILAS)
  criptos.forEach((c, i) => {
    if (i) columna.addSpacer(7)
    const fila = columna.addStack()
    fila.centerAlignContent()
    texto(fila, nombreDe(c), 13, Color.white(), false)
    fila.addSpacer()
    const hay = c.cambio_24h !== null
    const color = !hay ? SUAVE : c.cambio_24h >= 0 ? VERDE : ROJO
    texto(fila, hay ? pct(c.cambio_24h) : "—", 13, color, true)
  })
}

function linea(valores, color) {
  const ancho = 620
  const alto = 170
  const margen = 6
  const dibujo = new DrawContext()
  dibujo.size = new Size(ancho, alto)
  dibujo.opaque = false
  const abajo = Math.min(...valores)
  // Si no se ha movido nada, una raya recta en vez de dividir por cero.
  const alcance = Math.max(...valores) - abajo || 1
  const puntos = valores.map((v, i) => new Point(
    margen + (i / (valores.length - 1)) * (ancho - margen * 2),
    alto - margen - ((v - abajo) / alcance) * (alto - margen * 2),
  ))

  const relleno = new Path()
  relleno.move(new Point(puntos[0].x, alto))
  puntos.forEach((p) => relleno.addLine(p))
  relleno.addLine(new Point(puntos[puntos.length - 1].x, alto))
  relleno.closeSubpath()
  dibujo.addPath(relleno)
  dibujo.setFillColor(new Color(color.hex, 0.16))
  dibujo.fillPath()

  const trazo = new Path()
  trazo.move(puntos[0])
  puntos.slice(1).forEach((p) => trazo.addLine(p))
  dibujo.addPath(trazo)
  dibujo.setStrokeColor(color)
  dibujo.setLineWidth(5)
  dibujo.strokePath()
  return dibujo.getImage()
}

function dosLados(w) {
  const fila = w.addStack()
  fila.centerAlignContent()
  return fila
}

function grande(w, d) {
  const colorDe = (n) => (n === null ? SUAVE : n >= 0 ? VERDE : ROJO)
  const arriba = dosLados(w)
  texto(arriba, "Tu cartera", 12, SUAVE, true)
  arriba.addSpacer()
  const estado = d.parado ? "⚠️ el bot está parado" : hace(d.actualizado)
  texto(arriba, estado, 11, d.parado ? new Color("#ffb648") : SUAVE, false)
  w.addSpacer(4)
  const cifras = dosLados(w)
  texto(cifras, dinero(d.total, d.moneda), 26, Color.white(), true)
  cifras.addSpacer()
  if (d.cambio_24h !== null) {
    texto(cifras, pct(d.cambio_24h) + " en 24 h", 13, colorDe(d.cambio_24h), true)
  }

  // Un panel sin actualizar no manda la serie.
  const serie = d.serie || []
  if (serie.length > 1 && serie[0] > 0) {
    const semana = (serie[serie.length - 1] / serie[0] - 1) * 100
    w.addSpacer(8)
    w.addImage(linea(serie, colorDe(semana)))
    w.addSpacer(3)
    const pie = dosLados(w)
    texto(pie, "Últimos 7 días", 11, SUAVE, false)
    pie.addSpacer()
    texto(pie, pct(semana), 11, colorDe(semana), true)
  }

  w.addSpacer()
  const criptos = [...d.criptos].sort((a, b) => b.valor - a.valor).slice(0, FILAS_GRANDE)
  criptos.forEach((c, i) => {
    if (i) w.addSpacer(6)
    const fila = dosLados(w)
    texto(fila, nombreDe(c), 13, Color.white(), false)
    fila.addSpacer()
    texto(fila, dinero(c.valor, d.moneda), 13, SUAVE, false)
    // Ancho fijo, para que los importes queden en columna.
    const hoy = fila.addStack()
    hoy.size = new Size(76, 0)
    hoy.addSpacer()
    texto(hoy, c.cambio_24h === null ? "—" : pct(c.cambio_24h), 13, colorDe(c.cambio_24h), true)
  })
  return w
}

// En la de bloqueo iOS pinta de un solo color: sin fondo, ni verdes ni rojos.
function bloqueo(w, familia, d, fallo) {
  const blanco = Color.white()
  let cifra = fallo
  if (!fallo) cifra = d.cambio_24h === null ? "—" : pct(d.cambio_24h)
  const total = !fallo && TOTAL_EN_BLOQUEO ? dinero(d.total, d.moneda) : null
  const aviso = !fallo && d.parado ? "⚠️ " : ""

  if (familia === "accessoryInline") {
    // Una sola línea, encima del reloj.
    const antes = fallo ? "⚠️ " : total ? `${total} · ` : "Cartera "
    texto(w, aviso + antes + cifra, 12, blanco, false)
    return w
  }
  if (familia === "accessoryCircular") {
    w.addAccessoryWidgetBackground = true
    const arriba = texto(w, fallo || d.parado ? "⚠️" : "24 h", 10, blanco, false)
    arriba.centerAlignText()
    if (!fallo) {
      // Con un decimal, que en el círculo no cabe más.
      const corta = d.cambio_24h === null ? "—" : d.cambio_24h.toFixed(1)
      const signo = d.cambio_24h > 0 ? "+" : ""
      texto(w, signo + corta.replace(".", ","), 15, blanco, true).centerAlignText()
    }
    return w
  }
  texto(w, `${aviso}Tu cartera`, 12, blanco, false)
  texto(w, total ? `${total}  ${cifra}` : cifra, 17, blanco, true)
  const primera = fallo ? null : movidas(d)[0]
  if (primera) texto(w, `${nombreDe(primera)} ${pct(primera.cambio_24h)}`, 12, blanco, false)
  return w
}

async function montar() {
  const familia = config.widgetFamily || "small"
  const enBloqueo = familia.startsWith("accessory")
  const w = new ListWidget()
  if (!enBloqueo) {
    const fondo = new LinearGradient()
    fondo.colors = [new Color("#2a1660"), new Color("#0d0b16")]
    fondo.locations = [0, 1]
    w.backgroundGradient = fondo
  }
  // iOS decide cuándo refresca; esto es solo lo que le pedimos.
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000)

  let d
  const peticion = new Request(URL)
  peticion.timeoutInterval = 10
  try {
    const cuerpo = await peticion.loadString()
    if (peticion.response.statusCode === 403) {
      if (enBloqueo) return bloqueo(w, familia, null, "Clave mal")
      texto(w, "CryptoPriceTracker", 12, SUAVE, true)
      w.addSpacer(6)
      texto(w, "Clave mal puesta", 15, Color.white(), true)
      texto(w, "Revisa ?clave= en la URL", 11, SUAVE, false)
      return w
    }
    d = JSON.parse(cuerpo)
  } catch (e) {
    if (enBloqueo) return bloqueo(w, familia, null, "Sin panel")
    texto(w, "CryptoPriceTracker", 12, SUAVE, true)
    w.addSpacer(6)
    texto(w, "No llego al panel", 15, Color.white(), true)
    texto(w, "¿Misma wifi y --panel --red?", 11, SUAVE, false)
    return w
  }
  if (d.total === null || d.total === undefined) {
    if (enBloqueo) return bloqueo(w, familia, null, "Sin cartera")
    texto(w, "Tu cartera", 12, SUAVE, true)
    w.addSpacer(6)
    texto(w, "Sin cartera", 18, Color.white(), true)
    return w
  }

  if (enBloqueo) return bloqueo(w, familia, d, null)
  if (familia === "large") return grande(w, d)

  // En el pequeño todo va en el propio widget; en el mediano, en dos columnas.
  let donde = w
  if (familia !== "small") {
    const fila = w.addStack()
    donde = fila.addStack()
    donde.layoutVertically()
    fila.addSpacer(18)
    const derecha = fila.addStack()
    derecha.layoutVertically()
    lista(derecha, d)
  }

  texto(donde, "Tu cartera", 12, SUAVE, true)
  donde.addSpacer(4)
  texto(donde, dinero(d.total, d.moneda), 24, Color.white(), true)
  if (d.cambio_24h !== null) {
    texto(donde, pct(d.cambio_24h) + " en 24 h", 13, d.cambio_24h >= 0 ? VERDE : ROJO, true)
  }
  donde.addSpacer()
  // La que más se ha movido hoy, que es la que querrás mirar.
  const c = movidas(d)[0]
  if (c) {
    texto(donde, `${nombreDe(c)} ${pct(c.cambio_24h)}`, 11, c.cambio_24h >= 0 ? VERDE : ROJO, false)
  }
  const estado = d.parado ? "⚠️ el bot está parado" : hace(d.actualizado)
  texto(donde, estado, 10, d.parado ? new Color("#ffb648") : SUAVE, false)
  return w
}

const widget = await montar()
if (config.runsInWidget) {
  Script.setWidget(widget)
} else {
  await widget.presentSmall()
}
Script.complete()
