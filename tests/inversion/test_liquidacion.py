import pytest

from crypto_tracker.inversion.liquidacion import (
    LiquidacionError,
    Peticion,
    calcular,
    interpretar,
)


def test_interpretar_lo_corto():
    assert interpretar("btc x10") == Peticion("bitcoin", 10)


def test_interpretar_con_todo():
    assert interpretar("eth 5x corto @3.000 avisa") == Peticion(
        "ethereum", 5, largo=False, entrada=3000, avisa=True
    )


def test_interpretar_con_decimales_y_en_ingles():
    assert interpretar("sol x2,5 short") == Peticion("solana", 2.5, largo=False)


@pytest.mark.parametrize(
    "texto, dice",
    [
        ("", "Dime la cripto"),
        ("btc", "Dime la cripto"),
        ("btc largo", "Con cuánto"),
        ("btc x1", "con x1 no te liquidan"),
        ("btc x200", "de x1 a x125"),
        ("btc x10 mañana", "No entiendo 'mañana'"),
    ],
)
def test_interpretar_mal_escrito(texto, dice):
    with pytest.raises(LiquidacionError, match=dice):
        interpretar(texto)


def test_largo_x10():
    liq = calcular(Peticion("bitcoin", 10), 60000)

    # Aguanta un 10 % menos el 0,4 % de mantenimiento.
    assert liq.aguanta == pytest.approx(9.6)
    assert liq.liquida == pytest.approx(54240)
    assert liq.falta == pytest.approx(-9.6)
    assert not liq.liquidado
    # El aviso, a tres cuartos del camino: 60.000 - 5.760 * 0,75.
    assert liq.aviso == pytest.approx(55680)


def test_corto_con_entrada_y_precio_de_ahora_distintos():
    liq = calcular(Peticion("bitcoin", 20, largo=False, entrada=60000), 62000)

    assert liq.liquida == pytest.approx(60000 * 1.046)
    assert liq.falta == pytest.approx((62760 / 62000 - 1) * 100)
    assert not liq.liquidado
    # A 62.000 aún no ha llegado al aviso, que va a 62.070.
    assert liq.aviso == pytest.approx(62070)
    assert not liq.pasado_aviso


def test_ya_liquidado_y_pasado_el_aviso():
    liq = calcular(Peticion("bitcoin", 10, entrada=60000), 54000)

    assert liq.liquidado
    assert liq.pasado_aviso


def test_corto_pasado_el_aviso_sin_liquidar():
    liq = calcular(Peticion("bitcoin", 20, largo=False, entrada=60000), 62500)

    assert not liq.liquidado
    assert liq.pasado_aviso
