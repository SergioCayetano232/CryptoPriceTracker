from datetime import date, datetime, timedelta, timezone

import pytest

from crypto_tracker.indicadores import normal
from crypto_tracker.nucleo.periodo import PeriodoError

AHORA = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)


def _dias(cambios):
    """Cierres que hacen esos cambios, en %, un día detrás de otro."""
    precio, dias = 100.0, [(date(2026, 9, 1), 100.0)]
    for c in cambios:
        precio *= 1 + c / 100
        dias.append((dias[-1][0] + timedelta(days=1), precio))
    return dias


CUARENTA = _dias([i / 10 * (-1) ** i for i in range(1, 41)])  # de 0,1 % a 4 %


@pytest.mark.parametrize(
    "hoy, menos, nivel",
    [
        (0.25, 2, "quieto"),
        (-2.05, 20, "normal"),
        (3.55, 35, "movido"),
        (-9, 40, "raro"),
    ],
)
def test_niveles(hoy, menos, nivel):
    n = normal.calcular(hoy, CUARENTA)

    assert (n.menos, n.contados, n.nivel) == (menos, 40, nivel)
    assert n.tipico == pytest.approx(2.05)


def test_el_ultimo_dia_que_se_movio_tanto():
    assert normal.calcular(-3.85, CUARENTA).ultimo[0] == date(2026, 10, 11)
    assert normal.calcular(-9, CUARENTA).ultimo is None


def test_todos_iguales_no_es_raro():
    # Con empates, ni más ni menos que los demás.
    n = normal.calcular(1.0, _dias([1.0] * 40))

    assert n.menos == 0
    assert n.ultimo[1] == pytest.approx(1)


def test_sin_dias_o_sin_hoy():
    assert normal.calcular(1.0, CUARENTA[:30]) is None
    assert normal.calcular(None, CUARENTA) is None
    # Un hueco no cuenta como un día.
    assert normal.calcular(1.0, CUARENTA[:16] + CUARENTA[17:32]) is None


def test_en_24h():
    hace = lambda h: AHORA - timedelta(hours=h)  # noqa: E731

    assert normal.en_24h([(hace(25), 100), (hace(3), 90), (hace(0), 110)]) == (
        pytest.approx(10)
    )
    assert normal.en_24h([(hace(40), 100), (hace(0), 110)]) is None
    assert normal.en_24h([]) is None


def test_interpretar():
    assert normal.interpretar("btc") == ("bitcoin", 90 * 24)
    assert normal.interpretar("60d") == ("", 60 * 24)
    for mal in ("btc eth", "btc 30d"):
        with pytest.raises(PeriodoError):
            normal.interpretar(mal)
