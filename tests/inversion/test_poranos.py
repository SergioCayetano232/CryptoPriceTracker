from datetime import datetime

from crypto_tracker.inversion import poranos
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.nucleo.config import Posicion

TENIA = Posicion("bitcoin", 1.0, 1000.0)


def _mov(año, tipo="compra", coste=100.0, antes=None, cantidad=0.5):
    cuando = datetime(año, 6, 1, 12).astimezone()
    return Movimiento(1, "bitcoin", tipo, cantidad, coste, antes, cuando)


def test_cada_año_lo_suyo():
    r = poranos.calcular(
        [
            _mov(2025),
            _mov(2025, coste=50),
            _mov(2026, "venta", 700, TENIA),
            _mov(2026, "recompensa", 20),
        ]
    )

    nuevo, viejo = r.años
    assert (nuevo.año, nuevo.metido, nuevo.sacado, nuevo.ganado) == (2026, 0, 700, 200)
    assert (nuevo.recibido, nuevo.ventas) == (20, 1)
    assert (viejo.año, viejo.metido, viejo.ganado, viejo.compras) == (
        2025,
        150,
        None,
        2,
    )
    assert (r.metido, r.sacado, r.ganado) == (150, 700, 200)


def test_lo_que_no_se_sabe_se_cuenta_aparte():
    r = poranos.calcular(
        [_mov(2026), _mov(2026, coste=None), _mov(2026, "venta", 700, None)]
    )

    assert (r.sin_importe, r.sin_coste) == (1, 1)
    assert (r.años[0].sacado, r.ganado) == (700, None)


def test_los_traspasos_no_cuentan_ni_las_recompensas_sin_valor():
    assert poranos.calcular([_mov(2026, "traspaso", None)]) is None
    r = poranos.calcular([_mov(2026), _mov(2026, "recompensa", None)])
    assert r.sin_importe == 0
    assert poranos.calcular([]) is None


def test_vender_perdiendo_y_ganando_lo_mismo():
    lista = [_mov(2026, "venta", 300, TENIA), _mov(2026, "venta", 700, TENIA)]
    assert poranos.calcular(lista).años[0].ganado == 0
