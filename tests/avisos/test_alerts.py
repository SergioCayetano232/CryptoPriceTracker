"""Tests de la logica de alertas."""

from datetime import datetime, timezone

import pytest

from crypto_tracker.avisos.alerts import (
    ALTO,
    BAJO,
    NORMAL,
    Alert,
    _num,
    clasificar,
    formatear,
    formatear_maximos,
    formatear_precio,
    formatear_puntual,
    formatear_puntuales,
    formatear_resumen,
    formatear_venta,
    revisar,
)
from crypto_tracker.avisos.puntuales import Puntual
from crypto_tracker.indicadores.maximo import Maximo
from crypto_tracker.nucleo.config import Watch

# --- clasificar ---


@pytest.mark.parametrize(
    "precio,esperado",
    [
        (40000, BAJO),
        (50000, NORMAL),  # justo en el minimo, todavia no es bajo
        (60000, NORMAL),
        (70000, NORMAL),  # justo en el maximo, todavia no es alto
        (80000, ALTO),
    ],
)
def test_clasificar_zonas(precio, esperado):
    watch = Watch("bitcoin", min_price=50000, max_price=70000)
    assert clasificar(precio, watch) == esperado


def test_clasificar_solo_maximo():
    watch = Watch("bitcoin", max_price=70000)
    assert clasificar(10, watch) == NORMAL
    assert clasificar(80000, watch) == ALTO


# --- umbrales fijos ---


def test_umbral_avisa_al_cruzar():
    watch = Watch("bitcoin", min_price=50000, max_price=70000)
    avisos, estado = revisar({"bitcoin": 75000}, [watch], {"bitcoin": NORMAL})

    assert len(avisos) == 1
    assert avisos[0].estado == ALTO
    assert avisos[0].threshold == 70000
    assert estado["bitcoin"] == ALTO


def test_umbral_no_repite_aviso():
    watch = Watch("bitcoin", min_price=50000, max_price=70000)
    avisos, _ = revisar({"bitcoin": 76000}, [watch], {"bitcoin": ALTO})

    assert avisos == []


def test_umbral_avisa_otra_vez_tras_volver_a_normal():
    watch = Watch("bitcoin", min_price=50000, max_price=70000)

    _, estado = revisar({"bitcoin": 75000}, [watch], {})
    _, estado = revisar({"bitcoin": 60000}, [watch], estado)
    avisos, _ = revisar({"bitcoin": 75000}, [watch], estado)

    assert len(avisos) == 1


def test_umbral_avisa_en_el_primer_ciclo_si_ya_esta_fuera():
    watch = Watch("bitcoin", min_price=50000, max_price=70000)
    avisos, _ = revisar({"bitcoin": 45000}, [watch], {})

    assert len(avisos) == 1
    assert avisos[0].estado == BAJO


# --- paso / variacion ---


def test_paso_primer_ciclo_no_avisa():
    watch = Watch("bitcoin", step=1000)
    avisos, estado = revisar({"bitcoin": 63500}, [watch], {})

    assert avisos == []
    assert float(estado["bitcoin"]) == 63000


def test_paso_avisa_al_subir_de_nivel():
    watch = Watch("bitcoin", step=1000)
    avisos, estado = revisar({"bitcoin": 64200}, [watch], {"bitcoin": "63000.0"})

    assert len(avisos) == 1
    assert avisos[0].estado == ALTO
    assert avisos[0].threshold == 64000
    assert float(estado["bitcoin"]) == 64000


def test_paso_avisa_al_bajar_de_nivel():
    watch = Watch("bitcoin", step=1000)
    avisos, _ = revisar({"bitcoin": 62800}, [watch], {"bitcoin": "63000.0"})

    assert len(avisos) == 1
    assert avisos[0].estado == BAJO
    # bajando de 63000 a 62800 lo que cruza es el 63000
    assert avisos[0].threshold == 63000


def test_paso_no_avisa_dentro_del_mismo_nivel():
    watch = Watch("bitcoin", step=1000)
    avisos, _ = revisar({"bitcoin": 63900}, [watch], {"bitcoin": "63000.0"})

    assert avisos == []


def test_paso_salto_grande_avisa_una_vez():
    watch = Watch("bitcoin", step=1000)
    avisos, estado = revisar({"bitcoin": 67500}, [watch], {"bitcoin": "63000.0"})

    assert len(avisos) == 1
    assert float(estado["bitcoin"]) == 67000


def test_paso_estado_viejo_no_numerico_se_ignora():
    # versiones antiguas guardaban "alto"/"bajo" en vez del nivel
    watch = Watch("bitcoin", step=1000)
    avisos, estado = revisar({"bitcoin": 63500}, [watch], {"bitcoin": "alto"})

    assert avisos == []
    assert float(estado["bitcoin"]) == 63000


# --- varias criptos ---


def test_sin_precio_mantiene_el_estado():
    watch = Watch("bitcoin", min_price=50000, max_price=70000)
    avisos, estado = revisar({}, [watch], {"bitcoin": ALTO})

    assert avisos == []
    assert estado["bitcoin"] == ALTO


def test_varias_criptos_a_la_vez():
    watchlist = [
        Watch("bitcoin", max_price=70000),
        Watch("ethereum", step=100),
    ]
    precios = {"bitcoin": 75000, "ethereum": 3250}
    avisos, _ = revisar(precios, watchlist, {"ethereum": "3100.0"})

    assert {a.coin_id for a in avisos} == {"bitcoin", "ethereum"}


# --- formateo ---


def test_formatear_incluye_precio_y_umbral():
    watch = Watch("bitcoin", max_price=70000)
    avisos, _ = revisar({"bitcoin": 75000}, [watch], {"bitcoin": NORMAL})
    texto = formatear(avisos[0], "eur")

    assert "Bitcoin" in texto
    assert "70.000,00" in texto
    assert "75.000,00" in texto
    assert "🚀" in texto


def test_formatear_baratas_con_mas_decimales():
    watch = Watch("dogecoin", min_price=0.5)
    avisos, _ = revisar({"dogecoin": 0.3421}, [watch], {"dogecoin": NORMAL})
    texto = formatear(avisos[0], "usd")

    assert "0,3421" in texto
    assert "🔻" in texto


def test_formatear_escapa_html():
    from crypto_tracker.avisos.alerts import Alert

    alerta = Alert("<b>hack</b>", 100, 90, ALTO)
    texto = formatear(alerta, "eur")

    assert "<b>hack</b>" not in texto
    assert "&lt;" in texto


# --- resumen ---


def test_resumen_con_variacion():
    texto = formatear_resumen([("bitcoin", 63000.0, 5.0)], "eur")

    assert "Bitcoin" in texto
    assert "63.000,00" in texto
    assert "+5.00%" in texto
    assert "🔺" in texto


def test_resumen_con_bajada():
    texto = formatear_resumen([("bitcoin", 57000.0, -4.25)], "eur")

    assert "-4.25%" in texto
    assert "🔻" in texto


def test_resumen_sin_historico():
    texto = formatear_resumen([("bitcoin", 63000.0, None)], "eur")

    assert "sin histórico" in texto
    assert "%" not in texto


def test_resumen_varias_criptos():
    texto = formatear_resumen(
        [("bitcoin", 63000.0, 5.0), ("ethereum", 3200.0, -2.0)], "eur"
    )

    assert len(texto.splitlines()) == 4  # titulo, blanco y dos criptos
    assert "Ethereum" in texto


def test_resumen_escapa_html():
    texto = formatear_resumen([("<b>hack</b>", 100.0, 1.0)], "eur")

    assert "<b>hack</b>" not in texto
    assert "&lt;" in texto


# --- porcentaje ---


def test_porcentaje_primera_vez_no_avisa():
    watch = Watch("bitcoin", percent=5)

    avisos, estado = revisar({"bitcoin": 60000}, [watch], {})

    assert avisos == []
    assert estado["bitcoin"] == "%60000"


def test_porcentaje_avisa_al_subir():
    watch = Watch("bitcoin", percent=5)

    avisos, estado = revisar({"bitcoin": 63000}, [watch], {"bitcoin": "%60000"})

    assert len(avisos) == 1
    assert avisos[0].estado == ALTO
    assert avisos[0].percent == pytest.approx(5.0)
    assert avisos[0].threshold == 60000
    assert estado["bitcoin"] == "%63000"


def test_porcentaje_avisa_al_bajar():
    watch = Watch("bitcoin", percent=5)

    avisos, _ = revisar({"bitcoin": 56000}, [watch], {"bitcoin": "%60000"})

    assert avisos[0].estado == BAJO
    assert avisos[0].percent == pytest.approx(-6.6667, abs=0.001)


def test_porcentaje_no_avisa_si_se_queda_corto():
    watch = Watch("bitcoin", percent=5)

    avisos, estado = revisar({"bitcoin": 62000}, [watch], {"bitcoin": "%60000"})

    assert avisos == []
    # la referencia no se mueve: si no, nunca acumularia hasta el 5%
    assert estado["bitcoin"] == "%60000"


def test_porcentaje_acumula_hasta_saltar():
    watch = Watch("bitcoin", percent=5)
    estado = {"bitcoin": "%60000"}

    for precio in (61000, 62000, 62500):
        avisos, estado = revisar({"bitcoin": precio}, [watch], estado)
        assert avisos == []

    avisos, estado = revisar({"bitcoin": 63500}, [watch], estado)

    assert len(avisos) == 1
    assert estado["bitcoin"] == "%63500"


def test_porcentaje_la_referencia_se_mueve_con_cada_aviso():
    # una subida larga avisa por tramos, no una sola vez
    watch = Watch("bitcoin", percent=5)
    estado = {"bitcoin": "%60000"}

    avisos, estado = revisar({"bitcoin": 63000}, [watch], estado)
    assert len(avisos) == 1

    avisos, estado = revisar({"bitcoin": 66200}, [watch], estado)
    assert len(avisos) == 1
    assert avisos[0].threshold == 63000


def test_porcentaje_ignora_un_estado_de_otro_formato():
    # si antes era bitcoin:1000 el estado guardado es "63000", sin el %
    watch = Watch("bitcoin", percent=5)

    avisos, estado = revisar({"bitcoin": 63000}, [watch], {"bitcoin": "63000"})

    assert avisos == []
    assert estado["bitcoin"] == "%63000"


def test_formatear_porcentaje():
    from crypto_tracker.avisos.alerts import Alert

    alerta = Alert("bitcoin", 63000.0, 60000.0, ALTO, percent=5.0)
    texto = formatear(alerta, "eur")

    assert "5.00%" in texto
    assert "63.000,00" in texto
    assert "60.000,00" in texto


# --- varios avisos juntos ---


def test_varios_uno_solo_va_tal_cual():
    from crypto_tracker.avisos.alerts import Alert, formatear_varios

    alerta = Alert("bitcoin", 63000.0, 60000.0, ALTO)

    assert formatear_varios([alerta], "eur") == formatear(alerta, "eur")


def test_varios_se_juntan_con_cabecera():
    from crypto_tracker.avisos.alerts import Alert, formatear_varios

    alertas = [
        Alert("bitcoin", 63000.0, 60000.0, ALTO),
        Alert("ethereum", 2800.0, 3000.0, BAJO),
    ]

    texto = formatear_varios(alertas, "eur")

    assert texto.startswith("<b>2 avisos</b>")
    assert "Bitcoin" in texto
    assert "Ethereum" in texto


def test_varios_no_pasan_del_limite_de_telegram():
    from crypto_tracker.avisos.alerts import Alert, formatear_varios
    from crypto_tracker.nucleo.telegram import MAX_LENGTH

    muchos = [Alert(f"cripto-{i}", 1234.56, 1200.0, ALTO) for i in range(40)]

    assert len(formatear_varios(muchos, "eur")) < MAX_LENGTH


# --- sparkline ---


def test_sparkline_sube():
    from crypto_tracker.avisos.alerts import sparkline

    linea = sparkline([1, 2, 3, 4, 5])

    assert linea[0] == "▁"
    assert linea[-1] == "█"
    assert len(linea) == 5


def test_sparkline_baja():
    from crypto_tracker.avisos.alerts import sparkline

    linea = sparkline([5, 4, 3, 2, 1])

    assert linea[0] == "█"
    assert linea[-1] == "▁"


def test_sparkline_todo_igual():
    from crypto_tracker.avisos.alerts import sparkline

    # sin rango no se puede escalar, sale plano y no revienta
    assert sparkline([100, 100, 100]) == "▅▅▅"


def test_sparkline_pocos_datos():
    from crypto_tracker.avisos.alerts import sparkline

    assert sparkline([]) == ""
    assert sparkline([100]) == ""


def test_sparkline_respeta_las_proporciones():
    from crypto_tracker.avisos.alerts import sparkline

    # el del medio esta justo a medio camino
    linea = sparkline([0, 50, 100])

    assert linea[0] == "▁"
    assert linea[1] == "▅"
    assert linea[2] == "█"


# --- historico por telegram ---


def test_historico_con_datos():
    from crypto_tracker.avisos.alerts import formatear_historico

    texto = formatear_historico("bitcoin", [60000.0, 58000.0, 63000.0], "eur", 24)

    assert "Bitcoin" in texto
    assert "24 h" in texto
    assert "63.000,00" in texto  # ahora
    assert "58.000,00" in texto  # minimo
    assert "+5.00%" in texto
    assert "<code>" in texto


def test_historico_largo_cabe_en_el_movil():
    from crypto_tracker.avisos.alerts import BARRAS_MOVIL, formatear_historico

    # un dia entero cada 5 minutos
    precios = [60000.0 + i for i in range(288)]
    texto = formatear_historico("bitcoin", precios, "eur", 24)
    linea = texto.split("<code>")[1].split("</code>")[0]

    assert len(linea) == BARRAS_MOVIL


def test_historico_escapa_html():
    from crypto_tracker.avisos.alerts import formatear_historico

    texto = formatear_historico("<b>hack</b>", [1.0, 2.0], "eur", 24)

    assert "<b>hack</b>" not in texto


def test_muestrear_guarda_primero_y_ultimo():
    from crypto_tracker.avisos.alerts import muestrear

    puntos = muestrear(list(range(100)), 5)

    assert len(puntos) == 5
    assert puntos[0] == 0
    assert puntos[-1] == 99


def test_muestrear_pocos_datos_los_deja_igual():
    from crypto_tracker.avisos.alerts import muestrear

    assert muestrear([1, 2, 3], 24) == [1, 2, 3]


def test_resumen_con_otro_titulo():
    texto = formatear_resumen([("bitcoin", 63000.0, 1.0)], "eur", titulo="Hola")

    assert texto.startswith("Hola\n")


def test_historico_avisa_desde_cuando_hay_datos():
    from datetime import datetime

    from crypto_tracker.avisos.alerts import formatear_historico

    desde = datetime(2026, 9, 28, 10, 30).astimezone()
    texto = formatear_historico("bitcoin", [1.0, 2.0], "eur", 720, desde=desde)

    assert "últimos 30 días" in texto
    assert "Solo tengo precios desde el 28/09 a las 10:30" in texto


def test_historico_sin_desde_no_dice_nada():
    from crypto_tracker.avisos.alerts import formatear_historico

    assert "Solo tengo" not in formatear_historico("bitcoin", [1.0, 2.0], "eur", 24)


# --- siguiente aviso en el resumen ---


def test_resumen_con_el_siguiente_aviso():
    from crypto_tracker.avisos.alerts import formatear_resumen

    texto = formatear_resumen(
        [("bitcoin", 63000.0, 1.0)], "eur", proximos={"bitcoin": (64000.0, 63000.0)}
    )

    assert "<i>↑ €64.000,00 (+1.59%) · ↓ €63.000,00 (+0.00%)</i>" in texto


def test_resumen_con_un_solo_lado():
    from crypto_tracker.avisos.alerts import formatear_resumen

    texto = formatear_resumen(
        [("ethereum", 2500.0, None)], "eur", proximos={"ethereum": (4000.0, None)}
    )

    assert "<i>↑ €4.000,00 (+60.00%)</i>" in texto
    assert "↓" not in texto


def test_resumen_sin_proximos_como_antes():
    from crypto_tracker.avisos.alerts import formatear_resumen

    lineas = [("bitcoin", 63000.0, 1.0)]

    assert formatear_resumen(lineas, "eur") == formatear_resumen(
        lineas, "eur", proximos={"bitcoin": (None, None)}
    )
    assert "<i>" not in formatear_resumen(lineas, "eur")


@pytest.mark.parametrize("proximo", [(0.1030, 0.0970), (0.30, 0.25)])
def test_resumen_si_ya_paso_el_objetivo(proximo):
    from crypto_tracker.avisos.alerts import formatear_resumen

    texto = formatear_resumen(
        [("cardano", 0.2173, None)], "eur", proximos={"cardano": proximo}
    )

    assert "te llega en el próximo ciclo" in texto
    assert "↑" not in texto


# --- la variacion de 24 h en los avisos ---


@pytest.mark.parametrize(
    "aviso",
    [
        Alert("bitcoin", 64100.0, 64000.0, ALTO),  # paso o rango
        Alert("bitcoin", 63000.0, 60000.0, ALTO, percent=5.0),
        Alert("bitcoin", 55000.0, 60000.0, BAJO, percent=-8.3, minutos=60),
        Alert("bitcoin", 70100.0, 70000.0, ALTO, puntual=True),
    ],
)
def test_todos_los_avisos_llevan_las_24h(aviso):
    from dataclasses import replace

    texto = formatear(replace(aviso, variacion_24h=3.2), "eur")

    assert "<i>En 24 h: 🔺 +3.20%</i>" in texto


def test_la_variacion_de_24h_bajando():
    aviso = Alert("bitcoin", 62900.0, 63000.0, BAJO, variacion_24h=-4.5)

    assert "En 24 h: 🔻 -4.50%" in formatear(aviso, "eur")


def test_sin_historico_no_sale_la_linea():
    assert "24 h" not in formatear(Alert("bitcoin", 64100.0, 64000.0, ALTO), "eur")


def test_lo_que_falta_para_el_maximo_va_tras_las_24h():
    aviso = Alert("bitcoin", 80000.0, 79000.0, ALTO, variacion_24h=2.0, falta_maximo=25)

    texto = formatear(aviso, "eur")

    assert texto.endswith(
        "<i>En 24 h: 🔺 +2.00%</i>\n<i>Le falta +25.00% para su máximo histórico</i>"
    )


def test_en_maximos_lo_celebra():
    aviso = Alert("bitcoin", 105000.0, 100000.0, ALTO, falta_maximo=0)

    assert "🎉 <i>Está en su máximo histórico</i>" in formatear(aviso, "eur")


def test_ath_de_varias_dice_hace_cuanto():
    ahora = datetime(2026, 10, 20, tzinfo=timezone.utc)
    marzo = datetime(2026, 3, 14, tzinfo=timezone.utc)
    maximos = [
        Maximo("bitcoin", 75000.0, 100000.0, marzo),
        Maximo("solana", 250.0, 250.0, ahora),
    ]

    texto = formatear_maximos(maximos, [], "eur", ahora)

    assert "<b>Bitcoin</b>  €100.000,00 <i>(hace 7 meses)</i>  +33.33%" in texto
    assert "<b>Solana</b>  €250,00 <i>(hoy)</i>  🎉 en máximos" in texto


def test_sin_maximo_no_sale_la_linea():
    assert "histórico" not in formatear(Alert("bitcoin", 64100.0, 64000.0, ALTO), "eur")


def test_la_alerta_puntual_sigue_cerrando_el_mensaje():
    aviso = Alert("bitcoin", 70100.0, 70000.0, ALTO, puntual=True, variacion_24h=1.0)

    assert formatear(aviso, "eur").endswith("ya la he quitado.</i>")


def test_la_de_siempre_no_dice_que_la_ha_quitado():
    aviso = Alert("bitcoin", 70100.0, 70000.0, ALTO, puntual=True, repite=True)

    assert "quitado" not in formatear(aviso, "eur")
    assert "sigue puesta" in formatear(aviso, "eur")


# --- alertas de la cartera entera ---


def test_aviso_de_la_cartera():
    aviso = Alert("cartera", 5120.0, 5000.0, ALTO, puntual=True)

    texto = formatear(aviso, "eur")

    assert texto.startswith("🚀 <b>Tu cartera</b> ha subido de €5.000,00\n")
    assert "Ahora vale <b>€5.120,00</b>" in texto
    assert "Precio actual" not in texto


def test_alertas_con_la_barra_de_la_cartera():
    alertas = [
        Puntual(1, "cartera", 5000.0, True),
        Puntual(2, "cartera", 2000.0, False),
    ]

    texto = formatear_puntuales(alertas, "eur", {"cartera": 3480.0})

    assert "\n      <code>▓▓▓▓▓▓░░░░</code> 69%\n" in texto
    assert texto.count("▓") == 6  # la de bajar no lleva


def test_la_barra_no_se_llena_hasta_llegar():
    texto = formatear_puntuales(
        [Puntual(1, "cartera", 5000.0, True)], "eur", {"cartera": 4990.0}
    )

    assert "<code>▓▓▓▓▓▓▓▓▓░</code> 99%" in texto


def test_alertas_con_cuanto_llevan_puestas():
    creada = datetime(2026, 10, 1, 12, 0, tzinfo=timezone.utc)
    ahora = datetime(2026, 10, 4, 18, 0, tzinfo=timezone.utc)
    alertas = [Puntual(1, "bitcoin", 70000.0, True, creada=creada)]

    texto = formatear_puntuales(alertas, "eur", ahora=ahora)

    assert "🕐 <i>puesta hace 3 días</i>" in texto


def test_alertas_de_antes_sin_fecha():
    texto = formatear_puntuales([Puntual(1, "bitcoin", 70000.0, True)], "eur")

    assert "puesta" not in texto


def test_alertas_sin_precio_sin_barra():
    texto = formatear_puntuales([Puntual(1, "cartera", 5000.0, True)], "eur")

    assert "▓" not in texto and "░" not in texto


def test_crear_alerta_de_la_cartera_con_la_barra():
    texto = formatear_puntual(Puntual(1, "cartera", 5000.0, True), 1250.0, "eur")

    assert texto.endswith("\n<code>▓▓░░░░░░░░</code> 25% del camino")


def test_crear_alerta_de_la_cartera():
    alerta = Puntual(1, "cartera", 4500.0, sube=False)

    texto = formatear_puntual(alerta, 5000.0, "eur")

    assert "cuando <b>tu cartera</b> baje a <b>€4.500,00</b>" in texto
    assert "Ahora vale €5.000,00" in texto


def test_lista_con_la_cartera():
    texto = formatear_puntuales([Puntual(2, "cartera", 6000.0, sube=True)], "eur")

    assert "<code>2</code>  <b>Tu cartera</b> 🔺 €6.000,00" in texto


def test_lista_con_lo_que_falta():
    alertas = [
        Puntual(1, "bitcoin", 70000.0, sube=True),
        Puntual(2, "solana", 100.0, sube=False),
        Puntual(3, "cartera", 6000.0, sube=True),
    ]

    texto = formatear_puntuales(
        alertas, "eur", {"bitcoin": 62500.0, "solana": 125.0, "cartera": 5000.0}
    )

    assert "€70.000,00  <i>(falta +12.00%)</i>" in texto
    assert "€100,00  <i>(falta -20.00%)</i>" in texto
    assert "€6.000,00  <i>(falta +20.00%)</i>" in texto


def test_lista_dice_como_quitarlas_todas():
    una = [Puntual(1, "bitcoin", 70000.0, sube=True)]
    dos = una + [Puntual(2, "solana", 100.0, sube=False)]

    assert "/quitar todas" not in formatear_puntuales(una, "eur")
    assert "Para quitar una: /quitar 1 · todas: /quitar todas" in formatear_puntuales(
        dos, "eur"
    )


def test_lista_con_una_que_ya_ha_llegado():
    alertas = [Puntual(1, "bitcoin", 70000.0, sube=True)]

    texto = formatear_puntuales(alertas, "eur", {"bitcoin": 70100.0})

    assert "ya ha llegado, te aviso en el próximo ciclo" in texto


def test_lista_sin_precio_de_alguna():
    alertas = [
        Puntual(1, "bitcoin", 70000.0, sube=True),
        Puntual(2, "solana", 100.0, sube=False),
    ]

    texto = formatear_puntuales(alertas, "eur", {"bitcoin": 62500.0})

    assert "(falta +12.00%)" in texto
    assert texto.count("falta") == 1  # la de solana sale, pero sin nada


# --- /precio ---


def test_precio_con_variacion():
    texto = formatear_precio("bitcoin-cash", 0.1234, -3.5, "eur")

    assert texto == "💰 <b>Bitcoin Cash</b>  €0,1234\n🔻 -3.50% en 24 h"


def test_precio_sin_variacion():
    texto = formatear_precio("bitcoin", 62000.0, None, "usd")

    assert texto.startswith("💰 <b>Bitcoin</b>  $62.000,00\n")
    assert "Sin datos de las últimas 24 h" in texto


# --- numeros ---


@pytest.mark.parametrize(
    "valor, esperado",
    [
        (63000, "63.000,00"),
        (1, "1,00"),
        (0.3421, "0,3421"),  # lo de antes no cambia
        (0.05, "0,0500"),
        (0.00001234, "0,00001234"),  # un SHIB salia como 0,0000
        (0.00002, "0,00002"),  # sin ceros de relleno al final
        (0, "0,0000"),
        (-0.00002, "-0,00002"),
    ],
)
def test_num(valor, esperado):
    assert _num(valor) == esperado


def test_aviso_de_una_cripto_de_centimos():
    aviso = Alert("shiba-inu", 0.00001290, 0.00001234, ALTO, percent=4.54)

    texto = formatear(aviso, "eur")

    assert "De €0,00001234 a <b>€0,0000129</b>" in texto


def test_formatear_precio_con_la_semana():
    texto = formatear_precio("bitcoin", 62000.0, None, "eur", -4.25)

    assert "Sin datos de las últimas 24 h" in texto
    assert "🔻 -4.25% en 7 días" in texto


def test_precio_con_barritas_de_24h():
    dia = [100.0, 101.0, 102.0, 103.0, 104.0, 105.0]

    texto = formatear_precio("bitcoin", 105.0, 5.0, "eur", dia=dia)

    assert texto.endswith("\n<code>▁▂▄▅▇█</code> <i>24 h</i>")


def test_precio_sin_barritas_con_pocos_puntos():
    texto = formatear_precio("bitcoin", 105.0, 5.0, "eur", dia=[100.0] * 5)

    assert "<code>" not in texto


def test_venta_de_algo_que_salio_gratis_no_da_porcentaje():
    texto = formatear_venta("bitcoin", 0.01, None, "eur", cobrado=600.0, ganancia=600.0)

    assert "Le sacas +€600,00. Lo de todas" in texto
