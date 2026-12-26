"""Tests de /impulso."""

from datetime import date, timedelta

from crypto_tracker.indicadores import impulso

DIA = date(2026, 9, 1)


def _dias(precios):
    return [(DIA + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_quieto_es_azul():
    i = impulso.calcular(_dias([100.0] * 50))

    assert i.hoy == "azul"
    assert i.racha == len(i.colores)


def test_subiendo_cada_vez_mas_rapido_es_verde():
    i = impulso.calcular(_dias([100 * 1.01**d for d in range(60)]))

    assert i.hoy == "verde"
    assert i.racha > 5


def test_cayendo_cada_vez_mas_rapido_es_rojo():
    i = impulso.calcular(_dias([1000 * 0.99**d for d in range(60)]))

    assert i.hoy == "rojo"


def test_en_linea_recta_el_histograma_se_para_y_es_azul():
    # La media sube, pero el MACD ya no crece: no hay empuje nuevo.
    i = impulso.calcular(_dias([1000 + 10 * d for d in range(90)]))

    assert i.hoy == "azul"


def test_al_frenar_una_subida_pasa_a_azul():
    precios = [100 * 1.01**d for d in range(60)]
    precios += [precios[-1] * 1.001**d for d in range(1, 4)]

    i = impulso.calcular(_dias(precios))

    assert i.hoy == "azul"
    assert "verde" in i.colores[-6:]


def test_con_pocos_dias_seguidos_no_hay():
    dias = _dias([100.0 + d for d in range(60)])

    assert impulso.MINIMO == 35
    assert impulso.calcular(dias[: impulso.MINIMO - 1]) is None
    assert len(impulso.calcular(dias[: impulso.MINIMO]).colores) == 1
    assert impulso.calcular(dias[:30] + dias[31:]) is None
