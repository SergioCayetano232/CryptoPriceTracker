"""/ajustes: lo que tienes puesto en el .env, sin tener que entrar a mirarlo."""

from datetime import timedelta

from .config import Config
from .latido import servicio
from .salud import _cada, _duracion


def lineas_avisos(config: Config) -> list[str]:
    """Lo que se enciende y se apaga con /avisos."""
    texto = []
    if config.brusco_porcentaje:
        tramo = _duracion(timedelta(minutes=config.brusco_minutos))
        pct = f"{config.brusco_porcentaje:g}".replace(".", ",")
        texto.append(f"⚡ Aviso si se mueve un {pct}% en {tramo}")
    else:
        texto.append("⚡ Sin aviso de movimientos bruscos")

    if config.extremos_dias:
        texto.append(f"📈 Aviso de máximos y mínimos de {config.extremos_dias} días")
    else:
        texto.append("📈 Sin aviso de máximos y mínimos")

    if config.caida_cartera:
        pct = f"{config.caida_cartera:g}".replace(".", ",")
        texto.append(f"📉 Aviso si la cartera cae un {pct}% desde su récord")
    else:
        texto.append("📉 Sin aviso de caída de la cartera")

    if config.concentracion:
        pct = f"{config.concentracion:g}".replace(".", ",")
        texto.append(f"⚖️ Aviso si una cripto pasa del {pct}% de la cartera")
    else:
        texto.append("⚖️ Sin aviso de concentración")

    if config.aviso_rsi:
        texto.append("🔥 Aviso al entrar en sobrecompra o sobreventa")
    else:
        texto.append("🔥 Sin aviso de RSI")

    if config.aviso_cruce:
        texto.append("🌟 Aviso de cruz dorada y de la muerte")
    else:
        texto.append("🌟 Sin aviso de cruce de medias")

    if config.aviso_volumen:
        texto.append("📢 Aviso si el volumen pasa del triple de lo normal")
    else:
        texto.append("📢 Sin aviso de volumen")

    if config.aviso_calma:
        texto.append("🤫 Aviso si una se queda mucho más quieta de lo normal")
    else:
        texto.append("🤫 Sin aviso de calma")

    return texto


def lineas(config: Config) -> list[str]:
    """config tiene que venir ya con lo cambiado por Telegram, o el resumen miente."""
    texto = [
        f"💱 Precios en {config.vs_currency.upper()}",
        f"⏱️ Consulto cada {_cada(config.check_interval)}",
    ]

    if config.history_days:
        texto.append(f"💾 Guardo {config.history_days} días de precios")
    else:
        texto.append("💾 Guardo todos los precios, no borro nada")

    if config.resumen_diario:
        texto.append(f"📰 Resumen cada día a las {config.resumen_diario:%H:%M}")
    else:
        texto.append("📰 Sin resumen diario")

    texto += lineas_avisos(config)

    if config.copia_semanal:
        texto.append("📦 Copia de seguridad cada semana")
    else:
        texto.append("📦 Sin copia semanal")

    if config.horas_tranquilas:
        inicio, fin = config.horas_tranquilas
        texto.append(f"🌙 Sin sonar de {inicio:%H:%M} a {fin:%H:%M}")
    else:
        texto.append("🌙 Los avisos suenan siempre")
    if config.finde_aparte and config.horas_finde:
        inicio, fin = config.horas_finde
        texto.append(f"🛌 Los findes, sin sonar de {inicio:%H:%M} a {fin:%H:%M}")
    elif config.finde_aparte:
        texto.append("🛌 Los findes suenan siempre")

    if config.latido_url and not config.invitado:
        texto.append(f"💓 Latido a {servicio(config.latido_url)} en cada consulta")
    elif not config.invitado:
        texto.append("💓 Sin latido a un servicio de fuera")

    return texto


def mensaje(config: Config) -> str:
    return "\n".join(
        [
            "⚙️ <b>Tus ajustes</b>",
            "",
            *lineas(config),
            "",
            "<i>Se cambian en el .env. Los avisos, también con /avisos, "
            "y el resumen, con /horario</i>",
        ]
    )


def mensaje_avisos(config: Config) -> str:
    fiscal = "Aviso" if config.aviso_721 else "Sin aviso"
    return "\n".join(
        [
            "🔔 <b>Qué avisos quieres</b>",
            "",
            *lineas_avisos(config),
            f"🧾 {fiscal} si toca presentar el modelo 721",
            "",
            "<i>Tócalos para encenderlos o apagarlos. Los precios que vigilas "
            "van aparte, en /vigilar</i>",
        ]
    )
