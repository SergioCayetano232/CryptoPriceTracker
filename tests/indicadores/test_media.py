"""Tests de /media."""

from datetime import date, datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.alerts import formatear_media
from crypto_tracker.indicadores.media import (
    calcular,
    interpretar,
    lado_de_todas,
    linea,
    pedidas,
)
from crypto_tracker.nucleo.periodo import PeriodoError

HOY = date(2026, 10, 12)


def _dias(*precios):
    """Un precio por día, el último es hoy."""
    n = len(precios)
    return [(HOY - timedelta(days=n - 1 - i), p) for i, p in enumerate(precios)]


@pytest.mark.parametrize(
    "argumento,esperado",
    [
        ("bitcoin", ("bitcoin", (7, 30, 90))),
        ("btc 30d", ("bitcoin", (30,))),
        ("14d", ("", (14,))),
        ("", ("", (7, 30, 90))),
    ],
)
def test_interpretar(argumento, esperado):
    assert interpretar(argumento) == esperado


@pytest.mark.parametrize("argumento", ["btc 12h", "btc 1d", "btc 36h"])
def test_interpretar_tramo_que_no_son_dias(argumento):
    with pytest.raises(PeriodoError, match="en días"):
        interpretar(argumento)


def test_interpretar_de_varias():
    with pytest.raises(PeriodoError, match="/media bitcoin 30d"):
        interpretar("btc eth")


def test_calcular_solo_los_ultimos_dias():
    dias = _dias(1000, 100, 110, 120, 130, 140, 150, 160)

    assert calcular(dias, 7) == pytest.approx(130)  # el 1000 se queda fuera


def test_calcular_sin_bastantes_dias():
    assert calcular(_dias(100, 110, 120, 130, 140), 7) is None  # 5 de 7
    assert calcular(_dias(100, 110, 120, 130, 140, 150), 7) == pytest.approx(125)
    assert calcular([], 7) is None


def test_formatear():
    texto = formatear_media("bitcoin", 110.0, {7: 100.0, 30: 125.0, 90: None}, "eur")

    assert "📐 <b>Bitcoin</b>  ahora €110,00" in texto
    assert "Media de 7 días  €100,00  🔺 +10.00% por encima" in texto
    assert "Media de 30 días  €125,00  🔻 -12.00% por debajo" in texto
    assert "Media de 90 días  <i>no tengo tantos días guardados</i>" in texto


def test_lado_de_todas():
    assert lado_de_todas(110, {7: 100, 30: 105, 90: 90}) is True
    assert lado_de_todas(80, {7: 100, 30: 105, 90: None}) is False
    assert lado_de_todas(102, {7: 100, 30: 105}) is None
    assert lado_de_todas(110, {7: 100, 30: None, 90: None}) is None
    assert lado_de_todas(100, {7: 100, 30: 90}) is None


def test_formatear_por_encima_o_debajo_de_todas():
    arriba = formatear_media("btc", 130.0, {7: 100.0, 30: 125.0}, "eur")
    abajo = formatear_media("btc", 90.0, {7: 100.0, 30: 125.0}, "eur")
    una = formatear_media("btc", 130.0, {14: 100.0}, "eur")

    assert "🟢 Por encima de todas: va hacia arriba" in arriba
    assert "🔴 Por debajo de todas: va hacia abajo" in abajo
    assert "de todas" not in una


@pytest.mark.parametrize(
    "texto,sale",
    [
        ("btc 7d medias", (True, "btc 7d")),
        ("Medias btc", (True, "btc")),
        ("btc 7d", (False, "btc 7d")),
        ("", (False, "")),
    ],
)
def test_pedidas(texto, sale):
    assert pedidas(texto) == sale


def _a_mediodia(*precios):
    hoy = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    n = len(precios)
    return [(hoy - timedelta(days=n - 1 - i), p) for i, p in enumerate(precios)]


def test_linea_un_valor_por_momento():
    serie = _a_mediodia(*range(100, 112))
    momentos = [cuando for cuando, _ in serie[-3:]]

    # La de 7 días, en una recta, es lo que valía hace tres.
    assert linea(serie, 7, momentos) == pytest.approx([106, 107, 108])


def test_linea_entre_dos_dias_va_recta():
    serie = _a_mediodia(*range(100, 112))
    medianoche = serie[-1][0] - timedelta(hours=12)

    assert linea(serie, 7, [medianoche]) == pytest.approx([107.5])


def test_linea_sin_dias_de_antes_empieza_mas_tarde():
    serie = _a_mediodia(*[100] * 10)
    valores = linea(serie, 7, [cuando for cuando, _ in serie])

    assert valores[0] is None
    assert valores[-1] == 100
    assert linea(serie, 30, [serie[-1][0]]) == [None]
    assert linea([], 7, []) == []
