from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.inversion import volver
from crypto_tracker.inversion.cartera import Valor
from crypto_tracker.mensajes.planes import formatear_volver

AHORA = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)


def _serie(*precios):
    return [
        (AHORA - timedelta(days=len(precios) - i), p) for i, p in enumerate(precios)
    ]


def test_cada_una_a_lo_suyo():
    valores = [
        Valor("bitcoin", 600.0, None, 0.01),
        Valor("tether", 400.0, None, 400.0),
        Valor("pepe", 10.0, None, 10.0),
    ]

    v = volver.calcular(valores, {"bitcoin": _serie(50000, 90000, 70000)}, AHORA)

    assert v.ahora == 1010
    assert v.arriba == pytest.approx(1310) and v.abajo == pytest.approx(910)
    assert v.quietas == ["tether"] and v.sin_precios == ["pepe"]
    texto = formatear_volver(v, 2160, "eur")
    assert "Tether: se queda como está" in texto
    assert "Sin precios guardados, no la muevo: Pepe" in texto


def test_en_maximos_el_suyo_es_el_de_ahora():
    v = volver.calcular(
        [Valor("solana", 200.0, None, 1)], {"solana": _serie(90)}, AHORA
    )

    assert v.filas[0].maximo.cuando == AHORA
    assert v.arriba == v.ahora


def test_solo_con_estables_no_hay_nada():
    assert volver.calcular([Valor("dai", 50.0, None, 50)], {}, AHORA) is None
