"""/exportar: los precios guardados de una cripto, o tus movimientos, en un CSV."""

import csv
from datetime import date, datetime, timedelta, timezone
from io import StringIO

from ..inversion.ganancias import de_venta
from ..inversion.movimientos import Movimiento
from ..nucleo.periodo import PeriodoError, leer
from ..nucleo.simbolos import a_id
from .panel import Fecha

POR_DEFECTO = 30 * 24

EJEMPLO = "/exportar bitcoin 30d"
EJEMPLO_MOVIMIENTOS = "/exportar movimientos"


def pide_movimientos(argumento: str) -> bool:
    partes = argumento.lower().split()
    if not partes or partes[0] != "movimientos":
        return False
    if len(partes) > 1:
        raise PeriodoError(f"Escríbelo así: {EJEMPLO_MOVIMIENTOS}")
    return True


def movimientos_a_csv(lista: list[Movimiento], currency: str) -> bytes:
    """Del más antiguo al más nuevo, con el mismo formato que el de precios."""
    moneda = currency.lower()
    salida = StringIO()
    # A mano no: una nota con ; o con un salto de línea descolocaría las columnas.
    fichero = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    fichero.writerow(
        [
            "fecha",
            "tipo",
            "cripto",
            "cantidad",
            f"importe_{moneda}",
            f"precio_unidad_{moneda}",
            f"ganancia_{moneda}",
            "nota",
            "numero",
        ]
    )
    for m in sorted(lista, key=lambda m: m.id):
        ganancia = de_venta(m.antes, m.cantidad, m.coste) if m.tipo == "venta" else None
        fichero.writerow(
            [
                m.cuando.astimezone().strftime("%Y-%m-%d %H:%M"),
                m.tipo,
                m.coin_id,
                _numero(m.cantidad),
                _opcional(m.coste),
                _opcional(None if m.coste is None else m.coste / m.cantidad),
                _opcional(ganancia),
                _nota(m.nota),
                m.id,
            ]
        )
    return salida.getvalue().encode("utf-8-sig")


def nombre_movimientos(hoy: date) -> str:
    return f"movimientos-{hoy.isoformat()}.csv"


def _opcional(valor: float | None) -> str:
    return "" if valor is None else _numero(valor)


def _nota(nota: str | None) -> str:
    if not nota:
        return ""
    # Una nota como "-10% y vendo" Excel la tomaría por una fórmula.
    return f"'{nota}" if nota[0] in "=+-@" else nota


def interpretar(argumento: str) -> tuple[str, float]:
    """'bitcoin 7d' -> ('bitcoin', 168). Sin tramo, 30 dias."""
    partes = argumento.split()
    if len(partes) not in (1, 2):
        raise PeriodoError(f"Escríbelo así: {EJEMPLO}")

    horas = leer(partes[1]) if len(partes) == 2 else POR_DEFECTO
    return a_id(partes[0]), horas


def a_csv(serie: list[tuple[datetime, float]], currency: str) -> bytes:
    """Con punto y coma, coma decimal y BOM: lo que abre bien un Excel en español."""
    lineas = [f"fecha;precio_{currency.lower()}"]
    for cuando, precio in serie:
        # A la hora de aqui: en UTC las fechas no cuadran con las del exchange.
        fecha = cuando.astimezone().strftime("%Y-%m-%d %H:%M")
        lineas.append(f"{fecha};{_numero(precio)}")
    return ("\r\n".join(lineas) + "\r\n").encode("utf-8-sig")


def nombre_archivo(coin_id: str, horas: float, hoy: date) -> str:
    """bitcoin-30d-2026-10-03.csv"""
    tramo = f"{horas // 24:g}d" if horas % 24 == 0 else f"{horas:g}h"
    return f"{coin_id}-{tramo}-{hoy.isoformat()}.csv"


def _numero(precio: float) -> str:
    # Sin notacion cientifica: 1.2e-05 (lo que vale un SHIB) Excel no lo lee.
    return f"{precio:.10f}".rstrip("0").rstrip(".").replace(".", ",")


def nombre_fechas() -> str:
    return "fechas-cripto.ics"


def fechas_a_ics(fechas: list[Fecha], ahora: datetime) -> bytes:
    """Las próximas fechas del panel, para el calendario del móvil o del ordenador."""
    sello = f"{ahora.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"
    lineas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CryptoPriceTracker//ES",
        "X-WR-CALNAME:Cripto",
    ]
    for f in fechas:
        if not f.clave:
            continue
        lineas += [
            "BEGIN:VEVENT",
            f"UID:{f.clave}@cryptopricetracker",
            f"DTSTAMP:{sello}",
            f"DTSTART;VALUE=DATE:{f.dia:%Y%m%d}",
            # Todo el día: el final es el día siguiente, que no cuenta.
            f"DTEND;VALUE=DATE:{f.dia + timedelta(days=1):%Y%m%d}",
            *(["RRULE:FREQ=WEEKLY"] if f.semanal else []),
            f"SUMMARY:{f.emoji} {_texto_ics(f.que)}",
            # Que no te salga como ocupado.
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ]
    lineas.append("END:VCALENDAR")
    return "".join(_partir(linea) + "\r\n" for linea in lineas).encode()


def _texto_ics(texto: str) -> str:
    for malo in ("\\", ";", ","):
        texto = texto.replace(malo, "\\" + malo)
    return texto


def _partir(linea: str) -> str:
    """Más de 75 bytes no vale: se sigue en la de abajo, con un espacio delante."""
    trozos, trozo = [], ""
    for letra in linea:
        if len((trozo + letra).encode()) > 74:
            trozos.append(trozo)
            trozo = ""
        trozo += letra
    return "\r\n ".join([*trozos, trozo])
