"""Tests de /riesgo."""

from datetime import date, timedelta

import pytest

from crypto_tracker.avisos.alerts import formatear_riesgo
from crypto_tracker.indicadores.volatilidad import Volatilidad
from crypto_tracker.inversion.cartera import Valor
from crypto_tracker.inversion.riesgo import DiaMalo, Riesgo, calcular, dia_malo
from crypto_tracker.nucleo.config import Posicion

PEOR = date(2026, 10, 12)


def _valores(**cuanto):
    return [Valor(c, v) for c, v in cuanto.items()]


def _mov(media, peor=-6.3):
    return Volatilidad(media, peor, PEOR, 29)


def test_concentracion():
    r = calcular(_valores(bitcoin=8000, ethereum=1000, solana=1000), _mov(2.0), 1.8)

    assert r.total == 10000
    assert r.mayor == "bitcoin"
    assert r.peso == pytest.approx(80)
    assert r.equivalentes == pytest.approx(1 / (0.64 + 0.01 + 0.01))
    assert r.cuantas == 3
    assert r.si_cae == pytest.approx(16)


def test_a_partes_iguales_equivale_a_las_que_tienes():
    r = calcular(_valores(bitcoin=100, ethereum=100, solana=100), None, None)

    assert r.equivalentes == pytest.approx(3)


def test_lo_que_no_vale_nada_no_cuenta():
    r = calcular(_valores(bitcoin=1000, shiba=0), None, None)

    assert r.cuantas == 1
    assert r.peso == 100


def test_movimiento():
    r = calcular(_valores(bitcoin=5000, ethereum=5000), _mov(2.0), 1.8)

    assert r.al_dia == pytest.approx(200)
    assert r.nivel == "medio"


@pytest.mark.parametrize(
    "media, nivel", [(1.0, "bajo"), (1.5, "medio"), (3.4, "medio"), (3.5, "alto")]
)
def test_nivel(media, nivel):
    assert calcular(_valores(bitcoin=1), _mov(media), None).nivel == nivel


@pytest.mark.parametrize(
    "media, btc, sale",
    [(3.0, 2.0, "más"), (1.7, 2.0, "menos"), (2.1, 2.0, "igual"), (2.0, None, None)],
)
def test_contra_btc(media, btc, sale):
    r = calcular(_valores(bitcoin=5000, solana=5000), _mov(media), btc)

    assert r.contra_btc == sale


def test_solo_bitcoin_no_se_compara_con_bitcoin():
    r = calcular(_valores(bitcoin=5000), _mov(2.0), 2.0)

    assert r.contra_btc is None


def test_sin_precios_guardados():
    r = calcular(_valores(bitcoin=5000), None, None)

    assert r.al_dia is None and r.nivel is None and r.contra_btc is None


def test_cartera_sin_valor():
    assert calcular([], None, None) is None


def _r(**cambios):
    datos = dict(
        total=10000.0,
        mayor="bitcoin",
        peso=80.0,
        equivalentes=1.52,
        cuantas=3,
        movimiento=_mov(2.0),
        btc=1.9,
    )
    return Riesgo(**{**datos, **cambios})


def test_formatear():
    texto = formatear_riesgo(_r(), "eur")

    assert "🎯 <b>El riesgo de tu cartera</b>" in texto
    assert "<b>Bitcoin</b> es el 80% de lo que tienes" in texto
    assert "si cae un 20%, tu cartera cae un 16%" in texto
    assert "Con 3 criptos, es como tener 1,5 a partes iguales" in texto
    assert "Se mueve de media un 2,0% al día: unos <b>€200,00</b>" in texto
    assert "Su día más movido, el 12/10: 🔻 -6,3%" in texto
    assert "Se mueve igual que bitcoin (1,9%)" in texto
    assert "🟠 Riesgo medio" in texto


def test_formatear_mas_que_bitcoin_y_alto():
    texto = formatear_riesgo(_r(movimiento=_mov(4.0), btc=2.0), "eur")

    assert "Se mueve más que bitcoin (2,0%)" in texto
    assert "🔴 Riesgo alto" in texto


def test_formatear_una_sola():
    texto = formatear_riesgo(_r(peso=100.0, cuantas=1, equivalentes=1.0), "eur")

    assert "Todo lo que tienes es <b>Bitcoin</b>" in texto
    assert "a partes iguales" not in texto


def test_formatear_bien_repartida():
    texto = formatear_riesgo(
        _r(peso=34.0, equivalentes=2.99, movimiento=_mov(1.0)), "eur"
    )

    assert "Con 3 criptos, es como tener 3 a partes iguales" in texto
    assert "🟢 Riesgo bajo" in texto


def test_formatear_sin_precios_guardados():
    texto = formatear_riesgo(_r(movimiento=None), "eur")

    assert "Aún no tengo dos días de precios de tu cartera" in texto
    assert "Riesgo" not in texto.split("\n", 1)[1]


HOY = date(2026, 12, 14)
UNO = [Posicion("bitcoin", 2, None)]


def _cierres(cambios, coin_id="bitcoin"):
    """Los precios que dan esos cambios diarios en %; el último, ayer."""
    precios = [100.0]
    for c in cambios:
        precios.append(precios[-1] * (1 + c / 100))
    n = len(precios)
    return [(HOY - timedelta(days=n - i), coin_id, p) for i, p in enumerate(precios)]


def test_dia_malo_es_el_peor_de_cada_veinte():
    cambios = [-float(n) for n in range(1, 42)]

    malo = dia_malo(UNO, _cierres(cambios), HOY)

    # De 41, por debajo del 5 % quedan dos: el corte es el tercero peor.
    assert malo.cambio == pytest.approx(-39)
    assert malo.de_media == pytest.approx(-40)
    assert malo.dias == 41


def test_dia_malo_no_cuenta_hoy_ni_los_dias_cojos():
    cierres = _cierres([1.0, -2.0] * 22)
    sano = dia_malo(UNO, cierres, HOY)

    assert dia_malo(UNO, [*cierres, (HOY, "bitcoin", 1.0)], HOY) == sano
    # Solana solo tiene un día: con las dos no hay cambios que contar.
    dos = [*UNO, Posicion("solana", 1, None)]
    assert dia_malo(dos, [*cierres, (HOY, "solana", 5.0)], HOY) is None


def test_dia_malo_con_pocos_dias_o_sin_perder():
    assert dia_malo(UNO, _cierres([-1.0] * 39), HOY) is None
    assert dia_malo(UNO, _cierres([1.0] * 60), HOY) is None
    assert dia_malo(UNO, [], HOY) is None


def test_formatear_el_dia_malo():
    r = _r(malo=DiaMalo(-4.2, -5.6, 89))

    texto = formatear_riesgo(r, "eur")

    assert "1 de cada 20 pierdes un 4,2% o más" in texto
    assert "de media es un 5,6%" in texto
    assert "Sale de 89 días" in texto
    assert "Un día malo" not in formatear_riesgo(_r(), "eur")


def test_dia_malo_si_empatan_los_peores():
    inicio = date(2026, 9, 1)
    cierres = [
        (inicio + timedelta(days=i), "bitcoin", 57000.0 if i % 10 == 0 else 60000.0)
        for i in range(60)
    ]

    malo = dia_malo([Posicion("bitcoin", 0.01)], cierres, date(2027, 1, 1))

    assert malo.cambio == pytest.approx(-5)
    assert malo.de_media == pytest.approx(-5)
