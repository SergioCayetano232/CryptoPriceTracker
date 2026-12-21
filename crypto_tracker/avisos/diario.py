"""Lo que depende de la hora del dia: el resumen y las horas tranquilas."""

from datetime import date, datetime, time, timedelta

from ..nucleo.config import ConfigError, parse_hora

# Si a la hora el bot estaba apagado, lo manda al volver, pero no mas tarde
# de esto. Un "buenos dias" a las once de la noche no pinta nada.
RETRASO_MAXIMO = timedelta(hours=2)


def toca_resumen(ahora: datetime, hora: time, ultimo: date | None) -> bool:
    """True si ya es la hora y hoy todavia no se ha mandado."""
    if ultimo == ahora.date():
        return False

    programado = datetime.combine(ahora.date(), hora, tzinfo=ahora.tzinfo)
    return programado <= ahora <= programado + RETRASO_MAXIMO


# Lo que se puede quitar del resumen. Los precios no: sin ellos no queda resumen.
PARTES = {
    "cartera": "Tu cartera",
    "alertas": "Alertas cerca",
    "miedo": "Miedo y codicia",
    "cumpleaños": "Cumpleaños",
}
_OTRAS = {"cumpleanos": "cumpleaños", "alerta": "alertas", "codicia": "miedo"}


class ParteError(Exception):
    """Lo que escribiste en /resumen no se entiende."""


def leer_partes(texto: str, quitadas: frozenset[str]) -> frozenset[str] | None:
    """'sin miedo' -> las que quedan quitadas. 'partes' -> None, solo verlas."""
    orden, *nombres = texto.lower().replace(",", " ").split()
    if orden in ("partes", "elegir") and not nombres:
        return None
    if orden == "con" and nombres == ["todo"]:
        return frozenset()
    nombres = [_OTRAS.get(n, n) for n in nombres if n != "y"]
    if orden not in ("sin", "con") or not nombres or set(nombres) - set(PARTES):
        raise ParteError(
            "Escríbelo así: /resumen sin miedo o /resumen con miedo. "
            f"Puedes quitar {', '.join(PARTES)}."
        )
    return quitadas | set(nombres) if orden == "sin" else quitadas - set(nombres)


# Lo que vale en /horario para quedarse sin resumen.
SIN_RESUMEN = {"no", "nunca", "off", "quitar"}


def leer_hora(texto: str) -> time | None:
    """Lo que le pides a /horario: '8:30' -> 08:30, 'no' -> None, sin resumen."""
    texto = texto.strip().lower().removeprefix("a las ").strip()
    if texto in SIN_RESUMEN:
        return None
    try:
        hora = parse_hora(texto)
    except ConfigError:
        hora = None
    if hora is None:
        raise ConfigError(
            f"No entiendo '{texto}'. Por ejemplo: /horario 8:30, "
            "o /horario no para quitarlo"
        )
    return hora


def leer_dormir(texto: str) -> tuple[time, time] | None:
    """Lo de /dormir: '23-8', '23:30 7' o 'de 23 a 8'. 'no' es que suenen siempre."""
    texto = texto.strip().lower()
    if texto in SIN_RESUMEN:
        return None
    partes = texto.removeprefix("de ").replace(" a ", " ").replace("-", " ").split()
    error = ConfigError(
        f"No entiendo '{texto}'. Por ejemplo: /dormir 23-8, /dormir 23:30 7:00 "
        "o /dormir no para que suenen siempre"
    )
    if len(partes) != 2:
        raise error
    try:
        inicio, fin = parse_hora(partes[0]), parse_hora(partes[1])
    except ConfigError:
        raise error from None
    if inicio == fin:
        raise ConfigError("Empieza y acaba a la misma hora. Por ejemplo: /dormir 23-8")
    return inicio, fin


# Lo que va delante para cambiar solo sábados y domingos.
FINDES = ("findes", "finde", "fines")
# Y detrás, para volver a tener el mismo horario todos los días.
IGUAL = ("igual", "quitar")


def separar_finde(texto: str) -> tuple[bool, str]:
    """'findes 0-11' -> (True, '0-11')."""
    partes = texto.split(maxsplit=1)
    if partes and partes[0].lower() in FINDES:
        return True, partes[1] if len(partes) > 1 else ""
    return False, texto


def duerme(
    ahora: datetime,
    normal: tuple[time, time] | None,
    finde: tuple[time, time] | None,
) -> bool:
    """Si a esa hora los avisos van sin sonar, con otro horario para los findes.

    Cuenta el día en que te levantas: la noche del viernes ya es de finde y la del
    domingo no, que el lunes toca madrugar."""

    def del_dia(dia: date) -> tuple[time, time] | None:
        return finde if dia.weekday() >= 5 else normal

    hoy, manana = del_dia(ahora.date()), del_dia(ahora.date() + timedelta(days=1))
    hora = ahora.time()
    if hoy and hora < hoy[1] and (hoy[0] > hoy[1] or hora >= hoy[0]):
        return True
    # De 23 a 8: lo que va antes de las doce es ya de la noche de mañana.
    return bool(manana and manana[0] > manana[1] and hora >= manana[0])
