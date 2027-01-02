import pytest

from crypto_tracker.inversion import municion
from crypto_tracker.inversion.cartera import Valor


def test_junta_las_estables_y_reparte_las_caidas():
    valores = [
        Valor("dai", 100.0, None, 100.0),
        Valor("tether", 300.0, 290.0, 300.0),
        Valor("solana", 600.0, 500.0, 6.0),
    ]

    m = municion.calcular(valores, "solana", 100.0)

    assert (m.total, m.porcentaje) == (400, 40)
    assert [v.coin_id for v in m.estables] == ["tether", "dai"]
    assert [d.precio for d in m.disparos] == pytest.approx([100, 90, 80, 70])
    assert m.disparos[2].compras == pytest.approx(5)
    assert m.disparos[2].medio == pytest.approx(900 / 11)


def test_sin_saber_lo_que_costo_no_hay_medio():
    valores = [Valor("dai", 100.0, None, 100.0), Valor("solana", 600.0, None, 6.0)]

    m = municion.calcular(valores, "solana", 100.0)

    assert m.medio is None
    assert all(d.medio is None for d in m.disparos)


def test_sin_estables_no_hay_nada():
    assert municion.calcular([Valor("solana", 600.0, None, 6.0)], "solana", 100) is None
