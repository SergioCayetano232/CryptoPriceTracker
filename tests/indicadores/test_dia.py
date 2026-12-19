"""Tests de /dia."""

from datetime import date, datetime, timedelta

import pytest

from crypto_tracker.avisos.alerts import formatear_dia
from crypto_tracker.indicadores.dia import (
    Dia,
    DiaError,
    calcular,
    cercano,
    interpretar,
    leer_fecha,
    nombre_tramo,
    separar_tramo,
)

HOY = date(2026, 10, 13)


def _a_las(dia, hora):
    # En la hora de aquí, que es como se cuentan los días
    return datetime(dia.year, dia.month, dia.day, hora).astimezone()


@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("01/09", date(2026, 9, 1)),
        ("1/9", date(2026, 9, 1)),
        ("1-9", date(2026, 9, 1)),
        ("1.9.2025", date(2025, 9, 1)),
        ("01/09/25", date(2025, 9, 1)),
        ("25/12", date(2025, 12, 25)),  # aún no ha llegado: el del año pasado
        ("13/10", HOY),
        ("hoy", HOY),
        ("Ayer", date(2026, 10, 12)),
        ("anteayer", date(2026, 10, 11)),
        ("bitcoin", None),
        ("7d", None),
    ],
)
def test_leer_fecha(texto, esperado):
    assert leer_fecha(texto, HOY) == esperado


def test_leer_fecha_que_no_existe():
    with pytest.raises(DiaError, match="no existe"):
        leer_fecha("31/02", HOY)


def test_interpretar():
    assert interpretar("btc 01/09", HOY) == ("bitcoin", date(2026, 9, 1))
    assert interpretar("ayer", HOY) == ("", date(2026, 10, 12))


@pytest.mark.parametrize("argumento", ["", "bitcoin", "btc eth 01/09", "01/09 btc"])
def test_interpretar_mal(argumento):
    with pytest.raises(DiaError, match="/dia bitcoin 01/09"):
        interpretar(argumento, HOY)


def test_interpretar_en_el_futuro():
    with pytest.raises(DiaError, match="todavía no ha llegado"):
        interpretar("btc 01/01/2027", HOY)


def test_calcular():
    ayer = HOY - timedelta(days=1)
    serie = [
        (_a_las(ayer - timedelta(days=1), 23), 90),
        (_a_las(ayer, 0), 100),
        (_a_las(ayer, 9), 120),
        (_a_las(ayer, 15), 95),
        (_a_las(ayer, 23), 110),
        (_a_las(HOY, 10), 121),
    ]

    d = calcular(serie, ayer)

    assert (d.apertura, d.cierre, d.maximo, d.minimo, d.ahora) == (
        100,
        110,
        120,
        95,
        121,
    )
    assert d.en_el_dia == pytest.approx(10)
    assert d.desde == pytest.approx(10)


def test_calcular_sin_ese_dia():
    serie = [(_a_las(HOY - timedelta(days=5), 12), 100)]

    assert calcular(serie, HOY - timedelta(days=3)) is None
    assert calcular([], HOY) is None


def test_cercano():
    serie = [
        (_a_las(date(2026, 9, 1), 12), 100),
        (_a_las(date(2026, 9, 5), 12), 100),
        (_a_las(date(2026, 9, 9), 12), 100),
    ]

    assert cercano(serie, date(2026, 9, 4)) == date(2026, 9, 5)
    assert cercano(serie, date(2026, 9, 7)) == date(2026, 9, 5)  # empate: el de antes
    assert cercano(serie, date(2025, 1, 1)) == date(2026, 9, 1)
    assert cercano([], HOY) is None


def test_formatear():
    d = Dia(date(2026, 9, 1), 100, 110, 120, 95, 121)

    texto = formatear_dia("bitcoin", d, "eur", HOY)

    assert "📅 <b>Bitcoin</b> el martes 01/09" in texto
    assert "Cerró a <b>€110,00</b>, +10.00% en el día" in texto
    assert "Máximo €120,00 · mínimo €95,00" in texto
    assert "Desde entonces +10.00%: ahora €121,00" in texto


def test_formatear_hoy_y_de_otro_año():
    hoy = formatear_dia("bitcoin", Dia(HOY, 100, 110, 120, 95, 110), "eur", HOY)
    viejo = formatear_dia(
        "bitcoin", Dia(date(2025, 9, 1), 100, 110, 120, 95, 121), "eur", HOY
    )

    assert "<b>Bitcoin</b> hoy" in hoy
    assert "Va por <b>€110,00</b>" in hoy
    assert "Desde entonces" not in hoy
    assert "el lunes 01/09/2025" in viejo


def test_formatear_con_un_solo_precio():
    texto = formatear_dia(
        "bitcoin", Dia(date(2026, 9, 1), 100, 100, 100, 100, 121), "eur", HOY
    )

    assert "Cerró a <b>€100,00</b>\n" in texto
    assert "en el día" not in texto
    assert "Máximo" not in texto


def test_a_coingecko_se_le_pide_hasta_ese_dia():
    from crypto_tracker.indicadores.dia import dias_a_pedir

    assert dias_a_pedir(date(2026, 10, 12), HOY) == 2
    assert dias_a_pedir(date(2025, 10, 13), HOY) == 366


def test_de_coingecko_cada_hora_sale_como_lo_guardado():
    from crypto_tracker.indicadores.dia import de_coingecko

    dia = date(2026, 10, 10)
    serie = [(_a_las(dia, 9), 100.0), (_a_las(dia, 20), 120.0), (_a_las(HOY, 9), 90.0)]

    assert de_coingecko(serie, dia) == calcular(serie, dia)


def test_de_coingecko_uno_al_dia_cierra_con_el_siguiente():
    from datetime import timezone

    from crypto_tracker.indicadores.dia import de_coingecko

    def medianoche(d):
        return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)

    dia = date(2026, 3, 1)
    serie = [
        (medianoche(dia), 50000.0),
        (medianoche(date(2026, 3, 2)), 52000.0),
        (medianoche(HOY), 60000.0),
    ]

    d = de_coingecko(serie, dia)

    assert d.cierre == 52000.0 and d.maximo == d.minimo == 52000.0
    assert d.ahora == 60000.0
    assert de_coingecko(serie, date(2026, 2, 1)) is None


HOY_TRAMO = date(2026, 12, 19)


@pytest.mark.parametrize(
    ("texto", "resto", "desde", "hasta"),
    [
        ("btc 01/11 15/11", "btc", date(2026, 11, 1), date(2026, 11, 15)),
        ("btc del 01/11 al 15/11", "btc", date(2026, 11, 1), date(2026, 11, 15)),
        ("btc desde el 01/11", "btc", date(2026, 11, 1), HOY_TRAMO),
        ("01/11 ayer", "", date(2026, 11, 1), date(2026, 12, 18)),
        # El 25/12 de este año no ha llegado: es el del pasado.
        ("btc 25/12 05/01", "btc", date(2025, 12, 25), date(2026, 1, 5)),
        ("btc 20/12/2025 05/01", "btc", date(2025, 12, 20), date(2026, 1, 5)),
    ],
)
def test_separar_tramo(texto, resto, desde, hasta):
    assert separar_tramo(texto, HOY_TRAMO) == (resto, (desde, hasta))


def test_separar_tramo_sin_fechas_no_toca_nada():
    for texto in ("", "bitcoin", "bitcoin 7d", "1.5"):
        assert separar_tramo(texto, HOY_TRAMO) == (texto, None)


@pytest.mark.parametrize(
    "texto",
    [
        "btc 15/11/2026 01/11/2026",
        "btc 01/11 25/12/2026",
        "btc 01/01 01/02 01/03",
        "btc eth 01/11",
        "btc 01/11/2024",
        "btc 31/02 05/03",
    ],
)
def test_separar_tramo_que_no_vale(texto):
    with pytest.raises(DiaError):
        separar_tramo(texto, HOY_TRAMO)


def test_separar_tramo_cambia_de_año_si_el_primero_va_despues():
    # El 15/12 ya ha pasado este año, pero hasta el 05/01 solo puede ser el otro.
    with pytest.raises(DiaError, match="un año"):
        separar_tramo("btc 15/12 05/01", HOY_TRAMO)
    assert separar_tramo("btc 18/12 05/01", date(2026, 12, 18))[1] == (
        date(2025, 12, 18),
        date(2026, 1, 5),
    )


def test_nombre_tramo():
    nov = date(2026, 11, 1)
    assert nombre_tramo(nov, date(2026, 11, 15), HOY_TRAMO) == "del 01/11 al 15/11"
    assert nombre_tramo(nov, HOY_TRAMO, HOY_TRAMO) == "desde el 01/11"
    assert nombre_tramo(nov, nov, HOY_TRAMO) == "el 01/11"
    assert (
        nombre_tramo(date(2025, 12, 25), date(2026, 1, 5), HOY_TRAMO)
        == "del 25/12/2025 al 05/01/2026"
    )
