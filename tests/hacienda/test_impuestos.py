"""Tests de /impuestos."""

from datetime import date, datetime, timezone

import pytest

from crypto_tracker.avisos.alerts import (
    formatear_compensar,
    formatear_impuestos,
    formatear_sivendo,
)
from crypto_tracker.hacienda import compensar, sivendo
from crypto_tracker.hacienda.fifo import Lote
from crypto_tracker.hacienda.impuestos import (
    Impuestos,
    ImpuestosError,
    calcular,
    interpretar,
    por_tramos,
)
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.nucleo.config import Posicion

HOY = date(2026, 12, 15)


def _venta(cobrado, antes, año=2026):
    cuando = datetime(año, 6, 1, tzinfo=timezone.utc)
    return Movimiento(1, "bitcoin", "venta", antes.cantidad, cobrado, antes, cuando)


def test_por_debajo_del_primer_tramo():
    assert por_tramos(1000) == [(19, pytest.approx(1000), pytest.approx(190))]


def test_varios_tramos():
    tramos = por_tramos(60_000)

    assert [t for t, _, _ in tramos] == [19, 21, 23]
    assert [b for _, b, _ in tramos] == pytest.approx([6000, 44000, 10000])
    # 1.140 + 9.240 + 2.300
    assert sum(c for _, _, c in tramos) == pytest.approx(12680)


def test_el_ultimo_tramo_no_tiene_techo():
    tramos = por_tramos(400_000)

    assert tramos[-1][:2] == (30, pytest.approx(100_000))


def test_perdiendo_no_hay_tramos():
    assert por_tramos(-500) == []
    assert por_tramos(0) == []


def test_solo_cuenta_las_ventas_del_año():
    ventas = [
        _venta(3000, Posicion("bitcoin", 0.02, 1000), año=2025),
        _venta(1500, Posicion("bitcoin", 0.01, 1000), año=2026),
    ]

    i = calcular(ventas, 2026)

    assert i.ventas == 1
    assert i.ganancia == pytest.approx(500)
    assert i.total == pytest.approx(95)
    assert i.tipo_medio == pytest.approx(19)


def test_venta_sin_coste_no_cuenta():
    ventas = [_venta(1500, Posicion("bitcoin", 0.01, None))]

    i = calcular(ventas, 2026)

    assert i.sin_datos == 1
    assert i.ganancia == 0


@pytest.mark.parametrize("texto, año", [("", 2026), ("2025", 2025), (" 2024 ", 2024)])
def test_interpretar(texto, año):
    assert interpretar(texto, 2026) == año


@pytest.mark.parametrize("texto", ["2027", "1999", "ayer", "-2025"])
def test_interpretar_mal(texto):
    with pytest.raises(ImpuestosError):
        interpretar(texto, 2026)


def test_formatear():
    i = Impuestos(2026, 10_000, por_tramos(10_000), 1, 3)

    texto = formatear_impuestos(i, "eur")

    assert texto.startswith("🏛️ <b>Impuestos de 2026</b>\n\n")
    assert "Has ganado vendiendo <b>+€10.000,00</b>" in texto
    assert "Al 19%: €6.000,00 → €1.140,00" in texto
    assert "Al 21%: €4.000,00 → €840,00" in texto
    assert "A Hacienda, unos <b>€1.980,00</b>  <i>(19.80% de media)</i>" in texto
    assert "No cuento 1 venta" in texto
    assert "FIFO" in texto
    assert "Ojo" not in texto


def test_formatear_perdiendo():
    texto = formatear_impuestos(Impuestos(2026, -300, [], 0, 1), "eur")

    assert "has perdido <b>-€300,00</b>" in texto
    assert "No pagas nada" in texto
    assert "Hacienda, unos" not in texto


def test_formatear_sin_ventas():
    texto = formatear_impuestos(Impuestos(2025, 0, [], 0, 0), "eur")

    assert texto == "En 2025 no has vendido nada, así que no hay nada que declarar."


def test_formatear_en_dolares_avisa():
    texto = formatear_impuestos(Impuestos(2026, 100, por_tramos(100), 0, 1), "usd")

    assert "Hacienda lo quiere en euros" in texto


def _año(id, año, ganancia):
    """Una venta de algo que costó 10.000, con esa ganancia."""
    cuando = datetime(año, 6, 1, tzinfo=timezone.utc)
    antes = Posicion("bitcoin", 1, 10_000)
    return Movimiento(id, "bitcoin", "venta", 1, 10_000 + ganancia, antes, cuando)


def test_resta_lo_perdido_otros_años():
    i = calcular([_año(1, 2024, -300), _año(2, 2026, 1000)], 2026)

    assert i.ganancia == pytest.approx(1000)
    assert i.restado == pytest.approx(300)
    assert i.total == pytest.approx(700 * 0.19)

    texto = formatear_impuestos(i, "eur")
    assert "Menos €300,00 que perdiste en 2024" in texto
    assert "Al 19%: €700,00 → €133,00" in texto
    assert "por restar" not in texto


def test_a_los_cinco_años_ya_no_vale():
    assert calcular([_año(1, 2022, -300), _año(2, 2026, 1000)], 2026).restado == 300
    assert calcular([_año(1, 2021, -300), _año(2, 2026, 1000)], 2026).restado == 0


def test_lo_que_ya_se_resto_un_año_no_vale_para_otro():
    lista = [_año(1, 2023, -500), _año(2, 2024, 400), _año(3, 2026, 1000)]

    assert calcular(lista, 2024).total == 0
    assert calcular(lista, 2026).de_antes == ((2023, pytest.approx(100)),)


def test_se_gasta_antes_lo_mas_viejo():
    lista = [_año(1, 2022, -100), _año(2, 2023, -200), _año(3, 2024, 150)]

    # Lo de 2022 se fue entero en 2024, así que no se pierde al caducar.
    assert calcular(lista, 2027).de_antes == ((2023, pytest.approx(150)),)


def test_si_sobra_por_restar_lo_dice():
    i = calcular([_año(1, 2024, -1500), _año(2, 2025, -500), _año(3, 2026, 600)], 2026)
    texto = formatear_impuestos(i, "eur")

    assert i.total == 0
    assert "Menos €600,00 que perdiste en 2024\n" in texto
    assert "A Hacienda, nada" in texto
    assert "De otros años te quedan €1.400,00 por restar." in texto


def test_sivendo_y_compensar_cuentan_con_lo_mismo():
    i = calcular([_año(1, 2024, -1500), _año(2, 2026, 600)], 2026)
    antes = Posicion("bitcoin", 1, 1000)

    s = sivendo.calcular(antes, 1, 1500, None, i)
    assert s.hacienda == 0
    assert "traes de otros años" in formatear_sivendo(s, "eur")
    # Faltan 900 por gastar: de una ganancia de 1.000 solo pagan 100
    assert sivendo.calcular(antes, 1, 2000, None, i).hacienda == pytest.approx(19)

    c = compensar.calcular(i, {"bitcoin": [Lote(1, 1000)]}, {"bitcoin": 100.0})
    assert c.ventas == []
    assert c.ahorro == 0
    assert "no hace falta vender nada" in formatear_compensar(c, "eur", HOY)


def test_compensar_solo_lo_que_no_tapan_otros_años():
    i = calcular([_año(1, 2024, -400), _año(2, 2026, 1000)], 2026)
    c = compensar.calcular(i, {"bitcoin": [Lote(1, 1000)]}, {"bitcoin": 100.0})

    assert c.compensado == pytest.approx(600)
    assert c.ahorro == pytest.approx(600 * 0.19)
    assert "menos €400,00 que perdiste otros años" in formatear_compensar(c, "eur", HOY)


def test_nombra_todos_los_años_que_gasta():
    i = calcular([_año(1, 2024, -100), _año(2, 2025, -200), _año(3, 2026, 900)], 2026)

    assert "perdiste en 2024 y 2025\n" in formatear_impuestos(i, "eur")
