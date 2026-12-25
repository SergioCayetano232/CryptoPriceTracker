"""Tests de /fisher."""

from datetime import date, timedelta

from crypto_tracker.indicadores import fisher
from crypto_tracker.indicadores.estocastico import Vela

DIA = date(2026, 9, 1)


def _velas(precios):
    return [
        Vela(DIA + timedelta(days=i), p * 1.01, p * 0.99, p)
        for i, p in enumerate(precios)
    ]


def test_subiendo_sin_parar_se_va_arriba_del_todo():
    f = fisher.calcular(_velas([100 * 1.01**i for i in range(40)]))

    assert f.valor > fisher.EXTREMO
    assert f.zona == "alta"


def test_bajando_se_va_abajo():
    assert fisher.calcular(_velas([100 * 0.99**i for i in range(40)])).zona == "baja"


def test_gira_al_darse_la_vuelta():
    precios = [100 * 0.98**i for i in range(35)]
    precios += [precios[-1] * 1.03**i for i in range(1, 8)]
    velas = _velas(precios)

    giros = [
        fisher.calcular(velas[:k]).giro for k in range(fisher.MINIMO, len(velas) + 1)
    ]

    # Bajando sin parar no gira; al rebotar, gira hacia arriba una vez.
    assert [g for g in giros if g] == ["sube"]


def test_quieta_se_queda_en_cero():
    f = fisher.calcular(_velas([100] * 40))

    assert f.valor == 0
    assert f.zona == "media"
    assert f.giro is None


def test_con_pocos_dias_seguidos_no_hay():
    velas = _velas([100 + i for i in range(40)])

    assert fisher.calcular(velas[: fisher.MINIMO - 1]) is None
    assert fisher.calcular(velas[: fisher.MINIMO]) is not None
    assert fisher.calcular(velas[:20] + velas[21:]) is None
