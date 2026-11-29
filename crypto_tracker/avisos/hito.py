"""Aviso de la primera vez que la cartera pasa de una cifra redonda."""

import math

# 100, 200, 500, 1.000, 2.000, 5.000... Por debajo de 100 no hay nada que celebrar.
PASOS = (1, 2, 5)
DESDE = 100


def hito(valor: float) -> float | None:
    """La cifra redonda más alta que ya ha pasado. 7.300 -> 5.000."""
    if valor < DESDE:
        return None
    potencia = 10 ** math.floor(math.log10(valor))
    # round por los decimales: 1000 a veces sale como 999,999...
    return max(p * potencia for p in PASOS if round(p * potencia, 6) <= valor)


def siguiente(h: float) -> float:
    """La que viene detrás: 5.000 -> 10.000."""
    potencia = 10 ** math.floor(math.log10(h))
    paso = round(h / potencia)
    if paso == PASOS[-1]:
        return PASOS[0] * potencia * 10
    return PASOS[PASOS.index(paso) + 1] * potencia


def toca(valor: float, avisado: float | None) -> tuple[float | None, float | None]:
    """(de cuál avisar, cuál apuntar). None en lo que no toca.

    La primera vez solo se apunta: si ya tenías 7.000, no te felicito por los 5.000.
    """
    h = hito(valor)
    if avisado is None:
        # Con un 0 apuntado, al llegar a 100 ya cuenta como nuevo.
        return None, h or 0.0
    if h is not None and h > avisado:
        return h, h
    # Si baja y vuelve a subir no repite: lo que cuenta es la primera vez.
    return None, None
