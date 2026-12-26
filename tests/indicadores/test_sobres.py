"""Tests de /sobres."""

from datetime import date, timedelta

import pytest

from crypto_tracker.indicadores import sobres

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_va_dentro_y_las_rayas_a_un_cinco():
    s = sobres.calcular(_dias([100.0] * 30), 5)

    assert (s.abajo, s.media, s.arriba) == pytest.approx((95, 100, 105))
    assert s.zona == "dentro"
    assert s.cambio is None
    assert (s.fuera_arriba, s.fuera_abajo, s.contados) == (0, 0, 11)


def test_el_dia_que_se_sale_por_arriba():
    s = sobres.calcular(_dias([100.0] * 30 + [110.0]), 5)

    # La media sube a 100,5: la raya de arriba, a 105,525.
    assert s.arriba == pytest.approx(105.525)
    assert s.zona == "arriba"
    assert s.cambio == "sale_arriba"
    assert s.fuera_arriba == 1


def test_el_dia_que_vuelve_a_entrar():
    s = sobres.calcular(_dias([100.0] * 30 + [80.0, 98.0]), 5)

    assert s.zona_ayer == "abajo"
    assert s.cambio == "vuelve"
    assert s.fuera_abajo == 1


def test_con_un_porcentaje_mas_ancho_no_se_sale():
    s = sobres.calcular(_dias([100.0] * 30 + [110.0]), 12)

    assert s.zona == "dentro"


def test_solo_cuenta_los_ultimos_dias():
    s = sobres.calcular(_dias([100.0 + (i % 2) for i in range(90)]), 5)

    assert s.contados == sobres.CUENTA


def test_interpretar():
    assert sobres.interpretar("") == ("", 5.0)
    assert sobres.interpretar("btc") == ("bitcoin", 5.0)
    assert sobres.interpretar("btc 2,5") == ("bitcoin", 2.5)
    assert sobres.interpretar("eth 3%") == ("ethereum", 3.0)
    assert sobres.interpretar("8") == ("", 8.0)
    with pytest.raises(sobres.SobresError, match="Escríbelo así"):
        sobres.interpretar("btc eth")
    with pytest.raises(sobres.SobresError, match="Entre un 0 y un 50"):
        sobres.interpretar("btc 80")
    with pytest.raises(sobres.SobresError, match="Entre un 0 y un 50"):
        sobres.interpretar("btc 0")


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + i for i in range(40)])

    assert sobres.MINIMO == 21
    assert sobres.calcular(dias[: sobres.MINIMO - 1], 5) is None
    assert sobres.calcular(dias[: sobres.MINIMO], 5) is not None
    assert sobres.calcular(dias[:25] + dias[26:], 5) is None
