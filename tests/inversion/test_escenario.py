"""Tests de /escenario."""

import pytest

from crypto_tracker.avisos.alerts import formatear_escenario
from crypto_tracker.inversion.cartera import Valor
from crypto_tracker.inversion.escenario import EscenarioError, calcular, interpretar


def _valores(**cuanto):
    return [Valor(c, v) for c, v in cuanto.items()]


def test_cada_una_cae_segun_su_beta():
    # 6.000 en bitcoin y 1.000 en solana, que se mueve el doble
    e = calcular(_valores(bitcoin=6000, solana=1000), {"solana": 2.0}, -30)

    assert e.antes == 7000
    # 6.000 → 4.200 y 1.000 → 400
    assert e.despues == pytest.approx(4600)
    assert e.porcentaje == pytest.approx(-34.29, abs=0.01)
    assert [f.coin_id for f in e.filas] == ["bitcoin", "solana"]


def test_las_estables_no_se_mueven_y_sin_beta_va_como_bitcoin():
    e = calcular(_valores(tether=500, rara=500), {}, -20)

    assert e.despues == pytest.approx(900)
    assert e.sin_datos == ["rara"]


def test_nada_cae_mas_de_un_100():
    e = calcular(_valores(loca=100), {"loca": 4.0}, -50)

    assert e.despues == 0


def test_hacia_arriba_y_cartera_vacia():
    e = calcular(_valores(solana=1000), {"solana": 1.5}, 20)

    assert e.despues == pytest.approx(1300)
    assert calcular(_valores(solana=0), {}, -10) is None


def test_interpretar():
    assert interpretar("-30%") == -30
    assert interpretar("btc -12,5") == -12.5
    assert interpretar("bitcoin +20 %") == 20
    with pytest.raises(EscenarioError, match="solo con bitcoin"):
        interpretar("eth -30")
    for malo in ("", "eth -30", "-30 -20", "mucho", "0", "-100", "900"):
        with pytest.raises(EscenarioError):
            interpretar(malo)


def test_el_mensaje_dice_que_la_estable_se_queda_igual():
    e = calcular(_valores(bitcoin=1000, tether=500), {}, -10)

    texto = formatear_escenario(e, "eur", 90)

    assert "Tether  se queda igual" in texto
    assert "Bitcoin  -10,0% · -€100,00" in texto
    assert "beta" not in texto.split("<i>Con lo")[0]
