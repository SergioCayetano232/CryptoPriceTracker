"""Tests de /roc."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import roc
from crypto_tracker.indicadores.estocastico import Vela
from crypto_tracker.nucleo.periodo import PeriodoError

DIA = date(2026, 12, 1)


def _velas(cierres):
    return [Vela(DIA + timedelta(days=i), c, c, c) for i, c in enumerate(cierres)]


def test_compara_un_tramo_con_el_de_antes():
    # 100 -> 110 en los tres primeros días y 110 -> 132 en los tres últimos.
    r = roc.calcular(_velas([100, 103, 106, 110, 117, 124, 132]), 3)

    assert r.antes == pytest.approx(10)
    assert r.ahora == pytest.approx(20)
    assert r.ritmo == "acelera"
    assert len(r.linea) == 4
    assert r.linea[0] == pytest.approx(10)


@pytest.mark.parametrize(
    "antes, ahora, ritmo",
    [
        (10, 4, "frena"),
        (-5, -12, "acelera"),
        (-12, -5, "frena"),
        (5, 5.5, "igual"),
        (-5, 3, "gira"),
        (5, -3, "gira"),
        # Si casi no se mueve, aunque cambie de signo, es el mismo ritmo.
        (0.3, -0.2, "igual"),
    ],
)
def test_ritmo(antes, ahora, ritmo):
    assert roc.Roc(7, ahora, antes, []).ritmo == ritmo


def test_hace_falta_el_doble_de_dias_seguidos():
    velas = _velas(range(100, 107))

    assert roc.calcular(velas[1:], 3) is None
    # Con un hueco, solo cuenta lo de después.
    con_hueco = velas[:1] + [
        Vela(v.dia + timedelta(days=1), v.alto, v.bajo, v.cierre) for v in velas[1:]
    ]
    assert roc.calcular(con_hueco, 3) is None


def test_interpretar():
    assert roc.interpretar("") == ("", 14)
    assert roc.interpretar("eth 30d") == ("ethereum", 30)
    assert roc.interpretar("1sem") == ("", 7)
    for mal in ("btc 1d", "btc 365d", "btc eth"):
        with pytest.raises(PeriodoError):
            roc.interpretar(mal)
