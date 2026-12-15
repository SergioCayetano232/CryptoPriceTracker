"""Le dice a Docker si el bot sigue guardando precios o se ha quedado colgado.

Va suelto, con python -m crypto_tracker.nucleo.vivo: cargar el bot entero cada
pocos minutos solo para esto es gastar por gastar.
"""

import sys
from datetime import datetime, timedelta, timezone

from . import database
from .config import ConfigError, load_config
from .salud import MINUTOS_PARA_AVISAR

# Uno o dos ciclos sin precios le pasan a cualquiera.
CICLOS = 3


def problema(ultimo: datetime | None, ahora: datetime, intervalo: int) -> str | None:
    """Lo que falla, o None si va bien."""
    if ultimo is None:
        return "Todavía no ha guardado ningún precio"
    # Con un CHECK_INTERVAL corto, lo mismo que espera el bot para avisarte.
    margen = max(
        timedelta(seconds=intervalo * CICLOS), timedelta(minutes=MINUTOS_PARA_AVISAR)
    )
    if ahora - ultimo > margen:
        minutos = int((ahora - ultimo).total_seconds() // 60)
        return f"Lleva {minutos} min sin guardar precios"
    return None


def main() -> int:
    try:
        config = load_config()
        ultimo = database.ultimo_guardado(config.database_path)
    except (ConfigError, database.DatabaseError) as e:
        print(e)
        return 1
    falla = problema(ultimo, datetime.now(timezone.utc), config.check_interval)
    print(falla or "Bien")
    return 1 if falla else 0


if __name__ == "__main__":
    sys.exit(main())
