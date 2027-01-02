"""Tests de la página del panel."""

import re
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.puntuales import Puntual
from crypto_tracker.indicadores import macd as macd_
from crypto_tracker.informes import panel
from crypto_tracker.informes.panel_html import _importe, movimientos, pagina
from crypto_tracker.nucleo.config import Posicion, Watch

AHORA = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
# Los colores van con su nombre para daltónicos al lado, que se enseña al elegirlo.
VERDE = '<span class="si-normal">verde</span><span class="si-daltonico">azul</span>'
ROJO = '<span class="si-normal">rojo</span><span class="si-daltonico">naranja</span>'

COPIA = '<button class="precio-copia" type="button" title="Copiar">'


def _panel(**cambios):
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)], {"bitcoin": 60000.0}, {}, {}
    )
    datos = {
        "moneda": "eur",
        "filas": filas,
        "vigiladas": [],
        "alertas": [],
        "serie": [],
        "actualizado": AHORA - timedelta(minutes=2),
    }
    datos.update(cambios)
    return panel.Panel(**datos)


def test_sale_el_total_y_lo_ganado():
    html = pagina(_panel(), AHORA, parado=False)

    assert "€6.000,00" in html
    assert "€1.000,00</span> · +20,00 %" in html
    assert "Actualizado <time" in html
    assert ">hace 2 min</time>" in html


def test_el_total_sale_en_la_pestana():
    html = pagina(_panel(total_antes=5000.0), AHORA, parado=False)

    assert "<title>€6.000,00 · +20,00 %</title>" in html


def test_lo_de_24_h_tambien_en_dinero():
    html = pagina(_panel(total_antes=6400.0), AHORA, parado=False)

    assert 'data-k="cambio"><span class="dinero">-€400,00</span> · -6,25 %' in html


def test_lo_de_24_h_en_dinero_lleva_el_mas():
    html = pagina(_panel(total_antes=5000.0), AHORA, parado=False)

    assert 'data-k="cambio">+<span class="dinero">€1.000,00</span> · +20,00 %' in html


def test_la_pestana_sin_24h_lleva_solo_el_total():
    html = pagina(_panel(), AHORA, parado=False)

    assert "<title>€6.000,00</title>" in html


def test_la_pestana_sin_cartera():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert "<title>Tu cartera · CryptoPriceTracker</title>" in html


def test_las_cifras_van_marcadas_para_poder_ocultarlas():
    html = pagina(_panel(), AHORA, parado=False)

    assert (
        '<p class="total" data-k="total"><span class="dinero">€6.000'
        '<span class="total__cent">,00</span></span>' in html
    )
    assert '<span class="dinero">0,1</span>' in html
    assert 'class="ojo"' in html
    # Los porcentajes no dicen cuánto tienes: se quedan a la vista.
    assert '<span class="dinero">+20' not in html


@pytest.mark.parametrize(
    "precio, sale", [(60000.0, "0,10000 BTC"), (2.0, "3.000,00000 BTC")]
)
def test_el_total_se_puede_ver_en_bitcoin(precio, sale):
    html = pagina(_panel(serie_btc=[(AHORA, 1.0), (AHORA, precio)]), AHORA, False)

    assert f'data-k="total" data-en-btc="{sale}"><button class="total__cambia"' in html
    assert f'<strong data-en-btc="{sale}">' in html
    assert "<dt><kbd>B</kbd></dt>" in html


def test_con_muy_poco_el_total_en_bitcoin_lleva_mas_decimales():
    html = pagina(_panel(serie_btc=[(AHORA, 60_000_000.0)]), AHORA, False)

    assert 'data-en-btc="0,00010000 BTC"' in html


def test_sin_el_precio_de_bitcoin_el_total_no_se_toca():
    for serie in ([], [(AHORA, 0.0)]):
        assert 'class="total__cambia"' not in pagina(
            _panel(serie_btc=serie), AHORA, False
        )


def test_el_icono_va_en_verde_si_sube_en_el_dia():
    html = pagina(_panel(total_antes=5000.0), AHORA, parado=False)

    assert '<link rel="icon" href="data:image/svg+xml,' in html
    assert "%230f9f6e" in html


def test_se_puede_instalar_como_app():
    from crypto_tracker.informes.panel_html import MANIFIESTO

    html = pagina(_panel(), AHORA, parado=False)

    assert '<link rel="manifest" href="manifest.webmanifest">' in html
    assert '<link rel="apple-touch-icon" href="icono-180.png">' in html
    assert MANIFIESTO["display"] == "standalone"
    assert [i["src"] for i in MANIFIESTO["icons"]] == ["icono-192.png", "icono-512.png"]


def test_la_app_instalada_abre_con_la_clave():
    from crypto_tracker.informes.panel_html import ANTES, manifiesto

    assert manifiesto("/manifest.webmanifest")["start_url"] == "./"
    assert manifiesto("/manifest.webmanifest?clave=a b&otro=1")["start_url"] == (
        "./?clave=a+b"
    )
    assert "'manifest.webmanifest' + location.search" in ANTES


def test_el_fondo_se_tine_con_el_miedo_del_mercado():
    from datetime import date

    from crypto_tracker.indicadores.miedo import Indice
    from crypto_tracker.informes.panel_html import matiz

    html = pagina(_panel(miedo=Indice(20, "Fear", date(2026, 11, 28))), AHORA, False)

    assert '<body class="con-animo" style="--animo:28">' in html
    assert "Mercado: 😟 Miedo · 20/100" in html
    assert (matiz(0), matiz(50), matiz(100)) == (0, 70, 140)


def test_el_fondo_se_tine_con_como_va_hoy_la_cartera():
    html = pagina(_panel(total_antes=6250.0), AHORA, parado=False)
    assert '<body class="dia-baja" style="--dia:' in html


def test_con_miedo_y_un_dia_movido_van_los_dos_en_el_fondo():
    from datetime import date

    from crypto_tracker.indicadores.miedo import Indice

    miedo = Indice(20, "Fear", date(2026, 11, 28))
    html = pagina(_panel(miedo=miedo, total_antes=5000.0), AHORA, False)

    assert '<body class="con-animo dia-sube" style="--animo:28;--dia:' in html


def test_sin_miedo_el_fondo_de_siempre():
    html = pagina(_panel(), AHORA, parado=False)

    assert "<body>" in html
    assert 'class="animo"' not in html


def test_la_pagina_compartida_no_lleva_dinero():
    from crypto_tracker.informes.panel_html import pagina_compartida

    serie = [(AHORA - timedelta(days=1), 5800.0), (AHORA, 6000.0)]
    html = pagina_compartida(
        _panel(total_antes=5000.0, serie=serie), AHORA + timedelta(hours=24)
    )

    assert "€" not in html
    # Ni el total, ni lo ganado, ni el precio, ni la cantidad (el CSS aparte).
    cuerpo = html.split("<body", 1)[1]
    for cifra in ("6.000", "1.000", "60.000", 'class="dinero"'):
        assert cifra not in cuerpo
    assert ">+20,00 %</p>" in html  # desde la compra
    assert "+3,45 %" in html  # la semana
    assert "caduca el" in html
    assert '<meta name="robots" content="noindex">' in html
    assert "<script" not in html


def test_la_pagina_compartida_con_su_vista_previa():
    from crypto_tracker.informes.panel_html import pagina_compartida

    html = pagina_compartida(
        _panel(total_antes=5800.0),
        AHORA + timedelta(hours=24),
        "https://mi-panel.example/ver.png?pase=1.ab&x=<y>",
    )

    cabeza = html.split("</head>", 1)[0]
    assert (
        '<meta property="og:title" content="Una cartera: +20,00 % desde que compró">'
        in cabeza
    )
    assert (
        '<meta property="og:description" content="+3,45 % en 24 h · 1 cripto · '
        'Solo porcentajes, sin dinero">' in cabeza
    )
    assert (
        '<meta property="og:image" content="https://mi-panel.example/ver.png?'
        'pase=1.ab&amp;x=&lt;y&gt;">' in cabeza
    )
    assert '<meta property="og:image:width" content="1080">' in cabeza
    assert '<meta name="twitter:card" content="summary_large_image">' in cabeza
    assert "€" not in cabeza


def test_sin_imagen_la_vista_previa_va_solo_con_texto():
    from crypto_tracker.informes.panel_html import pagina_compartida, vista_previa

    html = pagina_compartida(_panel(filas=[]), AHORA + timedelta(hours=24))

    assert 'property="og:title" content="Una cartera"' in html
    assert "og:image" not in html
    assert "twitter:card" not in html
    assert vista_previa(_panel(filas=[])) == (
        "Una cartera",
        "Solo porcentajes, sin dinero",
    )


def test_vista_previa_sin_lo_que_costo_va_con_las_24_h():
    from crypto_tracker.informes.panel_html import vista_previa

    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1), Posicion("solana", 1)],
        {"bitcoin": 60000.0, "solana": 100.0},
        {},
        {},
    )

    titulo, linea = vista_previa(_panel(filas=filas, total_antes=5000.0))

    assert titulo == "Una cartera: +22,00 % en 24 h"
    assert linea == "2 criptos · Solo porcentajes, sin dinero"


def test_el_icono_va_en_rojo_si_baja_en_el_dia():
    assert "%23e0445a" in pagina(_panel(total_antes=7000.0), AHORA, parado=False)


def test_sin_dato_de_24h_el_icono_es_neutro():
    assert "%236d4aff" in pagina(_panel(), AHORA, parado=False)


def test_la_barra_del_movil_toma_el_fondo_de_cada_modo():
    html = pagina(_panel(), AHORA, parado=False)

    # Tienen que ser los --fondo del CSS, si no la barra no casa con la página.
    assert 'content="#f4f1fb" media="(prefers-color-scheme: light)"' in html
    assert 'content="#0d0b16" media="(prefers-color-scheme: dark)"' in html
    assert "--fondo: #f4f1fb;" in html
    assert "--fondo: #0d0b16;" in html


def test_al_pasar_el_raton_sale_la_hora_exacta():
    html = pagina(_panel(), AHORA, parado=False)

    local = (AHORA - timedelta(minutes=2)).astimezone()
    assert f'title="viernes {local:%d/%m} a las {local:%H:%M:%S}"' in html
    assert f'<span class="estado__hora"> · {local:%d/%m %H:%M}</span>' in html


def test_sin_precios_no_hay_hora_que_enseñar():
    html = pagina(_panel(actualizado=None), AHORA, parado=False)

    assert "todavía sin precios" in html
    assert "<time" not in html


def test_con_varias_criptos_hay_fila_de_total():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("ethereum", 1.0, 1500.0)],
        {"bitcoin": 60000.0, "ethereum": 2000.0},
        {},
        {},
    )

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert 'class="fila fila--total"' in html
    assert '<small>invertido <span class="dinero">€6.500,00</span></small>' in html
    assert 'ganancia"><span class="dinero">€1.500,00</span><small>+23,08 %' in html


def test_con_una_sola_cripto_no_hay_total():
    assert 'class="fila fila--total"' not in pagina(_panel(), AHORA, parado=False)


def test_los_atajos_del_icono_van_a_tarjetas_que_existen():
    from crypto_tracker.informes.panel_html import manifiesto

    sin_clave = manifiesto("/manifest.webmanifest")["shortcuts"]
    con_clave = manifiesto("/manifest.webmanifest?clave=a b")["shortcuts"]

    assert [a["url"] for a in sin_clave] == [
        "./#t-cartera",
        "./#t-alertas",
        "./#t-fechas",
    ]
    assert con_clave[0]["url"] == "./?clave=a+b#t-cartera"
    html = pagina(_panel(), AHORA, parado=False)
    for atajo in sin_clave[:2]:
        assert f'id="{atajo["url"].split("#")[1]}"' in html


def test_la_barra_y_la_seleccion_van_con_el_color_del_panel():
    html = pagina(_panel(), AHORA, parado=False)

    assert "scrollbar-color: var(--barra) transparent;" in html
    assert "background: color-mix(in srgb, var(--acento) 32%, transparent);" in html
    # La de Safari, que no entiende scrollbar-color.
    assert "::-webkit-scrollbar-thumb {" in html


def test_al_imprimir_quita_los_botones():
    html = pagina(_panel(), AHORA, parado=False)

    imprimir = html[html.index("@media print") :]
    assert (
        ".ojo, .copiar, .campana, .tema, .simulador, .repetir, .png, .tramos, "
        ".ordenes {\n"
        "    display: none;" in imprimir
    )


def test_el_boton_de_imprimir():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="imprimir" type="button">imprimir o guardar en PDF<' in html
    assert "closest('.imprimir')) return print()" in html
    assert "addEventListener('beforeprint'" in html
    assert "addEventListener('afterprint'" in html
    papel = html[html.index("@media print") :]
    for boton in (".lupa", ".tele", ".elegir", ".abrir", ".pie__botones"):
        assert boton in papel[: papel.index(".buscador {")]


def test_la_grafica_dice_su_tramo_y_marca_el_boton():
    serie = [(AHORA - timedelta(days=d), 6000.0 + d) for d in (30, 15, 0)]

    html = pagina(_panel(serie=serie, tramo="30d"), AHORA, parado=False)

    assert "Los últimos 30 días" in html
    assert 'data-tramo="30d" aria-pressed="true">30 d<' in html
    assert 'data-tramo="7d" aria-pressed="false">7 d<' in html


def test_sin_precios_tambien_se_puede_cambiar_de_tramo():
    html = pagina(_panel(tramo="24h"), AHORA, parado=False)

    assert "Las últimas 24 h" in html
    assert 'data-tramo="90d"' in html


def test_ultimos_movimientos_con_el_color_de_cada_uno():
    recientes = [
        panel.Reciente("bitcoin", "venta", 0.01, 70000.0, AHORA, -10.0),
        panel.Reciente("solana", "compra", 2, 100.0, AHORA, -5.0),
    ]

    html = pagina(_panel(recientes=recientes), AHORA, parado=False)

    assert "Tus últimos movimientos" in html
    assert "Venta de Bitcoin" in html
    # Bajar después de vender es acertar: en verde.
    assert 'num--sube">-10,00 %<small>desde que vendiste' in html
    assert 'num--baja">-5,00 %<small>desde la compra' in html
    assert '<span class="dinero">0,01</span> a' in html


def test_sin_movimientos_no_sale_la_tarjeta():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Tus últimos movimientos" not in html


def test_cada_cripto_trae_su_detalle_cerrado():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 62000.0, 60000.0]},
    )

    html = pagina(_panel(filas=filas, tramo="30d"), AHORA, parado=False)

    assert 'aria-expanded="false" aria-controls="d-bitcoin"' in html
    assert '<li class="detalle-cripto" id="d-bitcoin" hidden>' in html
    assert f"<dt>Tu precio medio</dt><dd>{COPIA}€50.000,00</button></dd>" in html
    assert '<dd class="num--sube">+20,00 %</dd>' in html
    assert (
        f"<dt>Máximo</dt><dd>{COPIA}€62.000,00</button></dd>"
        "<small>en los últimos 30 días</small>" in html
    )
    assert 'class="detalle__medio"' in html


def test_el_detalle_trae_sus_velas_y_el_boton_para_verlas():
    # Cada 15 minutos y bajando: así cada vela tiene cuerpo, y en rojo.
    serie = [
        (AHORA - timedelta(minutes=15 * m), 60000.0 + m * 10)
        for m in range(4 * 48, 0, -1)
    ]
    velas = panel.velas_detalle(serie, 48)
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [p for _, p in serie]},
        {"bitcoin": velas},
    )

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert html.count('<g class="vela vela--') == len(velas)
    assert '<g class="vela vela--sube"' not in html
    assert 'data-vista="velas" aria-pressed="false">Velas</button>' in html
    assert "panel-vista" in html  # se recuerda


def test_el_detalle_lleva_las_medias():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, None)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 62000.0, 60000.0, 61000.0]},
    )
    medias = {
        "bitcoin": [
            panel.Media(7, [None, 59000.0, 60000.0, 61000.0]),
            panel.Media(30, [40000.0, 40000.0, 40000.0, 40000.0]),
        ]
    }

    html = pagina(_panel(filas=filas, medias=medias), AHORA, parado=False)

    # La de 30 queda muy lejos: no se dibuja, pero dice cuánto vale.
    assert html.count("<polyline class=") == 1
    assert '<polyline class="detalle__media detalle__media--7"' in html
    assert "media de 7 días <b>€61.000,00</b></span>" in html
    assert "media de 30 días <b>€40.000,00</b> (no cabe en la gráfica)" in html
    assert 'class="ver-medias" type="button" aria-pressed="true"' in html


def test_sin_velas_no_sale_el_boton():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 62000.0, 60000.0]},
    )

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert 'class="detalle__velas"' not in html
    assert 'class="vista"' not in html


def test_donde_esta_la_cartera():
    from crypto_tracker.inversion.herencia import Linea, sitios

    lista = sitios(
        [
            Linea("bitcoin", 0.1, 6000.0, "Ledger del cajón"),
            Linea("ethereum", 1, 3000.0, "Binance"),
            Linea("solana", 5, 1000.0, None),
        ]
    )

    html = pagina(_panel(sitios=lista), AHORA, parado=False)

    assert "Dónde está <span>· 30,0 % en exchanges</span>" in html
    assert html.count('class="sitios__trozo') == 3
    assert '<li class="sitio sitio--monedero">' in html
    assert "🔐 Ledger<small>Bitcoin</small>" in html
    assert '<b>60,0 %</b><span class="dinero">€6.000,00</span></span>' in html
    assert "<code>/herencia btc Ledger</code>" in html  # falta la de solana


def test_sin_nada_apuntado_no_sale_donde_esta():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'class="sitios"' not in html


def test_tus_tesis_en_el_panel():
    from crypto_tracker.inversion.tesis import Tesis, en_curso

    t = Tesis(3, "solana", "el ETF lo va a subir", 100.0, AHORA - timedelta(days=10))
    lista = en_curso([t], {"solana": 120.0}, AHORA)

    html = pagina(_panel(tesis=lista, aciertos=(2, 3)), AHORA, parado=False)

    assert 'id="t-tesis" data-tarjeta="tesis"' in html
    assert "<q>el ETF lo va a subir</q>" in html
    assert '<span class="pastilla pastilla--sube">+20,00 %</span>' in html
    assert "faltan 20 días" in html
    assert 'style="--hecho:0.333"' in html
    assert "Aciertas 2 de 3" in html


def test_sin_tesis_no_sale_la_tarjeta():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'id="t-tesis"' not in html


def test_la_tesis_se_escapa():
    from crypto_tracker.inversion.tesis import Tesis, en_curso

    t = Tesis(1, "bitcoin", "<script>x</script>", 1.0, AHORA)
    html = pagina(_panel(tesis=en_curso([t], {}, AHORA)), AHORA, parado=False)

    assert "<q>&lt;script&gt;x&lt;/script&gt;</q>" in html


def test_la_grafica_se_dibuja_y_cambia_de_tramo_sin_saltar():
    html = pagina(_panel(), AHORA, parado=False)

    assert "if (que === 'tramo') antesTramo = trazos();" in html
    assert "morfar(antesTramo);" in html
    # Con menos movimiento pedido, ni se dibuja ni se transforma.
    assert "if (!svg || !antes || quieto()) return dibujar();" in html
    assert "if (!corte || quieto()) return;" in html


def test_el_brillo_del_borde_solo_con_raton_y_sin_reduced_motion():
    html = pagina(_panel(), AHORA, parado=False)

    assert "@media (hover: hover) and (pointer: fine) {\n  .tarjeta::after" in html
    assert "  .tarjeta::after, .cabecera::after { display: none; }\n}" in html
    assert "matchMedia('(hover: hover) and (pointer: fine)').matches" in html


def test_el_boton_png_lleva_solo_porcentajes():
    serie = [(AHORA - timedelta(days=d), 6000.0 + (30 - d) * 10) for d in (30, 15, 0)]

    html = pagina(_panel(serie=serie, tramo="30d"), AHORA, parado=False)

    boton = html[html.index('<button class="png"') :]
    boton = boton[: boton.index("</button>")]
    assert 'data-titulo="Mi cartera · los últimos 30 días"' in boton
    assert 'data-cambio="+5,00 %"' in boton
    assert 'data-color="--sube"' in boton
    assert 'data-archivo="cartera-30d-2026-11-20.png"' in boton
    assert "€" not in boton


def test_el_png_de_una_cripto_no_lleva_lo_tuyo():
    fila = panel.Fila(
        "bitcoin", 2, 66000.0, 132000.0, 90000.0, 1.0, 100, larga=[60000.0, 66000.0]
    )

    html = pagina(_panel(filas=[fila], tramo="30d"), AHORA, parado=False)

    detalle = html[html.index('id="d-bitcoin"') :]
    boton = detalle[detalle.index('<button class="png"') :]
    boton = boton[: boton.index("</button>")]
    assert 'data-titulo="Bitcoin · los últimos 30 días"' in boton
    assert 'data-cambio="+10,00 %"' in boton
    assert 'data-precio="€66.000,00"' in boton
    assert 'data-archivo="bitcoin-2026-11-20.png"' in boton
    # Ni lo que tienes ni lo que te costó.
    assert "132.000" not in boton and "45.000" not in boton
    assert "querySelectorAll('.detalle__medio, .detalle__raya')" in html


def test_sin_grafica_no_hay_boton_png():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="png"' not in html


def _predicciones():
    from crypto_tracker.curiosidades.prediccion import Prediccion, en_juego, marcador

    abierta = Prediccion(
        1, "bitcoin", AHORA, AHORA + timedelta(days=2, hours=3), 60000.0, 66000.0
    )
    cerrada = Prediccion(
        2, "bitcoin", AHORA, AHORA - timedelta(days=5), 60000.0, 63000.0, 62000.0
    )
    return {
        "predicciones": en_juego([abierta, cerrada], {"bitcoin": 62000.0}),
        "ultima_prediccion": cerrada,
        "marcador": marcador([cerrada]),
    }


def test_tu_prediccion_en_el_panel():
    html = pagina(_panel(**_predicciones()), AHORA, parado=False)

    assert 'id="t-prediccion"' in html
    assert "quedan 2 días" in html
    assert "<dt>Dijiste</dt><dd>€66.000,00</dd>" in html
    assert "<dt>Ahora</dt><dd>€62.000,00</dd>" in html
    assert '<dd class="num--sube">+6,45 %</dd>' in html
    assert "De momento va hacia donde dijiste" in html
    assert "✅ La última, de Bitcoin: dijiste €63.000,00 y quedó en €62.000,00" in html
    assert "Aciertas hacia dónde va 1 de 1" in html
    # Sola, a todo lo ancho.
    assert (
        'class="tarjeta seccion tarjeta--ancha" style="--i:6" id="t-prediccion"' in html
    )


def test_tesis_y_prediccion_van_a_medias():
    from crypto_tracker.inversion.tesis import Tesis, en_curso

    tesis = en_curso([Tesis(1, "solana", "sube", 100.0, AHORA)], {}, AHORA)

    html = pagina(_panel(tesis=tesis, **_predicciones()), AHORA, parado=False)

    assert 'class="tarjeta seccion" style="--i:6" id="t-tesis"' in html
    assert 'class="tarjeta seccion" style="--i:6" id="t-prediccion"' in html


def test_sin_prediccion_esta_semana_pero_con_marcador():
    datos = _predicciones()
    datos["predicciones"] = []

    html = pagina(_panel(**datos), AHORA, parado=False)

    assert "Esta semana no has dicho nada" in html
    assert "<code>/prediccion btc 70000</code>" in html


def test_sin_predicciones_no_sale():
    assert 'id="t-prediccion"' not in pagina(_panel(), AHORA, parado=False)


def test_detalle_sin_coste_ni_precios_del_tramo():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1)], {"bitcoin": 60000.0}, {}, {}
    )

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert "Aún no hay precios de este tramo." in html
    assert "Tu precio medio" not in html


def test_lo_que_vigilo_con_su_rsi():
    vigiladas = [
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60000.0, 1.0, rsi=74.6),
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, 1.0, rsi=48.0),
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'pastilla--caliente pastilla--rsi">RSI 75 · sobrecompra<' in html
    assert 'pastilla--neutro pastilla--rsi">RSI 48<' in html
    # Sin días bastantes, sin pastilla.
    assert html.count('pastilla--rsi"') == 2


def test_la_cascada_de_lo_que_ha_movido_la_cartera():
    t0 = AHORA - timedelta(days=7)
    apilada = [
        (t0, {"bitcoin": 1000.0, "ethereum": 500.0, "solana": 200.0}),
        (AHORA, {"bitcoin": 1100.0, "ethereum": 450.0, "solana": 230.0}),
    ]

    html = pagina(_panel(apilada=apilada, tramo="7d"), AHORA, parado=False)

    assert "Qué ha movido la cartera · 7 d" in html
    assert 'id="t-cascada"' in html
    assert "lo que más ha empujado hacia ahí es Bitcoin" in " ".join(html.split())
    # Antes, tres escalones y ahora, por ese orden.
    pasos = html.split('class="cascada__paso cascada__paso--')[1:]
    assert [x.split('"')[0] for x in pasos] == [
        "total",
        "sube",
        "sube",
        "baja",
        "total",
    ]
    assert "<b>Hace 7 d</b>" in pasos[0]
    assert "<b>BTC</b>" in pasos[1]
    assert '<small class="num--sube">+5,9 pts</small>' in pasos[1]
    assert '<small class="num--baja">-2,9 pts</small>' in pasos[3]
    # El dinero, tapable con el ojo.
    assert '<small>+<span class="dinero">' in pasos[1]
    assert "<b>Ahora</b>" in pasos[4]


def _mapa():
    from crypto_tracker.indicadores.horas import Mapa

    celdas = {(d, h): 0.1 for d in range(7) for h in range(24)}
    celdas[(1, 3)] = -0.8
    celdas[(4, 18)] = 0.4
    del celdas[(6, 23)]
    return Mapa(celdas, 85)


def test_el_mapa_de_cuando_suele_estar_mas_barata():
    html = pagina(_panel(mapa_horas=_mapa(), mapa_de="bitcoin"), AHORA, parado=False)
    plano = " ".join(html.split())

    assert "Cuándo suele estar más barata · Bitcoin" in html
    assert 'id="t-mapa"' in html
    assert (
        'más barata <b class="mapa__barata">los martes a las 3:00</b> (-0,80 % '
        "sobre su día) y más cara "
        '<b class="mapa__cara">los viernes a las 18:00</b> (+0,40 %)' in plano
    )
    assert "<code>/horas bitcoin</code>, con los 85 días" in plano
    # Siete filas de 24 y la de las horas encima.
    assert html.count('class="mapa__fila"') == 7
    assert html.count('class="mapa__celda ') == 7 * 24
    cuerpo = html.split("<body", 1)[1]
    assert cuerpo.count("mapa__celda--vacia") == 1
    assert cuerpo.count("mapa__celda--punta") == 2
    assert 'style="--f:1.00;--i:3" title="Martes a las 3:00: -0,80 % sobre su día"' in (
        html
    )
    assert "<b>X</b>" in html  # el miércoles, para no repetir la M


def test_el_mapa_marca_la_hora_de_ahora():
    from datetime import datetime

    ahora = datetime(2026, 12, 8, 3, 30).astimezone()  # un martes a las 3

    html = pagina(_panel(mapa_horas=_mapa(), mapa_de="bitcoin"), ahora, parado=False)

    assert html.split("<body", 1)[1].count("mapa__celda--ahora") == 1
    assert "mapa__celda--barata mapa__celda--punta mapa__celda--ahora" in html


def test_sin_dias_bastantes_no_hay_mapa():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'class="mapa"' not in html


def _riesgo(sharpe=1.37, btc=0.8, cuantas=2):
    from crypto_tracker.inversion.riesgo import Riesgo
    from crypto_tracker.inversion.sharpe import Sharpe

    s = Sharpe(sharpe, 12.5, 55.0, 90, "bueno", 2.1) if sharpe is not None else None
    b = Sharpe(btc, 5.0, 45.0, 90, "flojo", 1.0) if btc is not None else None
    return panel.RiesgoPanel(
        s, b, Riesgo(1000.0, "bitcoin", 72.0, 1.7, cuantas, None, None)
    )


def test_la_tarjeta_de_riesgo():
    html = pagina(_panel(riesgo=_riesgo()), AHORA, parado=False)
    plano = " ".join(html.split())

    assert "Riesgo · 90 d" in html
    assert 'id="t-riesgo"' in html
    assert 'riesgo__cifra--sube">1,37</b><small>bueno · mejor que bitcoin (0,80)' in (
        plano
    )
    assert 'riesgo__cifra--sube">2,10</b>' in plano
    assert ">55,0 %</b><small>y ha ido +12,50 % en 90 días</small>" in plano
    assert "Bitcoin · 72,0 %" in plano
    assert 'style="--peso:72.0"' in html
    assert "si cae un 20 %, tu cartera cae un 14,4 %; es como tener 1,7" in plano


def test_riesgo_con_el_calmar():
    from dataclasses import replace
    from datetime import date

    from crypto_tracker.inversion.calmar import Calmar

    calmar = Calmar(18.0, -12.0, date(2026, 10, 1), date(2026, 10, 9), 90)
    r = replace(_riesgo(), calmar=calmar)
    plano = " ".join(pagina(_panel(riesgo=r), AHORA, parado=False).split())

    assert 'Calmar</span><b class="riesgo__cifra riesgo__cifra--sube">1,50</b>' in plano
    assert "ganas más de lo que has llegado a caer (un 12,0 %)" in plano
    assert "Calmar</span>" not in pagina(_panel(riesgo=_riesgo()), AHORA, parado=False)


def test_riesgo_con_un_dia_malo():
    from dataclasses import replace

    from crypto_tracker.inversion.riesgo import DiaMalo

    r = _riesgo()
    sin = pagina(_panel(riesgo=r), AHORA, parado=False)
    r = replace(r, reparto=replace(r.reparto, malo=DiaMalo(-4.25, -6.1, 88)))
    plano = " ".join(pagina(_panel(riesgo=r), AHORA, parado=False).split())

    assert "Un día malo" not in sin
    assert 'Un día malo</span><b class="riesgo__cifra riesgo__cifra--baja">' in plano
    # El dinero, tapable con el ojo.
    assert 'unos <span class="dinero">€42,50</span>; cuando toca' in plano
    assert "de media un 6,1 %" in plano


def test_riesgo_sin_sharpe_y_con_una_sola():
    html = pagina(
        _panel(riesgo=_riesgo(sharpe=None, btc=None, cuantas=1)), AHORA, parado=False
    )
    plano = " ".join(html.split())

    assert "hace falta un mes de días seguidos" in plano
    assert "Sortino" not in plano
    assert "todo lo que tienes: lo que haga, lo hace tu cartera" in plano


def test_riesgo_peor_que_bitcoin_y_en_negativo():
    html = pagina(_panel(riesgo=_riesgo(sharpe=-0.4, btc=0.8)), AHORA, parado=False)

    assert 'riesgo__cifra--baja">-0,40</b><small>bueno · peor que bitcoin' in html


def _abanico():
    from datetime import date

    calendario = [
        panel.Dia(
            date(2026, 11, 20) - timedelta(days=59 - i), 6000.0 + 50 * (i % 2), None
        )
        for i in range(60)
    ]
    return panel.abanico(calendario, 6000.0)


def test_la_tarjeta_del_abanico():
    a = _abanico()
    html = pagina(_panel(abanico=a), AHORA, parado=False)
    plano = " ".join(html.split())

    assert "Dentro de 30 días" in html
    assert 'data-tarjeta="abanico"' in html
    assert 'class="abanico__casi"' in html
    assert 'class="abanico__probable"' in html
    abajo, arriba = a.futuro.probable
    assert (
        f'2 de cada 3 veces</span> <b class="num">entre <span class="dinero">'
        f'{_importe(abajo, "eur")}</span> y <span class="dinero">'
        f"{_importe(arriba, 'eur')}</span>" in plano
    )
    # El abanico acaba 30 días después del último cierre.
    assert "<span>22/10</span><span>hoy</span> <span>20/12</span>" in plano
    assert "con 59 días" in plano


def test_sin_dias_no_hay_abanico():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'id="t-abanico"' not in html


def _equilibrio(*posiciones, precios):
    filas, _ = panel.filas_cartera(list(posiciones), precios, {}, {})
    return panel.equilibrio(filas)


def test_la_tarjeta_para_dejar_de_perder():
    e = _equilibrio(
        Posicion("bitcoin", 0.1, 5000.0),
        Posicion("solana", 10.0, 3000.0),
        precios={"bitcoin": 60000.0, "solana": 150.0},
    )
    html = pagina(_panel(equilibrio=e), AHORA, parado=False)
    plano = " ".join(html.split())

    assert "Para dejar de perder" in html
    assert 'data-tarjeta="equilibrio"' in html
    # Solana va primero, a mitad de camino de lo que le costó.
    assert 'equilibrio__fila--baja" style="--hecho:50.0"><b>Solana</b>' in plano
    assert "sale sin perder a €300,00 · hoy €150,00" in plano
    assert "le falta un 100,0 %" in plano
    assert "ya gana: podría bajar un 16,7 %" in plano
    # Metió 8.000 y vale 7.500: todo junto tiene que subir un 6,7 %.
    assert "Todo junto tendría que subir un 6,7 %" in plano


def test_dejar_de_perder_dice_a_cuanto_dobla_y_la_mitad():
    e = _equilibrio(
        Posicion("bitcoin", 0.1, 5000.0),
        Posicion("solana", 10.0, 3000.0),
        precios={"bitcoin": 60000.0, "solana": 150.0},
    )
    plano = " ".join(pagina(_panel(equilibrio=e), AHORA, parado=False).split())

    # Solana costó a 300: dobla a 600, un 300 % sobre los 150 de hoy.
    assert (
        "<span>dobla a €600,00 (+300,0 %)</span> · "
        "<span>ya ha perdido más de la mitad</span>"
    ) in plano
    # Bitcoin a 60.000 y le salió a 50.000: ni doblado ni a la mitad.
    assert (
        "<span>dobla a €100.000,00 (+66,7 %)</span> · "
        "<span>la mitad a €25.000,00 (−58,3 %)</span>"
    ) in plano
    # Metió 8.000 y vale 7.500: doblar es llegar a 16.000.
    assert (
        "Para doblarlo todo, un 113,3 % más; perderías la mitad si baja un 46,7 %."
    ) in plano


def test_dejar_de_perder_sin_doble_en_las_estables():
    e = _equilibrio(Posicion("tether", 500.0, 500.0), precios={"tether": 1.0})
    plano = " ".join(pagina(_panel(equilibrio=e), AHORA, parado=False).split())

    assert "dobla a" not in plano
    assert "Para doblarlo todo, un 100,0 % más" in plano


def test_la_tarjeta_salir_gratis():
    posiciones = [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10.0, 3000.0)]
    lista = panel.gratis(posiciones, [], {"bitcoin": 60000.0, "solana": 150.0})
    html = pagina(_panel(gratis=lista), AHORA, parado=False)
    plano = " ".join(html.split())

    assert 'data-tarjeta="gratis"' in html
    assert "Salir gratis" in html
    # Vendiendo 0,0834 a 60.000 saca los 5.000 y le queda 1.000.
    assert "vende un 83,3 %" in plano
    assert (
        '<span class="dinero">0,08333334</span> para sacar '
        '<span class="dinero">€5.000,00</span> y te quedan '
        '<span class="dinero">€1.000,00</span> gratis'
    ) in plano
    # Solana entera da 1.500 de 3.000: hace falta que se doble.
    assert "aún no: le falta un 100,0 %" in plano
    assert 'equilibrio__fila--baja" style="--hecho:50.0"><b>Solana</b>' in plano
    assert "a €300,00 llegaría" in plano


def test_salir_gratis_cuando_ya_lo_sacaste():
    from crypto_tracker.inversion.gratis import Gratis

    html = pagina(
        _panel(gratis=[Gratis("bitcoin", 0.1, 60000.0, -200.0)]), AHORA, parado=False
    )

    assert "ya te sale gratis" in html


def test_sin_lo_que_metiste_no_hay_tarjeta_gratis():
    assert 'id="t-gratis"' not in pagina(_panel(), AHORA, parado=False)


def test_la_tarjeta_de_la_fantasma():
    from crypto_tracker.inversion import fantasma

    f = fantasma.nueva(1000.0, AHORA, 50000.0)
    f = fantasma.comprar(f, "solana", 400.0, 100.0)
    datos = panel.fantasma(f, {"solana": 150.0, "bitcoin": 45000.0})
    html = pagina(_panel(fantasma=datos), AHORA, parado=False)
    plano = " ".join(html.split())

    assert 'data-tarjeta="fantasma"' in html
    assert "Tu cartera fantasma" in html
    assert (
        '<b class="num">€1.200,00</b> <span class="num num--sube">+20,00 %</span>'
        in (plano)
    )
    assert "Le ganas a no hacer nada con bitcoin." in plano
    assert "€600,00 · +50,00 %" in plano
    assert "con 1 operación" in plano


def test_sin_fantasma_no_hay_tarjeta():
    assert 'id="t-fantasma"' not in pagina(_panel(), AHORA, parado=False)


def test_la_tarjeta_lo_que_cuesta_salirse():
    from datetime import date

    inicio = date(2026, 10, 1)
    dias, p = [], 100.0
    for i in range(40):
        p *= 1.10 if i in (5, 20) else 0.995
        dias.append((inicio + timedelta(days=i), p))
    s = panel.salirse("bitcoin", dias)
    html = pagina(_panel(salirse=s), AHORA, parado=False)
    plano = " ".join(html.split())

    assert 'data-tarjeta="salirse"' in html
    assert "Lo que cuesta salirse" in html
    assert "Bitcoin desde el 01/10/2026" in plano
    assert f"Perderte solo 2 días de {s.dias.dias} te habría costado" in plano
    assert "<li><span>06/10/26</span>" in plano
    assert 'salirse__fila--sube"' in plano and 'salirse__fila--baja"' in plano


def test_en_un_monitor_grande_tres_columnas():
    from crypto_tracker.informes.panel_html import pagina_compartida

    html = pagina(_panel(), AHORA, parado=False)

    ancho = html[html.index("@media (min-width: 1500px)") :][:400]
    assert "repeat(3, minmax(0, 1fr))" in ancho
    assert "grid-auto-flow: dense" in ancho
    assert '<main class="panel">' in html
    # La compartida tiene tres tarjetas: se queda como estaba.
    assert 'class="panel panel--enlace"' in pagina_compartida(_panel(), AHORA)


def test_el_fondo_cambia_con_la_hora():
    html = pagina(_panel(), AHORA, parado=False)

    # Antes de pintar, para que no se vea cambiar, y otra vez en cada refresco.
    cabeza, resto = html.split("<style>", 1)
    assert "ponerHora(new Date());" in cabeza
    assert "ponerHora(new Date());" in resto
    for hora in ("amanecer", "atardecer", "noche"):
        assert f':root[data-hora="{hora}"]' in resto


def _contra(real, btc, fuera=0):
    from crypto_tracker.inversion.vsbtc import Contra

    return Contra(real, btc, 0.02, 3, fuera, AHORA - timedelta(days=90))


def _de_kelly(ganadas, perdidas, gana=20.0, pierde=10.0):
    from crypto_tracker.inversion.kelly import Kelly

    k = Kelly(ganadas, perdidas, gana, pierde)
    html = pagina(_panel(kelly=k), AHORA, False)
    return html.split('id="t-kelly"')[1].split("</section>")[0]


def test_la_tarjeta_de_kelly():
    trozo = _de_kelly(3, 2)

    # 60 % de acierto ganando el doble de lo que pierdes: 40 %, y la mitad, 20.
    assert "Un <b>20,0 %</b> de tu dinero" in trozo
    assert "3 de 5 ventas con ganancia" in trozo
    assert 'style="width:60.0%"' in trozo
    assert "+20,00 %</b> de media cuando ganas" in " ".join(trozo.split())
    assert "-10,00 %</b> de media cuando pierdes" in " ".join(trozo.split())
    assert "da un 40,0 %" in trozo


def test_kelly_sin_perder_o_sin_ganar():
    sin_perder = _de_kelly(5, 0, pierde=0.0)
    sin_ganar = _de_kelly(0, 5, gana=0.0)

    assert "No has perdido en ninguna" in sin_perder
    assert "cuando pierdes" not in sin_perder
    assert "No metas nada" in sin_ganar and "cuando ganas" not in sin_ganar
    assert 'id="t-kelly"' not in pagina(_panel(), AHORA, False)


def test_la_tarjeta_contra_bitcoin():
    html = pagina(_panel(contra_btc=_contra(1500.0, 1000.0, 1)), AHORA, False)

    trozo = html.split('id="t-contrabtc"')[1].split("</section>")[0]
    assert "Le ganas a bitcoin por" in trozo
    assert "€500,00" in trozo and "(+50,00 %)" in trozo
    assert '--hecho:100.0"><span>Lo que compraste' in trozo
    assert '--hecho:66.7"><span>Todo en bitcoin' in trozo
    assert "1 movimiento no cuenta" in trozo
    # Con el 👁 también se tapa.
    assert '<span class="dinero">0,02</span> BTC' in trozo


def test_contra_bitcoin_perdiendo_o_empatando():
    pierde = pagina(_panel(contra_btc=_contra(800.0, 1000.0)), AHORA, False)
    igual = pagina(_panel(contra_btc=_contra(1000.0, 1000.001)), AHORA, False)

    assert "Bitcoin te gana por" in pierde and "(-20,00 %)" in pierde
    assert "Vas <b>igual que bitcoin</b>" in igual
    assert 'id="t-contrabtc"' not in pagina(_panel(), AHORA, False)


def _inflacion(vale, subida=3.0):
    from crypto_tracker.inversion.inflacion import Inflacion

    desde = AHORA - timedelta(days=400)
    return Inflacion(vale, 1000.0, 1030.0, subida, desde, date(2026, 10, 1), 0)


def test_la_tarjeta_contra_la_inflacion():
    gana = pagina(_panel(inflacion=_inflacion(1545.0)), AHORA, False)
    pierde = pagina(_panel(inflacion=_inflacion(515.0)), AHORA, False)
    igual = pagina(_panel(inflacion=_inflacion(1030.0)), AHORA, False)

    trozo = gana.split('id="t-inflacion"')[1].split("</section>")[0]
    assert '<b class="num--sube">50,0 % más</b>' in trozo
    assert "han\n  subido un 3,0 %" in trozo
    assert "hasta 10/2026" in trozo
    assert '<b class="num--baja">50,0 % menos</b>' in pierde
    assert "<b>justo igual</b>" in igual
    bajan = pagina(_panel(inflacion=_inflacion(515.0, -0.8)), AHORA, False)
    assert "bajado un 0,8 %" in bajan
    assert 'id="t-inflacion"' not in pagina(_panel(), AHORA, False)


def test_la_tarjeta_que_dia_va_mejor():
    hoy = AHORA.astimezone().date()
    dias = []
    for i in range(40, 0, -1):
        dia = hoy - timedelta(days=i)
        dias.append((dia, 110.0 if dia.weekday() == 0 else 100.0))

    html = pagina(_panel(semana=panel.semana("bitcoin", dias, hoy)), AHORA, False)

    trozo = html.split('id="t-semana"')[1].split("</section>")[0]
    assert "Qué día va mejor" in trozo
    assert "<b>lunes</b> y el que peor,\n  el <b>martes</b>" in trozo
    assert trozo.count('<li class="metes__mes') == 7
    assert trozo.count('"metes__mes metes__mes--este"') == 1
    assert "+10,00 %" in trozo and "-9,09 %" in trozo
    assert "En fin de semana se mueve <b>menos</b>: un 0,0 % al día" in trozo


def test_la_semana_sin_moverse_no_divide_entre_cero():
    hoy = AHORA.astimezone().date()
    dias = [(hoy - timedelta(days=i), 100.0) for i in range(40, 0, -1)]

    html = pagina(_panel(semana=panel.semana("bitcoin", dias, hoy)), AHORA, False)

    assert 'id="t-semana"' in html
    assert "se mueve <b>más o menos igual</b>" in html
    assert 'id="t-semana"' not in pagina(_panel(), AHORA, False)


def test_sin_dias_no_hay_tarjeta_de_salirse():
    assert 'id="t-salirse"' not in pagina(_panel(), AHORA, parado=False)


def test_cuenta_atras_en_nochevieja():
    tarde = datetime(2026, 12, 31, 21, 15, 30).astimezone()

    html = pagina(_panel(), tarde, parado=False)

    hasta = datetime(2027, 1, 1).astimezone().timestamp() * 1000
    assert f'<p class="cuenta" data-hasta="{hasta:.0f}" data-nuevo="2027">' in html
    assert '🎆 Faltan <b class="cuenta__reloj">02:44:30</b> para 2027' in html


def test_sin_cuenta_atras_otros_dias():
    assert 'class="cuenta"' not in pagina(_panel(), AHORA, parado=False)


def test_raya_de_lo_leido_y_volver_arriba():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<div class="leido" aria-hidden="true"><span></span></div>' in html
    assert 'class="arriba" type="button" aria-label="Volver arriba"' in html
    # Fuera de la tele y del papel.
    assert ".en-tele .leido, .en-tele .arriba," in html
    assert ".leido, .arriba { display: none; }" in html


def test_dejar_de_perder_cuando_ya_ganas_y_falta_una():
    e = _equilibrio(
        Posicion("bitcoin", 0.1, 5000.0),
        Posicion("pepe", 1000.0),
        precios={"bitcoin": 60000.0, "pepe": 0.01},
    )
    plano = " ".join(pagina(_panel(equilibrio=e), AHORA, parado=False).split())

    assert "Todo junto" not in plano
    assert "No sé lo que te costó Pepe, así que no sale." in plano


def test_dejar_de_perder_con_una_estable_justo_en_lo_que_costo():
    e = _equilibrio(Posicion("tether", 500.0, 500.0), precios={"tether": 1.0})
    plano = " ".join(pagina(_panel(equilibrio=e), AHORA, parado=False).split())

    assert "justo en lo que le costó" in plano
    assert "-0,0" not in plano


def test_dejar_de_perder_todo_en_verde():
    e = _equilibrio(Posicion("bitcoin", 0.1, 5000.0), precios={"bitcoin": 60000.0})
    plano = " ".join(pagina(_panel(equilibrio=e), AHORA, parado=False).split())

    assert "Todo junto ya ganas: podría bajar un 16,7 % y seguirías sin perder." in (
        plano
    )


def test_sin_lo_que_costo_no_hay_tarjeta_para_dejar_de_perder():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'id="t-equilibrio"' not in html


def _lotes(*vivos, ganancia=2000.0, hacienda=380.0):
    from crypto_tracker.hacienda.lotes import Lotes

    return [
        panel.LotesPanel(Lotes("bitcoin", list(vivos), 60000.0), ganancia, hacienda)
    ]


def _vivo(cantidad, coste, dias):
    from crypto_tracker.hacienda.lotes import Vivo

    cuando = AHORA - timedelta(days=dias) if dias is not None else None
    return Vivo(cantidad, coste, cuando, cantidad * 60000.0)


def test_la_tarjeta_si_vendieras_hoy():
    lotes = _lotes(_vivo(0.1, 3000.0, 300), _vivo(0.1, 7000.0, 10))
    plano = " ".join(pagina(_panel(lotes=lotes), AHORA, parado=False).split())

    assert "Si vendieras hoy" in plano
    assert 'data-tarjeta="lotes"' in plano
    assert "2 compras · 1 en verde · 1 en rojo" in plano
    # Cada trozo ocupa lo que pesa, y el primero es el que sale.
    assert 'lotes__trozo--sube" style="flex-grow:500"' in plano
    assert 'lotes__trozo--baja" style="flex-grow:500"' in plano
    assert "Sale primero la compra del 24/01/2026, que va +100,00 %" in plano
    assert 'vendiéndola entera, <span class="dinero">€2.000,00</span>' in plano
    assert 'y a Hacienda <span class="dinero">€380,00</span>' in plano


def test_si_vendieras_con_perdida_y_lo_del_env():
    lotes = _lotes(_vivo(0.1, 8000.0, None), ganancia=-2000.0, hacienda=-380.0)
    plano = " ".join(pagina(_panel(lotes=lotes), AHORA, parado=False).split())

    assert "Todo es lo del .env, que va -25,00 %" in plano
    assert 'pagarías <span class="dinero">€380,00</span> menos a Hacienda' in plano
    # Con una sola, ni verdes ni rojos ni cuál sale primero.
    assert "<small>1 compra</small>" in plano


def test_si_vendieras_con_perdida_sin_nada_ganado_este_año():
    lotes = _lotes(_vivo(0.1, 8000.0, 30), ganancia=-2000.0, hacienda=0.0)
    plano = " ".join(pagina(_panel(lotes=lotes), AHORA, parado=False).split())

    assert "Todo de una compra, que va -25,00 %" in plano
    assert "y nada a Hacienda." in plano
    assert "0,0000" not in plano


def test_si_vendieras_sin_hacienda_ni_coste():
    lotes = _lotes(_vivo(0.1, None, 5), ganancia=None, hacienda=None)
    plano = " ".join(pagina(_panel(lotes=lotes), AHORA, parado=False).split())

    assert "no sé lo que te costó todo" in plano
    assert "lotes__trozo--neutro" in plano
    assert "Hacienda <span" not in plano


def test_muchas_compras_van_juntas_al_final():
    lotes = _lotes(*[_vivo(0.01, 500.0, d) for d in range(12, 0, -1)])
    html = pagina(_panel(lotes=lotes), AHORA, parado=False)

    assert html.count('class="lotes__trozo ') == 9
    assert 'title="y 4 compras más"' in html


def test_ahorrar_dice_lo_mismo_que_compensar():
    from crypto_tracker.hacienda.compensar import Compensacion, Venta

    c = Compensacion(
        2026, 1000.0, [Venta("ethereum", 0.3, 400.0, 2000.0, False)], ["solana"], 1
    )
    plano = " ".join(pagina(_panel(ahorrar=c), AHORA, parado=False).split())

    assert 'id="t-ahorrar"' in plano
    assert '<b><span class="dinero">€76,00</span></b> menos a Hacienda' in plano
    assert 'vende <span class="dinero">0,3</span> a €2.000,00' in plano
    assert '<span class="dinero">-€400,00</span><small>de pérdida' in plano
    assert 'Seguirías tributando por <span class="dinero">€600,00</span>' in plano
    assert "De Solana me falta el precio" in plano
    assert "No cuento 1 venta de este año" in plano


def test_sin_nada_que_ahorrar_no_sale_la_tarjeta():
    assert 'id="t-ahorrar"' not in pagina(_panel(), AHORA, parado=False)


@pytest.mark.parametrize(
    "clave",
    [
        "abanico",
        "equilibrio",
        "lotes",
        "ahorrar",
        "plan",
        "historia",
        "dura",
        "proxima",
        "compras",
        "dominio",
    ],
)
def test_las_tarjetas_nuevas_se_pliegan(clave):
    from crypto_tracker.informes.panel_html import CSS

    assert f'[data-plegadas~="{clave}"] [data-tarjeta="{clave}"]' in CSS


def test_la_calculadora_del_plan_abre_con_tu_meta():
    from crypto_tracker.informes.panel_html import datos_plan

    p = _panel(meta=10000.0)
    html = pagina(p, AHORA, parado=False)

    assert datos_plan(p) == {
        "simbolo": "€",
        "inicio": 6000.0,
        "meta": 10000.0,
        "max_meses": 1200,
    }
    assert "¿Cuándo llegas?" in html
    assert 'data-plan-campo="meta" min="1"' in html
    assert 'value="10000"' in html


def test_sin_cartera_no_hay_calculadora_del_plan():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert "data-plan=" not in html


def _compras_panel(dias_precios=60, indice=20):
    from crypto_tracker.indicadores.miedo import Indice
    from crypto_tracker.inversion.movimientos import Movimiento

    movs = [
        Movimiento(i, "bitcoin", "compra", 0.01, coste, None, AHORA - timedelta(i))
        for i, coste in ((10, 500.0), (20, 700.0), (30, 550.0))
    ]
    serie = [(AHORA - timedelta(d), 60000.0) for d in range(dias_precios, -1, -1)]
    indices = [
        Indice(indice, "Extreme Fear", (AHORA - timedelta(i)).date())
        for i in (10, 20, 30)
    ]
    return panel.compras(movs, {"bitcoin": serie}, indices, {"bitcoin": 60000.0})


def test_la_tarjeta_que_tal_compras():
    plano = " ".join(
        pagina(_panel(compras=_compras_panel()), AHORA, parado=False).split()
    )

    assert "Qué tal compras" in plano
    assert 'id="t-compras"' in plano
    # 1.750 por lo que a la media serían 1.800: un 2,78 % menos.
    assert 'riesgo__cifra--sube">+2,78 %</b>' in plano
    assert "pagaste un 2,8 % menos que un día cualquiera · 2 de 3 más baratas" in plano
    assert "😟 Con miedo</b><small>índice medio 20 en 3 compras</small>" in plano
    assert "😱 Miedo extremo <b>3</b>" in plano
    assert "👉 Tienes buen ojo" in plano
    assert "👉 Compras sobre todo con miedo" in plano


def test_que_tal_compras_sin_precios_alrededor():
    c = _compras_panel(dias_precios=0)
    plano = " ".join(pagina(_panel(compras=c), AHORA, parado=False).split())

    assert "Contra los días de alrededor" not in plano
    assert "Con qué humor compras" in plano


def test_sin_compras_no_hay_tarjeta_que_tal_compras():
    assert 'id="t-compras"' not in pagina(_panel(), AHORA, parado=False)


def _emociones_panel(*filas, sin=0):
    """(ánimo, lado, veces, cambio)"""
    from crypto_tracker.inversion.emocion import Emociones, Grupo

    grupos = {"compra": [], "venta": []}
    for animo, lado, veces, cambio in filas:
        grupos[lado].append(Grupo(animo, veces, cambio))
    return Emociones(grupos["compra"], grupos["venta"], sin)


def test_la_tarjeta_de_tus_emociones():
    e = _emociones_panel(
        ("miedo", "compra", 3, 20.0),
        ("fomo", "compra", 2, -10.0),
        ("miedo", "venta", 1, 5.0),
        sin=4,
    )
    html = " ".join(pagina(_panel(emociones=e), AHORA, parado=False).split())

    assert 'id="t-emociones"' in html
    assert "</span> Miedo</strong><small>3 compras</small>" in html
    # La más grande llega al borde; las demás, en proporción.
    assert 'style="left:50%; width:50.0%"' in html
    assert 'style="right:50%; width:25.0%"' in html
    assert "son con miedo y las peores con FOMO" in html
    # Subió después de venderla: en rojo.
    assert '<small>1 venta</small><span class="num num--baja">+5,00 %' in html
    assert "4 movimientos sin ánimo apuntado" in html


def test_emociones_sin_precios_ni_ventas():
    e = _emociones_panel(("euforia", "compra", 1, None))
    html = pagina(_panel(emociones=e), AHORA, parado=False)

    assert '<span class="num">—</span>' in html
    assert "Ventas, lo que" not in html
    assert "👉 Tus mejores compras" not in html


def test_sin_emociones_no_hay_tarjeta():
    assert 'id="t-emociones"' not in pagina(_panel(), AHORA, parado=False)


def _dominio_panel(n=40, cambio=0.1):
    from crypto_tracker.indicadores.dominancia import Foto

    fotos = [
        Foto(AHORA - timedelta(days=d, hours=1), 60.0 - d * cambio, None, None)
        for d in range(n, -1, -1)
    ]
    return panel.dominio(fotos, AHORA)


def test_la_grafica_de_bitcoin_en_el_mercado():
    plano = " ".join(
        pagina(_panel(dominio=_dominio_panel()), AHORA, parado=False).split()
    )

    assert "Bitcoin en el mercado · 60,0 %" in plano
    assert 'id="t-dominio"' in plano
    assert 'class="dominio__linea"' in plano
    assert ">60,0 %</span>" in plano and ">56,0 %</span>" in plano
    assert "+3,0 puntos</b> en 30 días. 🟠 El dinero vuelve a bitcoin" in plano


def test_bitcoin_en_el_mercado_quieto_o_bajando():
    quieto = pagina(_panel(dominio=_dominio_panel(cambio=0.01)), AHORA, parado=False)
    baja = pagina(_panel(dominio=_dominio_panel(cambio=-0.1)), AHORA, parado=False)

    assert "Ni para un lado ni para otro" in quieto
    assert "🌈 El dinero se va a las altcoins" in baja


def test_sin_una_semana_de_fotos_no_hay_grafica_de_bitcoin():
    html = pagina(_panel(dominio=_dominio_panel(n=4)), AHORA, parado=False)

    assert 'id="t-dominio"' not in html
    # Lo de arriba del todo sigue saliendo.
    assert "del mercado" in html


def test_las_tarjetas_se_mueven_y_el_panel_se_acuerda():
    from crypto_tracker.informes.panel_html import JS, ORDEN

    html = pagina(_panel(), AHORA, parado=False)

    # El asa, en cada tarjeta que se puede plegar, fuera del título.
    secciones = html.count('" data-tarjeta="')
    assert secciones and html.count('class="asa"') == secciones
    assert '<h2><button class="asa"' not in html
    # Lo de volver al orden de siempre, escondido hasta que ordenes.
    assert '<span class="de-siempre" hidden>' in html
    assert f"localStorage.getItem('{ORDEN}')" in JS
    # Tras el refresco, el orden se vuelve a poner.
    assert "ordenar();\n        enganchar();" in JS


def test_la_pagina_compartida_no_trae_asas():
    from crypto_tracker.informes.panel_html import pagina_compartida

    html = pagina_compartida(_panel(), AHORA + timedelta(days=1))

    assert 'class="asa"' not in html


def test_modo_tele():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="tele" type="button"' in html
    assert "<dt><kbd>P</kbd></dt>" in html
    # Fuera de <main>, o cada refresco se llevaría el botón de salir.
    assert html.index("</main>") < html.index('<button class="salir-tele"')
    assert "navigator.wakeLock.request('screen')" in html
    assert "requestFullscreen" in html


def test_en_la_tele_la_grafica_sale_aunque_este_plegada_o_quitada():
    from crypto_tracker.informes.panel_html import CSS

    regla = '[data-plegadas~="grafica"] [data-tarjeta="grafica"]'

    assert f"html:not(.buscando, .en-tele){regla}" in CSS


def test_todas_las_tarjetas_se_pliegan():
    import re
    from pathlib import Path

    from crypto_tracker.informes import panel_html

    # Del código y no de una página: cada una sale solo cuando tiene datos.
    codigo = Path(panel_html.__file__).read_text(encoding="utf-8")
    claves = set(re.findall(r'clave="([a-z]+)"|_plegable\("([a-z]+)"', codigo))
    claves = {a or b for a, b in claves}

    assert "riesgo" in claves and "plan" in claves
    assert claves <= set(panel_html.PLEGABLES)


def test_elegir_que_tarjetas_salen():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="elegir" type="button"' in html
    assert "<dt><kbd>E</kbd></dt>" in html
    # El diálogo va fuera de <main>: el refresco lo cerraría.
    assert html.index("</main>") < html.index('<dialog class="atajos elige"')
    # Antes de pintar: si no, se verían un instante las que has quitado.
    assert html.index("ponerFuera(fuera.split(' '))") < html.index("<style>")
    # Buscando vuelven a salir, como las plegadas.
    assert "html:not(.buscando, .en-tele) [data-tarjeta=" in html


def test_el_modo_compacto_tiene_boton_tecla_y_memoria():
    from crypto_tracker.informes.panel_html import ANTES, COMPACTO, CSS, JS

    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="compacto" type="button" aria-pressed="false"' in html
    assert "<dt><kbd>C</kbd></dt>" in html
    # Antes de pintar, para que no se vea el panel crecer y encogerse.
    assert f"localStorage.getItem('{COMPACTO}')" in ANTES
    assert "else if (tecla === 'c') cambiarCompacto();" in JS
    assert "pintarCompacto();\n        alFinal();" in JS
    assert ":root[data-compacto] .grafica svg { height: 130px; }" in CSS


def test_con_mas_contraste_y_colores_forzados():
    from crypto_tracker.informes.panel_html import CSS

    contraste = CSS.split("@media (prefers-contrast: more) {")[1].split("@media")[0]
    assert "--suave: color-mix(in srgb, var(--texto) 82%, var(--fondo));" in contraste
    assert "body::after { display: none; }" in contraste
    forzados = CSS.split("@media (forced-colors: active) {")[1].split("@media")[0]
    # Las barras de las tarjetas nuevas también, que el dato es su color.
    for clase in (".lotes__trozo", ".equilibrio__barra span", ".plan__trozo"):
        assert clase in forzados
    assert "forced-color-adjust: none;" in forzados


def test_sin_tramo_no_hay_cascada():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'class="cascada"' not in html


def test_la_cinta_de_arriba_con_lo_que_vigilo():
    vigiladas = [
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60000.0, 1.94),
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, -1.5),
        panel.Vigilada("mi-<moneda>", Watch("mi-<moneda>", percent=5), 2.0, 0.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    # Tres no llenan los ocho huecos: van tres veces, y la vuelta dura por las nueve.
    assert 'class="cinta seccion" style="--i:0; --vuelta:45s"' in html
    assert html.count('<li class="cinta__eco" aria-hidden="true">') == 12
    # Va antes que la cabecera, y dos veces: la copia, callada para el lector.
    assert html.index('class="cinta seccion"') < html.index('<header class="cabecera')
    assert html.count('class="cinta__tramo">') == 1
    assert html.count('class="cinta__tramo" aria-hidden="true">') == 1
    assert html.count('<span class="num--sube">▲ +1,94 %</span>') == 6
    assert html.count('<span class="num--baja">▼ -1,50 %</span>') == 6
    assert "<b>BTC</b>" in html
    assert "<b>MI &lt;MONEDA&gt;</b>" in html


def test_la_cinta_lleva_la_rayita_de_24_h():
    vigiladas = [
        panel.Vigilada(
            "bitcoin", Watch("bitcoin", percent=5), 60000.0, 1.94, [59000.0, 60000.0]
        ),
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, -1.5),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    # Entre el precio y el %, y la que no tiene histórico va sin ella.
    assert (
        '<span>€60.000,00</span><svg class="cinta__mini cinta__mini--sube" '
        'viewBox="0 0 44 14"'
    ) in html
    assert '<span>€150,00</span><span class="num--baja">' in html
    assert html.count('class="cinta__area"') == html.count("<b>BTC</b>")


def test_con_una_sola_no_hay_cinta():
    vigiladas = [panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 6.0, 1.0)]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'class="cinta' not in html


def test_la_cinta_se_para_sin_movimiento_y_no_se_imprime():
    html = pagina(_panel(), AHORA, parado=False)

    quieto = html[html.index("@media (prefers-reduced-motion: reduce)") :]
    oculta = ".cinta__tramo[aria-hidden], .cinta__tramo .cinta__eco { display: none; }"
    assert oculta in quieto
    imprimir = html[html.index("@media print") :]
    assert ".cinta { display: none; }" in imprimir
    # El refresco la rehace: tiene que seguir por donde iba.
    assert html.count("seguirCinta();") == 2


def test_lo_que_vigilo_con_su_semaforo():
    from crypto_tracker.indicadores.semaforo import Voto

    votos = [
        Voto("RSI 25", 1, ""),
        Voto("MACD", 1, ""),
        Voto("Medias", 0, ""),
        Voto("Miedo <20>", -1, ""),
    ]
    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            semaforo=panel.Semaforo("verde", votos),
        ),
        panel.Vigilada(
            "solana",
            Watch("solana", percent=5),
            150.0,
            1.0,
            semaforo=panel.Semaforo("rojo", votos),
        ),
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'class="pastilla pastilla--sube pastilla--rsi"' in html
    assert "2 a favor y 1 en contra" in html
    assert "(RSI 25 · MACD · Medias · Miedo &lt;20&gt;)" in html
    assert ">🟢 luz verde</span>" in html
    assert 'pastilla--baja pastilla--rsi" title="Como /semaforo' in html
    assert ">🔴 luz roja</span>" in html
    assert html.count("Como /semaforo") == 2


def test_lo_que_vigilo_con_su_impulso():
    from crypto_tracker.indicadores.impulso import Impulso

    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            impulso=Impulso(["azul", "verde", "verde", "verde"], 59000.0, 60000.0),
        ),
        panel.Vigilada(
            "solana",
            Watch("solana", percent=5),
            150.0,
            1.0,
            impulso=Impulso(["rojo", "azul"], 151.0, 150.0),
        ),
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert (
        '<span class="pastilla pastilla--sube pastilla--rsi" title="Como /impulso: '
        'la media de 13 días y el MACD, 3 días así">🟩 impulso verde</span>' in html
    )
    assert 'pastilla--neutro pastilla--rsi" title="Como /impulso' in html
    assert 'y el MACD, desde hoy">🟦 impulso azul</span>' in html
    assert html.count("Como /impulso") == 2


def test_lo_que_vigilo_con_su_supertrend():
    from crypto_tracker.indicadores.supertrend import Supertrend

    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            supertrend=Supertrend(57000.0, True, 60000.0, None, date(2026, 11, 1), 40),
        ),
        panel.Vigilada(
            "solana",
            Watch("solana", percent=5),
            150.0,
            1.0,
            supertrend=Supertrend(165.0, False, 150.0, None, date(2026, 11, 1), 40),
        ),
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'pastilla--sube pastilla--rsi" title="Como /supertrend: se daría la ' in html
    assert ', a un 5,0 %">↗ supertrend</span>' in html
    assert ', a un 10,0 %">↘ supertrend</span>' in html
    assert html.count("Como /supertrend") == 2


def test_lo_que_vigilo_de_lado_o_con_tendencia():
    from crypto_tracker.indicadores.lateral import Lateral

    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            lateral=Lateral(30.0, -4.0),
        ),
        panel.Vigilada(
            "solana",
            Watch("solana", percent=5),
            150.0,
            1.0,
            lateral=Lateral(70.0, 1.0),
        ),
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert (
        '<span class="pastilla pastilla--baja pastilla--rsi" title="Como /lateral: '
        'choppiness de 30 en 14 días">📏 con tendencia</span>' in html
    )
    assert 'choppiness de 70 en 14 días">↔ de lado</span>' in html
    assert html.count("Como /lateral") == 2


def test_la_cartera_se_ordena_con_botones():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 500.0)],
        {"bitcoin": 60000.0, "solana": 100.0},
        {},
        {},
    )

    html = pagina(_panel(filas=filas, orden="ganancia"), AHORA, parado=False)

    assert 'aria-label="Ordenar por"' in html
    assert 'data-orden="ganancia" aria-pressed="true">Ganancia<' in html
    assert 'data-orden="valor" aria-pressed="false">Valor<' in html


def test_con_una_sola_no_hay_que_ordenar():
    assert 'aria-label="Ordenar por"' not in pagina(_panel(), AHORA, parado=False)


def test_lo_que_vigilo_dice_si_esta_muy_quieta():
    from crypto_tracker.avisos.calma import Calma

    calma = Calma(99.0, 101.0, 2.0, 9.55, 0.03, 0, None, 90)
    v = panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 100.0, 0.1, calma=calma)

    html = pagina(_panel(vigiladas=[v]), AHORA, parado=False)

    assert "🤫 muy quieta</span>" in html
    assert "se ha movido un 2,0 %, y en una semana normal, un 9,6 %" in html
    assert "muy quieta" not in pagina(_panel(), AHORA, parado=False)


def test_lo_que_vigilo_dice_si_se_sale_de_la_banda():
    from crypto_tracker.indicadores.bollinger import Bandas

    def con(ahora):
        bandas = Bandas(110.0, 100.0, 90.0, ahora, 20.0, None, 60)
        v = panel.Vigilada(
            "bitcoin", Watch("bitcoin", percent=5), ahora, 0.1, bandas=bandas
        )
        return pagina(_panel(vigiladas=[v]), AHORA, parado=False)

    assert "🔥 sobre la banda</span>" in con(115.0)
    assert "por encima de la banda alta (€110,00): muy estirada" in con(115.0)
    assert "🧊 bajo la banda</span>" in con(85.0)
    assert "por debajo de la banda baja (€90,00): muy aplastada" in con(85.0)
    assert "la banda</span>" not in pagina(_panel(), AHORA, parado=False)


def test_lo_que_vigilo_se_puede_filtrar():
    cambios = {"bitcoin": 2.0, "ethereum": -1.0, "solana": -3.0, "cardano": 0.5}
    lista = [
        panel.Vigilada(c, Watch(c, percent=5), 100.0, cambio)
        for c, cambio in cambios.items()
    ]

    html = pagina(_panel(vigiladas=lista), AHORA, parado=False)

    assert 'data-filtro="todas" aria-pressed="true">Todas <small>4</small>' in html
    assert 'data-filtro="bajan" aria-pressed="false">Bajan <small>2</small>' in html
    assert "No las tengo <small>3</small>" in html
    assert 'data-sale="todas suben"' in html  # bitcoin, que sí la tienes
    assert html.count('data-sale="todas bajan faltan"') == 2
    pocas = pagina(_panel(vigiladas=lista[:2]), AHORA, parado=False)
    assert 'class="filtros"' not in pocas and "data-sale=" not in pocas


def test_las_alertas_se_pueden_filtrar():
    alertas = [
        panel.Alerta(n, "bitcoin", 100.0 + n, n != 4, 90.0, pausada=n == 3)
        for n in range(1, 5)
    ]

    html = pagina(_panel(alertas=alertas), AHORA, parado=False)

    assert 'class="filtros" data-lista="alertas"' in html
    assert 'data-filtro="alza" aria-pressed="false">Al subir <small>2</small>' in html
    assert html.count('data-sale="todas alza"') == 2
    assert html.count('data-sale="todas paradas"') == 1
    assert "panel-filtro-alertas" in html
    pocas = pagina(_panel(alertas=alertas[:2]), AHORA, parado=False)
    assert 'data-lista="alertas"' not in pocas


def test_lo_que_vigilas_se_ordena_aparte_de_la_cartera():
    from crypto_tracker.nucleo.config import Watch

    vigiladas = [
        panel.Vigilada("solana", Watch("solana", percent=5), 100.0, 1.0),
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60000.0, 3.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas, orden_vigilo="24h"), AHORA, parado=False)

    assert 'data-vigilo="24h" aria-pressed="true">24 h<' in html
    assert 'data-vigilo="tuyo" aria-pressed="false">Tu orden<' in html
    assert html.index('data-pk="v-bitcoin"') < html.index('data-pk="v-solana"')
    una = pagina(_panel(vigiladas=vigiladas[:1]), AHORA, parado=False)
    assert 'class="orden" type="button" data-vigilo' not in una


def test_proximas_fechas_con_lo_que_falta():
    from datetime import date

    hoy = AHORA.astimezone().date()
    fechas = [
        panel.Fecha(hoy, "El resumen de la semana, a las 09:00", "🗓️"),
        panel.Fecha(hoy + timedelta(days=1), "El resumen del mes, a las 09:00", "📆"),
        panel.Fecha(date(2028, 4, 15), "El halving de bitcoin, más o menos", "⛏️"),
    ]

    html = pagina(_panel(fechas=fechas), AHORA, parado=False)

    assert "Próximas fechas" in html
    assert '<span class="num num--listo">Hoy</span>' in html
    assert '<span class="num num--listo">Mañana</span>' in html
    assert f"{(date(2028, 4, 15) - hoy).days}<small>días</small>" in html
    assert "<small>15/04/2028</small>" in html
    # Sin movimientos al lado, a todo el ancho.
    assert 'class="tarjeta seccion tarjeta--ancha" style="--i:6"' in html
    # Del 20/04/2024 al 17/04/2028 hay 1.458 días, y han pasado 944.
    assert "Ciclo del halving</b> <span>65 %</span>" in html
    assert "al 17/04/2028, más o menos:\n    faltan 514 días" in html


def test_el_halving_en_la_lista_lleva_su_barra_y_no_sale_dos_veces():
    fecha = panel.Fecha(
        datetime(2028, 4, 17).date(), "El halving de bitcoin", "⛏️", "halving"
    )

    html = pagina(_panel(fechas=[fecha]), AHORA, parado=False)

    assert "<small>17/04/2028 · va el 65 % del ciclo</small>" in html
    assert '<span style="width:64.7%">' in html
    assert "Ciclo del halving" not in html


def test_las_fechas_a_media_anchura_junto_a_los_movimientos():
    recientes = [panel.Reciente("bitcoin", "compra", 0.01, 60000.0, AHORA, 1.0)]
    fechas = [panel.Fecha(AHORA.date(), "Abre la campaña de la Renta", "🧾")]

    html = pagina(_panel(recientes=recientes, fechas=fechas), AHORA, parado=False)

    assert 'class="tarjeta seccion" style="--i:6"' in html
    assert 'class="tarjeta seccion" style="--i:5"' in html


def test_el_anillo_del_reparto_en_la_cabecera():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 500.0)],
        {"bitcoin": 60000.0, "solana": 200.0},
        {},
        {},
    )
    reparto = panel.reparto(filas, ["bitcoin", "solana"])

    html = pagina(_panel(filas=filas, reparto=reparto), AHORA, parado=False)

    # 6000 y 2000: tres cuartos y un cuarto.
    assert 'stroke-dasharray="75.00 25.00" stroke-dashoffset="25.00"' in html
    assert 'stroke-dasharray="25.00 75.00" stroke-dashoffset="-50.00"' in html
    assert (
        '<li data-trozo="1" tabindex="0" style="--c:var(--reparto-2)">'
        "<span>Solana</span><b>25,0 %</b>"
    ) in html


def test_el_ideal_por_dentro_del_anillo_y_en_la_leyenda():
    from crypto_tracker.inversion.ideal import Ideal

    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 500.0)],
        {"bitcoin": 60000.0, "solana": 200.0},
        {},
        {},
    )
    reparto = panel.reparto(filas, ["bitcoin", "solana"])
    suyo = Ideal({"bitcoin": 70, "cardano": 30}, margen=10)
    objetivos = panel.objetivos(filas, reparto, suyo, [])

    html = pagina(
        _panel(filas=filas, reparto=reparto, objetivos=objetivos), AHORA, parado=False
    )

    assert 'class="anillo anillo--ideal"' in html
    # Bitcoin 75 frente a 70, dentro del margen; solana no la quieres.
    assert "<b>75,0 %</b><i>→ 70,0 %</i>" in html
    assert '<b>25,0 %</b><i class="anillo__fuera">→ 0,0 %</i>' in html
    assert '<li class="anillo__falta" style="--c:var(--reparto-otras)">' in html
    assert 'stroke-dasharray="70.00 30.00" stroke-dashoffset="25.00"' in html
    assert 'stroke-dasharray="30.00 70.00" stroke-dashoffset="-45.00"' in html
    # El 0 % de solana no pinta nada en el aro.
    assert html.count('class="anillo__ideal"') == 2


def test_sin_ideal_el_anillo_queda_como_estaba():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 500.0)],
        {"bitcoin": 60000.0, "solana": 200.0},
        {},
        {},
    )
    reparto = panel.reparto(filas, ["bitcoin", "solana"])

    html = pagina(_panel(filas=filas, reparto=reparto), AHORA, parado=False)

    assert 'class="anillo"' in html
    assert 'class="anillo__nota"' not in html
    assert "<i>" not in html.split('class="anillo"')[1].split("</ul>")[0]


def test_el_tema_cambia_en_un_circulo_que_sale_del_boton():
    from crypto_tracker.informes.panel_html import CSS

    html = pagina(_panel(), AHORA, parado=False)

    assert "enCirculo(boton || document.querySelector('.tema'), ponerTema);" in html
    assert "document.startViewTransition(cambiar)" in html
    assert "pseudoElement: '::view-transition-new(root)'" in html
    # Sin la API o con el movimiento reducido, de golpe como antes.
    assert "if (!document.startViewTransition || quieto) return cambiar();" in html
    assert "::view-transition-new(root) {\n  animation: none;" in CSS


def test_el_color_del_panel_sale_en_un_circulo_de_su_bolita():
    html = pagina(_panel(), AHORA, parado=False)

    assert "function () { cambiarPaleta(color.dataset.color); });" in html
    assert "if (color && color.getAttribute('aria-pressed') === 'true') return;" in html


def test_la_barra_de_la_meta_bajo_el_total():
    html = pagina(_panel(meta=10000.0), AHORA, parado=False)

    # La cartera de _panel vale 6.000.
    assert (
        '🏁 Hacia <span class="dinero">€10.000,00</span>: faltan '
        '<span class="dinero">€4.000,00</span> · 60 %'
    ) in html
    assert '<span style="width:60.0%"></span>' in html


def test_la_meta_cumplida_llena_la_barra():
    html = pagina(_panel(meta=5000.0), AHORA, parado=False)

    assert '🏁 Meta de <span class="dinero">€5.000,00</span> cumplida · 100 %' in html
    assert '<span style="width:100.0%"></span>' in html


def test_sin_meta_no_hay_barra():
    assert 'class="record record--meta"' not in pagina(_panel(), AHORA, parado=False)


def test_con_una_sola_no_hay_anillo():
    assert 'class="anillo"' not in pagina(_panel(), AHORA, parado=False)


def test_el_boton_del_tema_y_el_oscuro_a_mano():
    from crypto_tracker.informes.panel_html import CSS

    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="tema" type="button"' in html
    assert "document.documentElement.dataset.tema = tema" in html
    # Por el sistema, salvo con claro elegido; y a mano, sin mirar el sistema.
    assert ':root:not([data-tema="claro"]) {\n  --fondo: #0d0b16;' in CSS
    assert ':root[data-tema="oscuro"] {\n  --fondo: #0d0b16;' in CSS
    assert "__OSCURO__" not in CSS


def test_una_alerta_dormida_no_dice_que_va_a_salir():
    alertas = [
        panel.Alerta(2, "solana", 120, False, 133.0),
        panel.Alerta(1, "bitcoin", 70000, True, 70200.0, None, True, True),
    ]

    html = pagina(_panel(alertas=alertas), AHORA, parado=False)

    # La más cerca es la que puede saltar, no la dormida.
    assert html.count("la más cerca") == 1
    cerca = html[html.index("fila--alerta fila--cerca") :]
    assert "Solana" in cerca[: cerca.index("</li>")]

    assert "Ya avisó<small>vuelve a vigilar al alejarse</small>" in html
    assert "sale en el próximo aviso" not in html
    assert 'title="Avisa cada vez">🔁' in html


def test_las_alertas_llevan_su_barra_de_cercania():
    alertas = [
        panel.Alerta(1, "bitcoin", 110.0, True, 100.0),
        panel.Alerta(2, "solana", 120.0, True, 119.0, pausada=True),
    ]

    html = pagina(_panel(alertas=alertas), AHORA, parado=False)

    assert html.count('<span class="cercania"') == 1
    assert 'le falta un 20 % o más"><span style="width:50.0%">' in html


def test_una_alerta_en_pausa_dice_cuando_vuelve():
    hasta = AHORA + timedelta(days=2)
    alertas = [
        panel.Alerta(1, "bitcoin", 110.0, True, 100.0, pausada=True),
        panel.Alerta(
            2, "solana", 120.0, True, 119.0, pausada=True, pausada_hasta=hasta
        ),
    ]

    html = pagina(_panel(alertas=alertas), AHORA, parado=False)

    assert "<small>vuelve con /reanudar 1</small>" in html
    assert f"<small>vuelve el {hasta.astimezone():%d/%m a las %H:%M}</small>" in html


def test_recuerda_el_tramo_y_el_orden():
    html = pagina(_panel(), AHORA, parado=False)

    # Al elegir se guarda, y al entrar sin ellos en la dirección se ponen.
    assert "localStorage.setItem('panel-' + que, boton.dataset[que]);" in html
    assert "['tramo', 'orden', 'vigilo'].forEach" in html
    assert "if (falta) location.replace(url);" in html


def test_el_estado_es_un_boton_para_actualizar():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="estado estado--vivo" type="button"' in html
    assert 'title="Actualizar ahora (R)"' in html
    assert 'title="Ocultar cifras (O)"' in html


def test_cada_cripto_enlaza_a_su_pagina_de_coingecko():
    html = pagina(_panel(), AHORA, parado=False)

    assert (
        '<a class="moneda" href="https://www.coingecko.com/es/monedas/bitcoin" '
        'target="_blank" rel="noopener">Bitcoin</a>'
    ) in html


def test_sin_historico_sale_una_raya_y_no_el_texto():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<svg class="mini mini--vacia"' in html
    assert "<title>sin histórico</title>" in html
    assert ">sin histórico</span>" not in html


def test_el_titulo_de_la_grafica_lleva_lo_que_ha_cambiado():
    serie = [(AHORA - timedelta(hours=h), 6000.0 - h * 10) for h in range(10, 0, -1)]

    html = pagina(_panel(serie=serie), AHORA, parado=False)

    # De 5.900 a 5.990: un 1,53 % arriba.
    assert (
        'Los últimos 7 días · <span class="h2__cambio num--sube">+1,53 %</span>'
    ) in html


def test_con_el_bot_parado_el_icono_va_en_ambar():
    html = pagina(_panel(total_antes=5000.0), AHORA, parado=True)

    assert "%23d48a00" in html
    assert "%230f9f6e" not in html


def test_los_titulos_llevan_cuantas_hay():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'Lo que tienes <span class="h2__cuenta">1</span></button></h2>' in html
    # Sin ninguna, el título va solo: ya lo dice el texto de vacío.
    assert '"t-vigilo">Lo que vigilo</button></h2>' in html
    assert '"t-alertas">Alertas pendientes</button></h2>' in html


def test_resalta_la_alerta_mas_cercana():
    lista = panel.alertas(
        [
            Puntual(1, "bitcoin", 70000.0, True),
            Puntual(2, "bitcoin", 50000.0, True),
            Puntual(3, "bitcoin", 63000.0, True),
        ],
        {"bitcoin": 60000.0},
        None,
    )

    html = pagina(_panel(alertas=lista), AHORA, parado=False)

    # La 2 ya ha llegado y tiene su "Ya está": la que más cerca está es la 3.
    assert html.count('class="fila fila--alerta fila--cerca"') == 1
    cerca = html.index("fila--alerta fila--cerca")
    assert html.index("#3 ·", cerca) < html.index("la más cerca", cerca)


def test_con_una_sola_alerta_no_resalta_nada():
    lista = panel.alertas(
        [Puntual(1, "bitcoin", 70000.0, True)], {"bitcoin": 1.0}, None
    )

    html = pagina(_panel(alertas=lista), AHORA, parado=False)

    assert 'class="fila fila--alerta fila--cerca"' not in html


def test_el_resumen_para_copiar():
    from crypto_tracker.informes.panel_html import resumen

    texto = resumen(_panel(total_antes=5000.0), AHORA, oculto=False)

    assert texto.splitlines() == [
        f"*Mi cartera* · {AHORA.astimezone():%d/%m}",
        "€6.000,00 · €1.000,00 (+20,00 % desde que compré)",
        "En 24 h: +20,00 %",
        "",
        "Bitcoin: €6.000,00 (100,0 %)",
    ]


def test_el_resumen_con_las_cifras_tapadas_no_lleva_dinero():
    from crypto_tracker.informes.panel_html import resumen

    texto = resumen(_panel(total_antes=5000.0), AHORA, oculto=True)

    assert "€" not in texto
    assert "+20,00 % desde que compré" in texto
    assert "Bitcoin: 100,0 % del total" in texto


def test_sin_cartera_no_hay_boton_de_copiar():
    assert 'class="copiar"' not in pagina(_panel(filas=[]), AHORA, parado=False)


def test_los_puntos_para_el_cursor_de_la_grafica():
    from crypto_tracker.informes.panel_html import puntos_cursor

    puntos = [(AHORA, 100.0), (AHORA + timedelta(hours=1), 200.0)]

    datos = puntos_cursor(puntos, "eur")

    local = AHORA.astimezone()
    # El más alto arriba del todo (0 %) y el más bajo abajo (100 %).
    assert datos[0] == [f"{local:%d/%m %H:%M}", "€100,00", 100.0, None, None]
    assert datos[1][1:] == ["€200,00", 0.0, None, None]


def test_la_grafica_lleva_las_cifras_para_medir_arrastrando():
    import json
    import re
    from html import unescape

    serie = [(AHORA + timedelta(hours=h), 1000.0 + h * 250.456) for h in range(3)]

    html = pagina(_panel(serie=serie), AHORA, parado=False)

    datos = json.loads(unescape(re.search(r'data-medir="([^"]+)"', html)[1]))
    assert datos == {"simbolo": "€", "valores": [1000.0, 1250.46, 1500.91]}
    # Una cifra por cada punto del cursor: van por el mismo número.
    puntos = json.loads(unescape(re.search(r'data-puntos="([^"]+)"', html)[1]))
    assert len(puntos) == len(datos["valores"])
    assert '<span class="medida" hidden>' in html


def test_grafica_plana_deja_el_cursor_a_media_altura():
    from crypto_tracker.informes.panel_html import puntos_cursor

    datos = puntos_cursor([(AHORA, 5.0), (AHORA, 5.0)], "eur")

    assert [d[2] for d in datos] == [50, 50]


def test_los_avisos_del_bot_van_en_la_pagina_para_el_navegador():
    from crypto_tracker.avisos.avisados import Aviso
    from crypto_tracker.informes.panel_html import avisos_navegador

    cuando = AHORA - timedelta(minutes=5)
    p = _panel(avisos={"bitcoin": Aviso(cuando, 63000.0, True)})

    avisos = avisos_navegador(p)

    hora = cuando.astimezone()
    assert avisos == [
        {
            "id": f"bitcoin@{cuando.isoformat()}",
            "titulo": "🔺 Bitcoin",
            "texto": f"Ha subido a €63.000,00 ({hora:%H:%M})",
        }
    ]
    assert "data-avisos=" in pagina(p, AHORA, parado=False)


def test_la_campana_sale_oculta_hasta_que_el_js_ve_que_hay_avisos():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="campana" type="button" aria-pressed="false" hidden>' in html


def test_el_simulador_lleva_lo_que_necesita_el_js():
    from crypto_tracker.informes.panel_html import datos_simulador

    datos = datos_simulador(_panel())

    assert datos["simbolo"] == "€"
    assert datos["monedas"] == [
        {"id": "bitcoin", "cantidad": 0.1, "precio": 60000.0, "beta": 1.0}
    ]
    assert datos["invertido"] == 5000.0
    # Los de impuestos.py, con el último tramo sin techo.
    assert datos["tramos"][0] == [6000, 19]
    assert datos["tramos"][-1] == [None, 30]


def test_el_simulador_mueve_las_demas_con_su_beta():
    from crypto_tracker.informes.panel_html import datos_simulador

    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1), Posicion("solana", 2.0)],
        {"bitcoin": 60000.0, "solana": 150.0},
        {},
        {},
    )
    p = _panel(filas=filas, arrastre={"bitcoin": 1.0, "solana": 1.6})
    html = pagina(p, AHORA, parado=False)

    betas = {m["id"]: m["beta"] for m in datos_simulador(p)["monedas"]}
    assert betas == {"bitcoin": 1.0, "solana": 1.6}
    assert 'data-id="arrastre"' in html
    assert "Si se mueve bitcoin" in html


def test_el_simulador_no_cuenta_hacienda_en_otra_moneda():
    from crypto_tracker.informes.panel_html import datos_simulador

    html = pagina(_panel(moneda="usd"), AHORA, parado=False)

    assert datos_simulador(_panel(moneda="usd"))["tramos"] is None
    assert 'class="sim__hacienda' not in html


def test_sin_cartera_no_hay_simulador():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert "data-sim=" not in html


def test_la_grafica_dibuja_lo_mismo_en_bitcoin():
    filas, _ = panel.filas_cartera(
        [Posicion("ethereum", 1.0, 1500.0)], {"ethereum": 2000.0}, {}, {}
    )
    serie = [(AHORA - timedelta(hours=h), 2000.0) for h in range(10, 0, -1)]
    # Bitcoin sube un 9 % en esas horas (de 50.000 a 54.500) y la cartera no se mueve.
    btc = [
        (AHORA - timedelta(hours=h), 50000.0 + (10 - h) * 500) for h in range(11, 0, -1)
    ]

    html = pagina(_panel(filas=filas, serie=serie, serie_btc=btc), AHORA, parado=False)

    assert 'class="grafica__btc"' in html
    assert "€2.180,00</span>, <span" in html
    assert "€180,00</span> más de lo que tienes" in html


def test_si_solo_tienes_bitcoin_no_hay_segunda_linea():
    serie = [(AHORA - timedelta(hours=h), 6000.0 + h) for h in range(10, 0, -1)]
    btc = [(AHORA - timedelta(hours=h), 60000.0) for h in range(11, 0, -1)]

    html = pagina(_panel(serie=serie, serie_btc=btc), AHORA, parado=False)

    assert 'class="grafica__btc"' not in html


def test_nivel_de_cada_casilla():
    from crypto_tracker.informes.panel_html import nivel

    assert nivel(None) == "vacia"
    assert nivel(0.01) == "igual"
    assert nivel(0.5) == "sube-1"
    assert nivel(-2.0) == "baja-2"
    assert nivel(4.0) == "sube-3"
    assert nivel(-9.0) == "baja-4"


def test_el_calendario_en_la_pagina():
    hoy = AHORA.astimezone().date()
    lunes = hoy - timedelta(days=hoy.weekday())
    dias = [
        panel.Dia(lunes + timedelta(days=i), 100.0 + i, None if i == 0 else 1.0)
        for i in range(7)
        if lunes + timedelta(days=i) <= hoy
    ]
    dias += [
        panel.Dia(lunes + timedelta(days=i), None, None) for i in range(len(dias), 7)
    ]

    html = pagina(_panel(calendario=dias), AHORA, parado=False)

    assert "cal__dia--hoy" in html
    assert f"desde el\n  {lunes:%d/%m/%Y}" in html


def test_calendario_sin_dos_dias_seguidos_lo_explica():
    hoy = AHORA.astimezone().date()
    lunes = hoy - timedelta(days=hoy.weekday())
    dias = [panel.Dia(lunes + timedelta(days=i), None, None) for i in range(7)]
    dias[0] = panel.Dia(lunes, 100.0, None)

    html = pagina(_panel(calendario=dias), AHORA, parado=False)

    assert "Aún no hay dos días seguidos" in html


def test_sin_dias_no_hay_calendario():
    assert 'class="cal"' not in pagina(_panel(), AHORA, parado=False)


def test_sin_cartera_explica_como_ponerla():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert "Sin cartera" in html
    assert "/compra" in html
    # La tarjeta sale igual, vacía y con lo que hay que hacer.
    assert 'class="vacia"' in html


def test_avisa_si_el_bot_esta_parado():
    html = pagina(_panel(actualizado=AHORA - timedelta(hours=3)), AHORA, parado=True)

    assert "estado--parado" in html
    assert "no guarda precios desde <time" in html
    assert ">hace 3 h</time>" in html


def test_la_nota_de_una_alerta_no_se_cuela_como_html():
    [alerta] = panel.alertas(
        [Puntual(1, "bitcoin", 70000.0, True, nota="<script>x</script>")],
        {"bitcoin": 60000.0},
        None,
    )

    html = pagina(_panel(alertas=[alerta]), AHORA, parado=False)

    assert "<script>x</script>" not in html
    assert "&lt;script&gt;x&lt;/script&gt;" in html
    assert "16,7 %" in html
    assert "le falta subir" in html


def test_alerta_que_ya_ha_llegado():
    [alerta] = panel.alertas(
        [Puntual(1, "bitcoin", 50000.0, True)], {"bitcoin": 60000.0}, None
    )

    html = pagina(_panel(alertas=[alerta]), AHORA, parado=False)

    assert "Ya está" in html


def test_grafica_con_pocos_datos():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Aún no hay precios suficientes" in html
    # Con su silueta, del mismo alto que la gráfica de verdad.
    assert 'class="esqueleto"' in html
    assert 'class="esqueleto__linea"' in html


def test_grafica_con_datos():
    serie = [(AHORA - timedelta(hours=h), 6000.0 + h) for h in range(10, 0, -1)]

    html = pagina(_panel(serie=serie), AHORA, parado=False)

    assert 'class="grafica__linea"' in html
    assert "€6.010,00" in html  # el máximo
    # El máximo es el primero de la serie y el mínimo el último.
    assert 'class="pico" style="left:0.0%' in html
    assert 'class="pico pico--abajo" style="left:100.0%' in html


def test_la_grafica_se_puede_repetir():
    serie = [(AHORA - timedelta(hours=h), 6000.0 + h) for h in range(10, 0, -1)]

    html = pagina(_panel(serie=serie), AHORA, parado=False)

    assert '<button class="repetir" type="button">▶ Ver cómo fue</button>' in html
    # Las líneas van dentro del recorte que el JS va abriendo al repetir.
    assert '<g clip-path="url(#corte)">' in html


def test_la_grafica_se_puede_acercar():
    serie = [(AHORA - timedelta(hours=h), 6000.0 + h) for h in range(10, 0, -1)]

    html = pagina(_panel(serie=serie), AHORA, parado=False)

    # Escondido hasta que acercas: con la gráfica entera no hace nada.
    assert '<button class="entera" type="button" hidden>⤢ Entera</button>' in html
    assert ".acercada > svg {" in html
    assert "<dt><kbd>Ctrl</kbd> + rueda</dt>" in html
    # Sin la pasiva a false, el navegador no deja parar la página.
    assert "{ passive: false }" in html


def test_grafica_plana_marca_un_solo_punto():
    serie = [(AHORA - timedelta(hours=h), 6000.0) for h in range(5, 0, -1)]

    html = pagina(_panel(serie=serie), AHORA, parado=False)

    assert "grafica__picos--plana" in html
    assert html.count('class="pico__cifra"') == 1


def test_vigiladas_con_su_regla():
    v = panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60000.0, 2.5)

    html = pagina(_panel(vigiladas=[v]), AHORA, parado=False)

    assert "cada 5 % que se mueva" in html
    assert "+2,50 %" in html


def test_lo_que_vigilo_dice_donde_salta_el_siguiente_aviso():
    v = panel.Vigilada(
        "bitcoin",
        Watch("bitcoin", percent=5),
        61000.0,
        1.0,
        arriba=63000.0,
        abajo=57000.0,
    )

    html = pagina(_panel(vigiladas=[v]), AHORA, parado=False)

    assert "avisa en <span>↑ €63.000,00</span> · <span>↓ €57.000,00</span>" in html


def test_sin_siguiente_aviso_no_sale_la_linea():
    v = panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 61000.0, 1.0)

    assert 'class="proximo"' not in pagina(_panel(vigiladas=[v]), AHORA, parado=False)


def _con_record(maximo, ahora):
    from crypto_tracker.inversion.record import Record

    desde = datetime(2026, 9, 1, tzinfo=timezone.utc)
    cuando = datetime(2026, 10, 12, 12, tzinfo=timezone.utc)
    return Record(maximo, cuando, ahora, desde)


def test_la_cabecera_dice_lo_lejos_que_esta_del_record():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)], {"bitcoin": 60000.0}, {}, {}
    )

    html = pagina(
        _panel(filas=filas, record=_con_record(8000.0, 6000.0)), AHORA, parado=False
    )

    assert (
        'A -25,00 % de su récord, <span class="dinero">€8.000,00</span> el 12/10'
        in html
    )
    assert 'style="width:75.0%"' in html


def test_la_cabecera_en_record():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)], {"bitcoin": 60000.0}, {}, {}
    )

    html = pagina(
        _panel(filas=filas, record=_con_record(6000.0, 6000.0)), AHORA, parado=False
    )

    assert "En su récord: nunca ha valido tanto" in html


def test_sin_record_no_sale_la_linea():
    assert 'class="record"' not in pagina(_panel(), AHORA, parado=False)


def test_el_limite_del_mes_con_su_barra():
    from crypto_tracker.inversion.limite import Limite

    html = pagina(_panel(limite=Limite(300.0, 120.0)), AHORA, parado=False)

    assert "Tus compras" in html
    assert '<span class="dinero">€120,00</span> de <span class="dinero">€300,00' in html
    assert 'style="width:40.0%"' in html
    assert "limite--sube" in html
    assert 'te quedan <span class="dinero">€180,00' in html


def test_el_limite_pasado_va_en_rojo_y_la_barra_no_se_sale():
    from crypto_tracker.inversion.limite import Limite

    html = pagina(_panel(limite=Limite(300.0, 450.0)), AHORA, parado=False)

    assert "limite--baja" in html
    assert 'style="width:100.0%"' in html
    assert 'te has pasado <span class="dinero">€150,00' in html


def test_cerca_del_limite_en_naranja():
    from crypto_tracker.inversion.limite import Limite

    assert "limite--aviso" in pagina(
        _panel(limite=Limite(300.0, 270.0)), AHORA, parado=False
    )


def test_sin_compras_este_mes_dice_nada():
    from crypto_tracker.inversion.limite import Limite

    html = pagina(_panel(limite=Limite(300.0, 0.0)), AHORA, parado=False)

    assert 'nada de <span class="dinero">€300,00' in html
    assert "tarjeta--corta" in html


def test_sin_limite_ni_movimientos_no_sale_la_tarjeta():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Tus compras" not in html
    assert 'class="limite' not in html


def test_lo_que_vigilo_marca_la_que_mas_sube_y_la_que_mas_baja():
    vigiladas = [
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60000.0, 1.0),
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, -3.0),
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 2.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert html.count("la que más sube") == 1
    assert html.count("la que más baja") == 1
    sube = html.index("la que más sube")
    assert html.rfind("Ethereum", 0, sube) > html.rfind("Bitcoin", 0, sube)
    assert html.rfind("Ethereum", 0, sube) > html.rfind("Solana", 0, sube)
    baja = html.index("la que más baja")
    assert html.rfind("Solana", 0, baja) > html.rfind("Bitcoin", 0, baja)


def test_la_barra_fija_del_movil_lleva_el_total():
    html = pagina(_panel(total_antes=5000.0), AHORA, parado=False)

    assert '<div class="fija" aria-hidden="true">' in html
    assert '<strong><span class="dinero">€6.000,00</span></strong>' in html
    assert "addEventListener('scroll', verFija" in html


def test_sin_cartera_no_hay_barra_fija():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert '<div class="fija"' not in html


def test_las_casillas_del_calendario_llevan_su_dato_para_tocarlas():
    hoy = AHORA.date()
    dias = [
        panel.Dia(hoy - timedelta(days=1), 5000.0, None),
        panel.Dia(hoy, 5100.0, 2.0),
    ]

    html = pagina(_panel(calendario=dias), AHORA, parado=False)

    assert 'data-valor="€5.100,00" data-cambio="+2,00 %" data-tono="sube"' in html
    assert 'data-cambio="primer día"' in html
    assert '<div class="cal__dato" aria-live="polite" hidden></div>' in html
    assert 'class="cal__dia cal__dia--con' not in html
    assert "Los del punto" not in html
    assert "function verDia(" in html


def test_la_tecla_de_interrogacion_abre_los_atajos():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<dialog class="atajos"' in html
    assert "<dt><kbd>R</kbd></dt><dd>Actualizar ahora</dd>" in html
    assert "else if (tecla === '?') atajos();" in html
    # Fuera de <main>, o el refresco de cada minuto la cerraría.
    assert html.index('<dialog class="atajos"') > html.index("</main>")


def test_los_numeros_cambian_el_tramo_de_la_grafica():
    html = pagina(_panel(), AHORA, parado=False)

    assert "<dt><kbd>1</kbd> a <kbd>4</kbd></dt>" in html
    assert "else if (/^[1-5]$/.test(tecla)) tramoConTecla(+tecla);" in html
    # Escribiendo en el plan, los números no pueden mover la gráfica.
    assert "donde.closest('input, select, textarea, dialog')" in html


def test_j_y_k_van_de_tarjeta_en_tarjeta():
    html = pagina(_panel(), AHORA, parado=False)

    assert "<dt><kbd>J</kbd> <kbd>K</kbd></dt>" in html
    assert "tarjetaConTecla(tecla === 'j' ? 1 : -1);" in html
    # Solo las que se ven: las quitadas con 🧩 no cuentan.
    assert "var lista = tarjetas().filter(seVe);" in html


def test_con_movimientos_se_puede_bajar_el_csv():
    r = panel.Reciente("bitcoin", "compra", 0.1, 50000.0, AHORA, 2.0)

    html = pagina(_panel(recientes=[r]), AHORA, parado=False)

    assert '<a class="descargar" href="movimientos.csv" download' in html
    assert "enlace.getAttribute('href').split('?')[0] + location.search" in html


def test_sin_movimientos_no_hay_csv():
    assert 'class="descargar"' not in pagina(_panel(), AHORA, parado=False)


def test_la_mini_de_la_cartera_lleva_el_precio_medio():
    # 0,1 BTC por 5.000: sale a 50.000, entre lo más bajo y lo más alto del día.
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {"bitcoin": [40000.0, 60000.0]},
    )

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert 'class="mini__medio mini__medio--dentro" d="M0,14.0 H100"' in html
    assert "<title>Tu precio medio: €50.000,00</title>" in html


def test_la_mini_va_rellena_y_con_un_punto_en_el_ultimo():
    from crypto_tracker.informes.panel_html import pagina_compartida

    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, None)],
        {"bitcoin": 50000.0},
        {"bitcoin": 40000.0},
        {"bitcoin": [40000.0, 60000.0, 50000.0]},
    )
    p = _panel(filas=filas)

    html = pagina(p, AHORA, parado=False)

    linea = "M0.0,28.0 L50.0,0.0 L100.0,14.0"
    assert f'class="mini__area" d="{linea} L100,28 L0,28 Z"' in html
    assert 'class="mini__punto" d="M100,14.0 h0"' in html
    # Sin los degradados en la página, el relleno no se ve.
    for tono in ("sube", "baja", "neutro"):
        assert html.count(f'id="mini-{tono}"') == 1
    assert 'id="mini-sube"' in pagina_compartida(p, AHORA)


def test_el_medio_por_debajo_del_dia_va_al_borde():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {"bitcoin": [58000.0, 60000.0]},
    )

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert 'mini__medio--abajo" d="M0,27.0 H100"' in html


def test_siempre_lleva_lo_de_coingecko():
    # El plan gratis pide citarles junto a los datos.
    assert "Price data by CoinGecko" in pagina(_panel(), AHORA, parado=False)


def test_la_version_es_la_del_pyproject():
    # Antes salía la de __init__.py, que se quedó en 0.1.0.
    from crypto_tracker import version

    assert f"CryptoPriceTracker {version.numero()} ·" in pagina(
        _panel(), AHORA, parado=False
    )


def test_en_el_movil_la_ganancia_va_a_la_derecha_aunque_no_haya_mini():
    # Sin histórico la mini es un <span>: contando spans, la regla del móvil
    # movía el valor en vez de la ganancia.
    html = pagina(_panel(), AHORA, parado=False)

    assert "sin histórico" in html
    assert 'class="num num--sube ganancia"><span class="dinero">€1.000,00' in html
    assert ".lista--cartera .fila > .ganancia { grid-column: 2; }" in html
    assert "nth-of-type" not in html


def test_lo_ganado_con_lo_vendido_junto_al_total():
    html = pagina(_panel(realizada=400.0), AHORA, parado=False)

    assert 'data-k="realizada">+<span class="dinero">' in html
    assert "con lo vendido" in html
    assert "pastilla--sube" in html


def test_sin_ventas_no_sale_lo_vendido():
    html = pagina(_panel(), AHORA, parado=False)

    assert "con lo vendido" not in html


def test_cada_fila_lleva_lo_que_encuentra_el_buscador():
    alerta = panel.Alerta(1, "solana", 200.0, True, 150.0)
    vigilada = panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 1.0)
    html = pagina(_panel(alertas=[alerta], vigiladas=[vigilada]), AHORA, parado=False)

    assert 'data-busca="bitcoin btc"' in html
    assert 'data-busca="ethereum eth"' in html
    assert 'data-busca="solana sol"' in html


def test_el_buscador_y_su_atajo():
    html = pagina(_panel(), AHORA, parado=False)

    assert 'class="buscador" role="search" hidden' in html
    assert 'class="lupa"' in html
    assert "<kbd>/</kbd></dt><dd>Buscar una cripto, una tarjeta" in html
    assert 'class="buscador__tarjetas" role="group"' in html


def test_las_comisiones_del_año_debajo_de_los_movimientos():
    from crypto_tracker.inversion.comisiones import Comisiones

    reciente = panel.Reciente("bitcoin", "compra", 0.01, 60000.0, AHORA, 1.0)
    c = Comisiones(7.5, 3000.0, 2, 0, {2026: 7.5}, {"bitcoin": 7.5})
    html = pagina(_panel(recientes=[reciente], comisiones=c), AHORA, parado=False)

    assert "🧾 En 2026 llevas" in html
    assert "en comisiones, el 0,2 % de lo que has movido." in html


def test_sin_comisiones_apuntadas_no_sale_la_linea():
    reciente = panel.Reciente("bitcoin", "compra", 0.01, 60000.0, AHORA, 1.0)
    html = pagina(_panel(recientes=[reciente]), AHORA, parado=False)

    assert "en comisiones" not in html


def test_el_detalle_dice_los_dias_sin_vender():
    from crypto_tracker.inversion.hodl import Hodl

    desde = AHORA - timedelta(days=40)
    html = pagina(
        _panel(hodl={"bitcoin": Hodl("bitcoin", desde, False)}), AHORA, parado=False
    )

    assert "<dt>Sin vender</dt>" in html
    assert "40 días" in html
    assert f"desde la compra del {desde.astimezone():%d/%m/%y}" in html


def test_sin_vender_desde_una_venta_y_con_minimo():
    from crypto_tracker.inversion.hodl import Hodl

    desde = AHORA - timedelta(days=1)
    h = Hodl("bitcoin", desde, True, minimo=True)
    html = pagina(_panel(hodl={"bitcoin": h}), AHORA, parado=False)

    assert "más de 1 día<" in html
    assert "desde la venta del" in html


def test_la_nota_del_movimiento_debajo():
    con = panel.Reciente(
        "bitcoin", "compra", 0.01, 60000.0, AHORA, 1.0, "<para el piso>"
    )
    sin = panel.Reciente("bitcoin", "venta", 0.01, 60000.0, AHORA, 1.0)
    html = pagina(_panel(recientes=[con, sin]), AHORA, parado=False)

    assert "<small>📝 &lt;para el piso&gt;</small>" in html
    assert html.count("📝") == 1


def _calendario(*cambios):
    from datetime import date

    inicio = date(2026, 11, 2)
    return [
        panel.Dia(inicio + timedelta(days=i), 100.0, c) for i, c in enumerate(cambios)
    ]


def test_la_racha_de_ahora_y_la_mejor_en_el_calendario():
    dias = _calendario(None, 1.0, 1.0, 1.0, -1.0, 2.0, 1.0)
    html = pagina(_panel(calendario=dias), AHORA, parado=False)

    assert "🔥 Lleva <b" in html
    assert f"2 días seguidos en {VERDE}</b>" in html
    assert f"🏆 la mejor racha, 3 en {VERDE}, del 03/11 al 05/11" in html


def test_en_rojo_y_sin_mejor_racha_que_contar():
    html = pagina(_panel(calendario=_calendario(None, 1.0, -1.0, -2.0)), AHORA, False)

    assert "🧊 Lleva" in html
    assert f"2 días seguidos en {ROJO}" in html
    assert "la mejor racha" not in html


def test_sin_racha_no_sale_la_linea():
    html = pagina(_panel(calendario=_calendario(None, 1.0, -1.0)), AHORA, False)

    assert '<p class="cal__racha">' not in html


def test_la_dominancia_de_bitcoin_en_la_cabecera():
    html = pagina(_panel(dominio=panel.Dominio(57.34, 0.4)), AHORA, parado=False)

    assert "Bitcoin: 57,3 % del mercado" in html
    assert '<span class="num--sube">+0,4</span> en 24 h' in html


def test_la_dominancia_sin_la_de_ayer_y_sin_fotos():
    html = pagina(_panel(dominio=panel.Dominio(57.3, None)), AHORA, parado=False)
    assert "del mercado</span></p>" in html

    assert "del mercado" not in pagina(_panel(), AHORA, parado=False)


def test_los_dias_invirtiendo_en_el_pie():
    from datetime import date

    html = pagina(_panel(desde=date(2023, 11, 20)), AHORA, parado=False)

    assert "🌱 Invirtiendo desde el 20/11/2023: <b>1.096 días</b>" in html


def test_invirtiendo_desde_hoy_y_sin_compras():
    html = pagina(_panel(desde=AHORA.astimezone().date()), AHORA, parado=False)
    assert "🌱 Invirtiendo desde hoy" in html

    assert "Invirtiendo" not in pagina(_panel(), AHORA, parado=False)


def test_cada_fila_lleva_su_precio_para_el_destello():
    vigiladas = [
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.5, 1.0),
        panel.Vigilada("solana", Watch("solana", percent=5), None, None),
    ]
    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'data-pk="c-bitcoin"\n    data-cotiza="60000.0"' in html
    assert 'data-pk="v-ethereum" data-cotiza="3000.5"' in html
    # Sin precio no hay con qué comparar.
    assert 'data-pk="v-solana">' in html


def test_el_punto_del_estado_va_dentro_del_anillo_de_la_cuenta_atras():
    html = pagina(_panel(), AHORA, parado=False)

    assert (
        '<span class="estado__anillo"><span class="estado__punto"></span></span>'
        in html
    )
    assert "@property --queda" in html


def test_lo_de_hacienda_debajo_de_los_movimientos():
    from crypto_tracker.hacienda.impuestos import Impuestos

    reciente = panel.Reciente("bitcoin", "venta", 0.05, 60000.0, AHORA, 1.0)
    h = Impuestos(2026, 500.0, [(19, 500.0, 95.0)], 1, 2)
    html = pagina(_panel(recientes=[reciente], hacienda=h), AHORA, parado=False)

    assert "🏛️ Con lo vendido en 2026 llevas" in html
    assert '<b>+<span class="dinero">€500,00</span></b> de ganancia' in html
    assert 'tocarían unos <b><span class="dinero">€95,00</span></b>' in html
    assert "Sin contar 1 sin lo que cobraste." in html


def test_perdiendo_hacienda_no_se_lleva_nada():
    from crypto_tracker.hacienda.impuestos import Impuestos

    reciente = panel.Reciente("bitcoin", "venta", 0.05, 60000.0, AHORA, 1.0)
    h = Impuestos(2026, -200.0, [], 0, 1)
    html = pagina(_panel(recientes=[reciente], hacienda=h), AHORA, parado=False)

    assert "-€200,00</span></b>: por ahora no le tocaría nada." in html
    assert "Sin contar" not in html


def test_el_detalle_marca_las_compras_y_ventas_del_tramo():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [40000.0, 50000.0, 60000.0]},
    )
    marcas = {
        "bitcoin": [
            panel.Marca("compra", 0.1, 50000.0, AHORA, 0.5),
            panel.Marca("venta", 0.05, 60000.0, AHORA, 1.0),
        ]
    }
    html = pagina(_panel(filas=filas, marcas=marcas), AHORA, parado=False)

    assert 'class="mov mov--compra" style="left:50.0%;top:' in html
    assert 'title="Venta de 0,05 a €60.000,00 · 20/11"' in html
    assert "</span> compras " in html


def test_sin_movimientos_en_el_tramo_no_hay_leyenda_de_marcas():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [40000.0, 60000.0]},
    )
    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert '<p class="detalle__marcas">' not in html


def test_lo_que_gana_cada_una_junto_al_anillo():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 3000.0)],
        {"bitcoin": 60000.0, "solana": 100.0},
        {},
        {},
    )
    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert "Lo que gana cada una" in html
    assert 'class="aporte aporte--sube" style="--ancho:0.500"' in html
    assert '<b class="num--baja"><span class="dinero">-€2.000,00</span></b>' in html


def test_con_una_sola_no_salen_las_barras_de_lo_que_gana():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Lo que gana cada una" not in html


def test_la_grafica_de_la_cartera_marca_compras_y_ventas():
    serie = [(AHORA - timedelta(hours=4 - i), 100.0 + i) for i in range(5)]
    marcas = [
        panel.Marca("compra", 0.1, 50000.0, AHORA, 0.5, "bitcoin"),
        panel.Marca("venta", 2, 150.0, AHORA, 0.5, "solana"),
    ]
    # Sin coste: lo metido estiraría la escala y movería el punto.
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, None)], {"bitcoin": 60000.0}, {}, {}
    )
    html = pagina(
        _panel(filas=filas, serie=serie, marcas_cartera=marcas), AHORA, parado=False
    )

    assert 'class="mov mov--compra" style="left:50.0%;top:50.0%"' in html
    assert 'title="Venta de 2 Solana a €150,00 · 20/11"' in html
    # Las dos en el mismo punto: el cursor dice las dos.
    assert "compra de 0,1 Bitcoin, venta de 2 Solana" in html


def test_sin_movimientos_la_grafica_no_lleva_marcas():
    serie = [(AHORA - timedelta(hours=1), 100.0), (AHORA, 110.0)]
    html = pagina(_panel(serie=serie), AHORA, parado=False)

    assert 'class="mov mov--' not in html


def test_en_la_app_se_tira_hacia_abajo_para_refrescar():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<div class="tirar" aria-hidden="true">' in html
    assert "(display-mode: standalone)" in html


def test_en_el_movil_el_resumen_se_comparte():
    html = pagina(_panel(), AHORA, parado=False)

    assert "navigator.share({ text: texto })" in html
    assert "(pointer: coarse)" in html


def test_la_barra_de_saltos_del_movil():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<nav class="saltos" aria-label="Ir a">' in html
    assert 'href="#t-cartera" data-salto="cartera"' in html
    # Sin próximas fechas, esa tarjeta no está y no hay a dónde saltar.
    assert 'data-salto="fechas"' not in html


def test_sin_cartera_no_hay_salto_a_ella():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert 'data-salto="cartera"' not in html
    assert 'data-salto="alertas"' in html


def test_colores_para_daltonicos():
    html = pagina(_panel(), AHORA, parado=False)

    assert ':root[data-colores="daltonico"] {' in html
    assert '<button class="colores" type="button" aria-pressed="false">' in html
    assert "<kbd>D</kbd></dt><dd>Colores para daltónicos" in html
    assert "localStorage.getItem('panel-colores')" in html


def _contraste(uno, otro):
    def luz(color):
        canales = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [
            c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canales
        ]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    claro, oscuro = sorted((luz(uno), luz(otro)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


def test_las_paletas_se_leen_en_claro_y_en_oscuro():
    from crypto_tracker.informes.panel_html import PALETAS

    for nombre, (claro, oscuro) in PALETAS.items():
        # El acento va de letra sobre el fondo y al revés, en los botones puestos.
        assert _contraste(claro[0], claro[-1]) >= 4.5, nombre
        assert _contraste(oscuro[0], oscuro[-1]) >= 4.5, nombre


def test_se_puede_elegir_el_color_del_panel():
    from crypto_tracker.informes.panel_html import PALETAS

    html = pagina(_panel(), AHORA, parado=False)

    for nombre in PALETAS:
        assert f':root[data-paleta="{nombre}"] {{' in html
        assert f':root[data-tema="oscuro"][data-paleta="{nombre}"] {{' in html
        assert f'data-color="{nombre}"' in html
    assert 'data-color="" style="--muestra:#6d4aff"' in html
    assert "localStorage.getItem('panel-paleta')" in html


def test_el_anillo_y_su_leyenda_van_enlazados():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 3000.0)],
        {"bitcoin": 60000.0, "solana": 100.0},
        {},
        {},
    )
    trozos = panel.reparto(filas, ["bitcoin", "solana"])
    html = pagina(_panel(filas=filas, reparto=trozos), AHORA, parado=False)

    assert '<circle r="15.915" cx="21" cy="21" data-trozo="1"' in html
    assert '<li data-trozo="1" tabindex="0"' in html
    assert '<span class="anillo__centro" aria-hidden="true"></span>' in html


def test_sin_cartera_explica_como_empezar():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert 'class="vacia__dibujo"' in html
    assert "<code>/compra bitcoin 0.01 600</code>" in html
    assert "<code>/importar</code>" in html


def test_con_cartera_sin_precios_dice_que_espera():
    html = pagina(_panel(filas=[], faltan=["solana"]), AHORA, parado=False)

    assert "Tienes Solana, pero el bot aún no ha guardado su precio." in html
    assert "<code>/compra bitcoin 0.01 600</code>" not in html


def test_lo_que_rinde_al_año_junto_a_lo_ganado():
    html = pagina(_panel(al_año=12.345), AHORA, parado=False)

    assert '<span class="pastilla pastilla--sube" title="Como /rentabilidad' in html
    assert '+12,35 %</span><span class="detalle__nota">al año</span>' in html


def test_sin_rentabilidad_al_año_no_sale_la_pastilla():
    html = pagina(_panel(), AHORA, parado=False)

    assert "al año</span>" not in html


def test_con_el_movil_tumbado_la_grafica_va_a_pantalla_completa():
    html = pagina(_panel(), AHORA, parado=False)

    assert "(orientation: landscape) and (max-height: 500px) and (hover: none)" in html
    # Ni plegada ni quitada con 🧩: si no, se quedaría la pantalla en blanco.
    assert (
        'html:not([data-plegadas~="grafica"], [data-fuera~="grafica"]) '
        ".tarjeta--grafica {"
    ) in html
    # El fondo de la tarjeta tumbada y el del body salen del mismo sitio.
    assert html.count("var(--manchas)") == 2


def test_las_alertas_salen_como_rayas_en_el_detalle():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [50000.0, 60000.0, 70000.0]},
    )
    alertas = [
        panel.Alerta(1, "bitcoin", 65000.0, True, 60000.0, "vender un poco"),
        panel.Alerta(2, "bitcoin", 90000.0, True, 60000.0),
        panel.Alerta(
            3, "bitcoin", 45000.0, False, 60000.0, "Stop: -10% sobre lo que te costó"
        ),
    ]
    html = pagina(_panel(filas=filas, alertas=alertas), AHORA, parado=False)

    assert html.count('<line class="detalle__raya detalle__raya--alerta"') == 1
    assert 'title="Alerta a €65.000,00: vender un poco"' in html
    assert "↑ 🔔 €90.000,00" in html
    assert 'class="raya raya--stop" style="top:100.0%"' in html
    assert 'class="raya raya--alerta raya--debajo" style="top:0.0%"' in html
    assert "Stop a €45.000,00, fuera de lo que se ve" in html


def test_lo_que_mover_para_volver_al_ideal():
    from crypto_tracker.inversion.rebalanceo import Paso

    objetivos = [
        panel.Objetivo("bitcoin", 75.0, 50.0, 0, True),
        panel.Objetivo("solana", 25.0, 50.0, 1, True),
    ]
    pasos = [
        Paso("bitcoin", 6000.0, 75.0, 50.0, -2000.0, 0.0333),
        Paso("solana", 2000.0, 25.0, 50.0, 2000.0, 10.0),
    ]
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 500.0)],
        {"bitcoin": 60000.0, "solana": 200.0},
        {},
        {},
    )
    datos = dict(filas=filas, objetivos=objetivos, rebalanceo=pasos)
    datos["reparto"] = panel.reparto(filas, ["bitcoin", "solana"])
    html = pagina(_panel(**datos), AHORA, parado=False)

    assert "Para volver a tu reparto:" in html
    assert '💸 Vende <b><span class="dinero">€2.000,00</span></b> de Bitcoin' in html
    assert '🛒 Compra <b><span class="dinero">€2.000,00</span></b> de Solana' in html


def test_sin_nada_que_mover_no_sale():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Para volver a tu reparto" not in html


def test_mes_a_mes_debajo_del_calendario():
    from datetime import date

    dias = [
        panel.Dia(date(2026, 9, 30), 1000.0, None),
        panel.Dia(date(2026, 10, 31), 1100.0, None),
        panel.Dia(date(2026, 11, 20), 990.0, None),
    ]
    html = pagina(_panel(calendario=dias), AHORA, parado=False)

    assert "Mes a mes" in html
    assert '<li class="pastilla pastilla--sube" title="Octubre de 2026, desde' in html
    assert "<span>oct</span>+10,0 %</li>" in html
    assert 'title="Noviembre de 2026, desde el cierre del anterior, hasta hoy"' in html
    assert "<span>nov</span>-10,0 %</li>" in html


def test_la_peor_caida_debajo_del_record():
    from crypto_tracker.indicadores.caida import Caida

    pico, valle = datetime(2026, 8, 12, 12), datetime(2026, 9, 3, 12)
    c = Caida(1100.0, AHORA, 990.0, 1000.0, pico, 800.0, valle, valle + timedelta(20))
    html = pagina(_panel(caida=c), AHORA, parado=False)

    assert '📉 Peor caída <b class="num--baja">-20,00 %</b>' in html
    assert "(12/08 → 03/09), volvió en 20 días</p>" in html

    sin_volver = Caida(1100.0, AHORA, 990.0, 1000.0, pico, 800.0, valle)
    html = pagina(_panel(caida=sin_volver), AHORA, parado=False)
    assert "03/09), aún no ha vuelto</p>" in html


def test_la_cabecera_dice_que_celebrar():
    html = pagina(_panel(meta=5000.0), AHORA, parado=False)

    assert 'data-fiesta="meta-5000"' in html
    assert "function celebrar()" in html
    assert "localStorage.getItem('panel-fiesta')" in html


def test_sin_nada_que_celebrar_va_vacio():
    html = pagina(_panel(meta=9000.0), AHORA, parado=False)

    assert 'data-fiesta=""' in html


def test_las_recompensas_debajo_de_los_movimientos():
    reciente = panel.Reciente("bitcoin", "compra", 0.01, 60000.0, AHORA, 1.0)
    html = pagina(_panel(recientes=[reciente], recompensas=30.0), AHORA, parado=False)

    assert "🪙 En 2026 te han llegado" in html
    assert '<b><span class="dinero">€30,00</span></b> en recompensas' in html

    html = pagina(_panel(recientes=[reciente]), AHORA, parado=False)
    assert "en recompensas" not in html


def test_las_cifras_ruedan_al_refrescar():
    html = pagina(_panel(), AHORA, parado=False)

    assert "rodar(antesRueda);" in html
    # Las barras escapadas de Python tienen que llegar sencillas al JS.
    assert r"/\d[\d.]*(,\d+)?/" in html
    assert r"/\B(?=(\d{3})+(?!\d))/g" in html


def test_la_racha_de_cada_una_junto_al_rsi():
    from datetime import date

    from crypto_tracker.indicadores.racha import Racha

    sube = Racha(True, 5, date(2026, 11, 15), 100.0, 110.0, True)
    baja = Racha(False, 4, date(2026, 11, 16), 100.0, 94.0, False)
    vigiladas = [
        panel.Vigilada(
            "bitcoin", Watch("bitcoin", percent=5), 60000.0, 1.0, racha=sube
        ),
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, 1.0, racha=baja),
        panel.Vigilada("ethereum", Watch("ethereum", percent=5), 3000.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'title="Como /racha: desde el cierre del 15/11">🔥 5 días subiendo' in html
    assert "🔥 5 días subiendo · +10,00 %</span>" in html
    assert "🧊 al menos 4 días bajando · -6,00 %</span>" in html
    assert html.count('class="fila__pastillas"') == 2


def test_los_ultimos_avisos_van_debajo_de_las_alertas():
    from crypto_tracker.avisos.avisados import Aviso
    from crypto_tracker.nucleo.config import Watch

    vigiladas = [panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 63000.0, 1.0)]
    avisos = {"bitcoin": Aviso(AHORA - timedelta(hours=3), 60000.0, True)}
    html = pagina(_panel(vigiladas=vigiladas, avisos=avisos), AHORA, parado=False)

    assert "Lo último que te avisé" in html
    assert "🔺 Subió a €60.000,00" in html
    assert ">hace 3 h</time>" in html
    assert 'num--sube">+5,00 %<small>desde entonces' in html


def test_sin_avisos_no_sale_esa_parte():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Lo último que te avisé" not in html


def _con_dos():
    from crypto_tracker.inversion.reparto import Trozo

    apilada = [
        (AHORA - timedelta(days=7), {"bitcoin": 50.0, "solana": 50.0}),
        (AHORA, {"bitcoin": 75.0, "solana": 25.0}),
    ]
    trozos = [Trozo("bitcoin", 75, 75, 0), Trozo("solana", 25, 25, 1)]
    return _panel(apilada=apilada, reparto=trozos, tramo="7d")


def test_la_grafica_del_reparto_con_lo_que_ha_cambiado_cada_una():
    html = pagina(_con_dos(), AHORA, parado=False)

    assert "Cómo se ha movido el reparto · 7 d" in html
    assert "<title>Bitcoin: 50,0 % → 75,0 %</title>" in html
    assert 'num--sube">+25,0 pts' in html
    assert 'num--baja">-25,0 pts' in html
    assert html.count('class="apilada__capa"') == 2


def test_la_capa_de_abajo_va_del_suelo_a_su_techo():
    from crypto_tracker.informes.panel_html import _banda

    # Dos puntos: de 50 % a 75 % por arriba y el suelo pegado abajo.
    assert _banda([0, 0], [50, 75]) == "M0.0,90.0 L600.0,45.0 L600.0,180.0 L0.0,180.0 Z"


def test_sin_grafica_del_reparto_con_una_sola_cripto():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Cómo se ha movido el reparto" not in html


def _comparadas():
    desde = AHORA - timedelta(days=7)
    return [
        ("solana", [(desde, 100.0), (AHORA, 112.0)]),
        ("bitcoin", [(desde, 100.0), (AHORA, 95.0)]),
    ]


def test_la_grafica_de_comparar_de_la_mejor_a_la_peor():
    html = pagina(_panel(comparadas=_comparadas(), tramo="7d"), AHORA, parado=False)

    assert "Cómo les ha ido · 7 d" in html
    assert html.count('class="comparar__linea"') == 2
    assert html.index('num--sube">+12,00 %') < html.index('num--baja">-5,00 %')
    # Entre 95 y 112, el 100 cae dentro: lleva su raya.
    assert 'class="comparar__cien"' in html


def test_en_la_de_comparar_se_pueden_quitar_lineas():
    html = pagina(_panel(comparadas=_comparadas(), tramo="7d"), AHORA, parado=False)

    assert (
        '<li data-linea="solana" tabindex="0" role="button" aria-pressed="true"' in html
    )
    # Con tres decimales, que al estirarlas no se vean a saltos.
    assert re.search(r'class="comparar__linea"[^>]* d="M0\.0,\d+\.\d{3} ', html)


def test_sin_comparar_con_una_sola():
    html = pagina(_panel(comparadas=_comparadas()[:1]), AHORA, parado=False)

    assert "Cómo les ha ido" not in html


def test_la_pagina_registra_el_service_worker_solo_en_la_de_siempre():
    html = pagina(_panel(), AHORA, parado=False)

    assert "navigator.serviceWorker.register('sw.js')" in html
    assert "location.pathname === '/'" in html


def test_el_service_worker_marca_la_copia_como_la_lee_la_pagina():
    from crypto_tracker.informes.panel_html import (
        JS,
        SERVICE_WORKER,
        SIN_CONEXION,
    )

    assert f'<html lang="es" {SIN_CONEXION}' in SERVICE_WORKER
    assert f"hasAttribute('{SIN_CONEXION}')" in JS
    # La página tiene que empezar como la busca el service worker.
    assert '<html lang="es">' in pagina(_panel(), AHORA, parado=False)


def _varias(*pares):
    """(cripto, valor, cambio en 24 h), a precio 1."""
    posiciones = [Posicion(c, v, None) for c, v, _ in pares]
    precios = {c: 1.0 for c, _, _ in pares}
    antes = {c: 1 / (1 + x / 100) for c, _, x in pares}
    filas, _ = panel.filas_cartera(posiciones, precios, antes, {})
    return filas


def test_el_mosaico_lleva_cada_una_con_su_color_y_su_fila():
    filas = _varias(("bitcoin", 600, 7.0), ("solana", 300, -2.0), ("cardano", 100, 0))

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert 'id="t-mosaico"' in html
    assert '<button class="pieza pieza--sube-4"' in html
    assert 'data-abre="d-solana"' in html
    assert "pieza pieza--baja-2" in html
    assert "pieza pieza--igual" in html
    assert 'data-corto="SOL">Solana</span>' in html
    assert 'title="Solana: 30,0 % de la cartera, -2,00 % en 24 h"' in html


def test_el_mosaico_con_una_sola_no_sale_y_otras_no_es_boton():
    assert 'id="t-mosaico"' not in pagina(_panel(), AHORA, parado=False)

    filas = _varias(*[(f"c{i}", 100 - i, 1.0) for i in range(panel.PIEZAS + 2)])
    html = pagina(_panel(filas=filas), AHORA, parado=False)
    assert '<span class="pieza pieza--sube-2" style=' in html
    assert 'title="Otras:' in html


def test_el_mosaico_tambien_con_lo_que_ganas():
    filas = [
        panel.Fila("bitcoin", 1, 600, 600, 300, 1.0, 60),
        panel.Fila("solana", 1, 300, 300, 320, 1.0, 30),
        panel.Fila("cardano", 1, 100, 100, None, 1.0, 10),
    ]

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert 'data-tinte="gano" aria-pressed="false">Lo que gano</button>' in html
    # El doble, un 6 % menos y una sin lo que costó.
    assert [html.count(f' data-gano="{n}"') for n in ("sube-4", "baja-1", "vacia")] == [
        1,
        1,
        1,
    ]
    assert '<span class="pieza__pct si-gano">+100,00 %</span>' in html
    assert "+1,00 % en 24 h, -6,25 % desde que compraste" in html


def test_el_mosaico_sin_lo_que_costaron_no_deja_elegir_color():
    filas = [panel.Fila(c, 1, 100, 100, None, 1.0, 50) for c in ("bitcoin", "solana")]

    html = pagina(_panel(filas=filas), AHORA, parado=False)

    assert 'id="t-mosaico"' in html
    assert 'data-tinte="gano"' not in html


def test_la_grafica_marca_lo_que_metiste():
    # Metiste 5.000 y ha ido de 6.001 a 6.010: la raya queda abajo del todo.
    serie = [(AHORA - timedelta(hours=h), 6000.0 + h) for h in range(10, 0, -1)]

    html = pagina(_panel(serie=serie), AHORA, parado=False)

    assert 'class="grafica__metido" x1="0" x2="600" y1="180.0"' in html
    assert '<span class="metido" style="top:100.0%">lo que metiste</span>' in html
    assert 'Lo que metiste: <span class="dinero">€5.000,00</span>' in html


def test_sin_lo_que_costo_no_hay_raya_de_lo_metido():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, None)], {"bitcoin": 60000.0}, {}, {}
    )
    serie = [(AHORA - timedelta(hours=h), 6000.0 + h) for h in range(10, 0, -1)]

    html = pagina(_panel(filas=filas, serie=serie), AHORA, parado=False)

    assert "grafica__metido" not in html.split("</style>")[1]
    assert "grafica__leyenda" not in html.split("</style>")[1]


def test_el_detalle_lleva_el_stop_que_sugiere_el_atr():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 61000.0, 60000.0]},
    )

    html = pagina(
        _panel(filas=filas, stops_atr={"bitcoin": 58500.0}), AHORA, parado=False
    )

    assert 'class="detalle__raya detalle__raya--atr"' in html
    assert 'title="Stop sugerido por el ATR a €58.500,00">📏 €58.500,00' in html
    assert f"<dt>Stop sugerido</dt><dd>{COPIA}€58.500,00</button></dd>" in html


def _matriz(**valores):
    from crypto_tracker.indicadores.correlacion import Correlacion, Matriz

    ids = ["bitcoin", "ethereum", "tether"]
    parejas = {
        ("bitcoin", "ethereum"): Correlacion(valores.get("be", 0.9), 30),
        ("bitcoin", "tether"): Correlacion(valores.get("bt", -0.7), 30),
        ("ethereum", "tether"): None,
    }
    return Matriz(ids, parejas)


def test_la_cuadricula_de_correlacion():
    html = pagina(_panel(correlacion=_matriz()), AHORA, parado=False)

    assert 'id="t-correlacion"' in html
    assert '<span class="corr__nombre" title="Bitcoin">BTC</span>' in html
    assert (
        'class="corr__c corr__c--junta corr__c--fuerte" style="--f:76%" '
        'title="Bitcoin y Ethereum: +0,90">+0,90</span>'
    ) in html
    assert 'title="Bitcoin y Tether: -0,70">-0,70</span>' in html
    assert "Ethereum y Tether: sin días en común" in html
    # (0,9 - 0,7) / 2
    assert "De media <b>+0,10</b>" in html
    assert "Cada una va bastante a lo suyo" in html
    assert "Más juntas: <b>Bitcoin y Ethereum</b>, +0,90" in html


def test_la_lectura_de_la_correlacion_y_sin_matriz():
    html = pagina(_panel(correlacion=_matriz(be=0.9, bt=0.8)), AHORA, parado=False)
    assert "Van casi como una sola" in html

    assert 'id="t-correlacion"' not in pagina(_panel(), AHORA, parado=False)


def _dias_de_histo(*cambios):
    from datetime import date as fecha

    return [
        panel.Dia(fecha(2026, 9, 1) + timedelta(days=i), 100.0, c)
        for i, c in enumerate(cambios)
    ]


def test_el_histograma_de_los_dias_marca_hoy():
    dias = _dias_de_histo(*([0.5] * 12), *([-1.5] * 8))
    # Hoy de 5.880 a 6.000: un +2,04 %
    html = pagina(_panel(calendario=dias, total_antes=5880.0), AHORA, parado=False)

    assert 'id="t-histograma"' in html
    assert "se ha movido más que el 100 % de los días, un día de los movidos" in html
    assert (
        'style="--alto:0.667;--f:48%;--i:0" title="entre -2 % y -1 %: 8 días"' in html
    )
    assert 'title="entre 0 % y +1 %: 12 días"' in html
    assert 'histo__barra--sube histo__barra--hoy" style="--alto:0.000' in html
    # 12 de 0,5 y 8 de 1,5: el 10.º y el 11.º son 0,5
    assert "se mueve menos de un 0,5 %" in html


def test_sin_dias_bastantes_no_hay_histograma():
    html = pagina(_panel(calendario=_dias_de_histo(*([1.0] * 5))), AHORA, parado=False)

    assert 'id="t-histograma"' not in html


def test_las_barras_del_borde_juntan_lo_de_fuera():
    from crypto_tracker.informes.panel_html import _tramo_barra

    assert _tramo_barra(-10, False, -10) == "menos de -9 %"
    assert _tramo_barra(9, True, -3) == "más de +9 %"
    assert _tramo_barra(-1, False, -3) == "entre -1 % y 0 %"


def test_el_detalle_lleva_soporte_resistencia_y_pivote():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 61000.0, 60000.0]},
    )
    # La resistencia se sale de la gráfica: no hay raya, pero sí la cifra.
    niveles = {"bitcoin": panel.Niveles(58500.0, 65000.0, 60500.0)}

    html = pagina(_panel(filas=filas, niveles=niveles), AHORA, parado=False)

    assert 'class="detalle__raya detalle__raya--soporte"' in html
    assert 'class="detalle__raya detalle__raya--pivote"' in html
    assert "detalle__raya--resistencia" not in html.split("</style>")[1]
    assert "como /soporte" in html and ">S €58.500,00</span>" in html
    assert f"<dt>Resistencia</dt><dd>{COPIA}€65.000,00</button></dd>" in html
    assert f"<dt>Pivote</dt><dd>{COPIA}€60.500,00</button></dd>" in html


def test_sin_niveles_el_detalle_sigue_igual():
    html = pagina(_panel(), AHORA, parado=False)

    assert "<dt>Soporte</dt>" not in html
    assert "detalle__raya--pivote" not in html.split("</style>")[1]


def test_las_cifras_de_los_niveles_no_se_pisan():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 61000.0, 60000.0]},
    )
    # El pivote queda pegado al soporte: su raya sí, su cifra no.
    niveles = {"bitcoin": panel.Niveles(58500.0, None, 58600.0)}

    html = pagina(_panel(filas=filas, niveles=niveles), AHORA, parado=False)

    assert 'class="detalle__raya detalle__raya--pivote"' in html
    assert ">P €58.600,00</span>" not in html
    assert 'class="raya raya--soporte raya--derecha"' in html


def test_arriba_del_todo_la_cifra_va_debajo_y_cuenta_para_no_pisar():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [50000.0, 60000.0]},
    )
    # Pivote al 10 % de arriba (su cifra baja) y soporte al 30 %: chocarían.
    niveles = {"bitcoin": panel.Niveles(57000.0, None, 59000.0)}

    html = pagina(_panel(filas=filas, niveles=niveles), AHORA, parado=False)

    assert ">S €57.000,00</span>" in html
    assert ">P €59.000,00</span>" not in html


def _bajo(*vs: float, total: float | None = None):
    serie = [(AHORA - timedelta(days=len(vs) - i), v) for i, v in enumerate(vs)]
    return panel.bajo_record(serie, total, AHORA)


def test_la_tarjeta_de_lejos_del_record():
    b = _bajo(100, 120, 90, 108, total=114.0)

    html = pagina(_panel(bajo_record=b), AHORA, parado=False)

    assert 'id="t-bajo"' in html
    # Lo más hondo, el -25 %, va abajo del todo.
    assert 'class="bajo__peor" style="left:50.0%;top:100.0%"' in html
    assert '<dt>Ahora</dt><dd class="num--baja">-5,00 %</dd>' in html
    assert "<dt>Último récord</dt><dd>hace 3 días</dd>" in html


def test_en_record_lo_dice_y_sin_caida_no_hay_tarjeta():
    html = pagina(_panel(bajo_record=_bajo(100, 80, 120)), AHORA, parado=False)
    assert '<dd class="num--sube">en su récord</dd>' in html
    assert "<dt>Último récord</dt><dd>hoy</dd>" not in html

    html = pagina(_panel(), AHORA, parado=False)
    assert 'id="t-bajo"' not in html


def test_el_detalle_lleva_el_volumen_en_barras():
    # La última barra es el triple de lo normal: va marcada y la cifra avisa.
    v = panel.Volumenes([0.25, 0.0, 0.3, 1.0], 900.0, 300.0, 900.0)
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 61000.0, 60000.0]},
    )

    html = pagina(_panel(filas=filas, volumenes={"bitcoin": v}), AHORA, parado=False)

    cuerpo = html.split("</style>")[1]
    assert cuerpo.count('class="detalle__vol"') == 2
    assert cuerpo.count('class="detalle__vol detalle__vol--fuerte"') == 1
    assert 'x="451.0" y="0.0" width="148.0" height="32.0"' in html
    assert '<dt>Volumen 24 h</dt><dd class="num--aviso">' in html
    assert "×3,0 lo normal del tramo" in html
    assert '<dd class="num--aviso">€900</dd>' in html


def test_sin_volumen_no_hay_barras():
    html = pagina(_panel(), AHORA, parado=False)
    assert "detalle__volumen" not in html.split("</style>")[1]


def test_el_detalle_lleva_el_rsi_de_los_ultimos_dias():
    from datetime import date

    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 61000.0, 60000.0]},
    )
    lista = [(date(2026, 11, 18), 50.0), (date(2026, 11, 19), 100.0)]
    lista.append((date(2026, 11, 20), 75.0))

    html = pagina(
        _panel(filas=filas, rsi_cartera={"bitcoin": lista}), AHORA, parado=False
    )

    # De 0 abajo a 100 arriba, en 40 de alto: 50 a media altura y 100 arriba.
    assert 'd="M0.0,20.0 L300.0,0.0 L600.0,10.0"' in html
    assert 'class="rsi__zona rsi__zona--caliente" x="0" y="0"' in html
    assert "RSI 75 · sobrecompra</span><small>3 días, hasta el 20/11" in html


def test_sin_rsi_el_detalle_no_lo_pinta():
    html = pagina(_panel(), AHORA, parado=False)
    assert 'class="detalle__rsi"' not in html


def test_la_que_vigilas_y_no_tienes_abre_su_grafica():
    vigiladas = [
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, 1.0),
        panel.Vigilada("cardano", Watch("cardano", percent=5), None, None),
    ]
    fila = panel.Fila("solana", 0.0, 150.0, 0.0, None, 1.0, 0.0, larga=[140.0, 150.0])

    html = pagina(
        _panel(vigiladas=vigiladas, sin_tener={"solana": fila}), AHORA, parado=False
    )

    assert 'data-abre="dv-solana"' in html
    detalle = html.split('id="dv-solana"')[1].split("</li>")[0]
    assert "El precio de Solana" in detalle
    assert "Metiste" not in detalle
    # Sin precios guardados no hay nada que abrir.
    assert "dv-cardano" not in html


def test_lo_que_metes_cada_mes():
    meses = [
        panel.Metido(date(2025, 12, 1), 200.0, 0.0),
        panel.Metido(date(2026, 1, 1), 0.0, 50.0),
        panel.Metido(date(2026, 2, 1), 100.0, 0.0),
    ]

    html = pagina(_panel(metido=meses), AHORA, parado=False)

    assert "Has comprado <b>2 de los 3 últimos meses</b>" in html
    assert 'has metido <span class="dinero">€300,00</span>' in html
    assert 'sacado <span class="dinero">€50,00</span>' in html
    assert "<small>dic<i> 25</i></small>" in html
    assert "<small>ene<i> 26</i></small>" in html
    assert "Lo que metes cada mes" not in pagina(_panel(), AHORA, parado=False)


def test_el_tramo_de_antes_en_gris():
    serie = [(AHORA - timedelta(days=7), 6000.0), (AHORA, 6300.0)]
    antes = [(AHORA - timedelta(days=7), 6000.0), (AHORA, 5880.0)]

    html = pagina(_panel(serie=serie, anterior=antes), AHORA, parado=False)

    assert '<path class="grafica__antes"' in html
    assert "Los 7 días de antes: -2,00 %" in html
    sin = pagina(_panel(serie=serie), AHORA, parado=False)
    assert '<path class="grafica__antes"' not in sin
    assert " de antes: " not in sin


def test_una_alerta_en_pausa_lo_dice():
    from crypto_tracker.avisos.puntuales import Puntual

    lista = panel.alertas(
        [
            Puntual(1, "bitcoin", 60000, True, pausada=True),
            Puntual(2, "bitcoin", 90000, True),
        ],
        {"bitcoin": 61000.0},
        None,
    )

    html = pagina(_panel(alertas=lista), AHORA, parado=False)

    assert [a.id for a in lista] == [2, 1]
    assert "En pausa<small>vuelve con /reanudar 1</small>" in html
    assert "sale en el próximo aviso" not in html


def _apunte(id=1, coin="bitcoin", tipo="compra", coste=600.0, cambio=5.0, nota=None):
    return panel.Apunte(id, coin, tipo, 0.01, coste, AHORA, cambio, nota)


def test_todos_los_movimientos_con_su_numero_y_sus_filtros():
    html = movimientos(
        [_apunte(12, nota='el "halving"'), _apunte(3, "solana", "venta", cambio=-4.0)],
        "eur",
    )

    assert "#12" in html and "#3" in html
    assert 'por <span class="dinero">€600,00</span> · a €60.000,00' in html
    assert 'data-nota="el &quot;halving&quot;"' in html
    assert '<option value="solana">Solana</option>' in html
    assert '<option value="venta">Ventas</option>' in html
    # Que baje después de vender es acertar.
    assert 'num--sube">-4,00 %<small>desde que vendiste' in html


def test_todos_los_movimientos_sin_nada_que_filtrar():
    html = movimientos([_apunte(coste=None, cambio=None)], "eur")

    assert "<select" not in html and "<input" not in html
    assert "sin precio" in html


def test_el_boton_de_verlos_todos_solo_si_hay_mas():
    r = panel.Reciente("bitcoin", "compra", 0.01, 60000.0, AHORA, 5.0)

    assert "Ver los 9</button>" in pagina(
        _panel(recientes=[r], movimientos=9), AHORA, parado=False
    )
    assert "Ver los" not in pagina(
        _panel(recientes=[r], movimientos=1), AHORA, parado=False
    )


def test_la_ultima_visita_lleva_lo_que_tienes_y_a_cuanto():
    from crypto_tracker.informes.panel_html import datos_visita

    datos = datos_visita(_panel())

    assert datos == {"moneda": "eur", "simbolo": "€", "c": {"bitcoin": [0.1, 60000.0]}}


def test_la_ultima_visita_sale_oculta_hasta_que_el_js_la_compara():
    html = pagina(_panel(), AHORA, parado=False)

    assert '<p class="visita" data-visita="' in html
    assert 'aria-live="polite" hidden></p>' in html


def test_sin_cartera_no_hay_visita_que_comparar():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert 'class="visita"' not in html


def _con_banco(empate=12.0):
    from crypto_tracker.inversion.deposito import Contra

    contra = Contra(6000.0, 5300.0, 300.0, 3.0, AHORA - timedelta(days=700), empate, 0)
    return panel.Banco(contra, [(1.9, 5000.0)])


def test_la_tarjeta_del_banco_lleva_lo_que_necesita_el_js():
    from crypto_tracker.informes.panel_html import datos_banco

    p = _panel(banco=_con_banco())
    html = pagina(p, AHORA, parado=False)

    assert datos_banco(p) == {"simbolo": "€", "vale": 6000.0, "flujos": [[1.9, 5000.0]]}
    assert "¿Le gana al banco?" in html
    assert 'data-banco-tipo min="0.5" max="10" step="0.5"' in html
    assert 'value="3"' in html
    assert "tendría que dar un <b>12,0 %</b> al año" in html


def test_perdiendo_ni_el_colchon():
    html = pagina(_panel(banco=_con_banco(empate=-4.0)), AHORA, parado=False)

    assert "hasta debajo del colchón" in html


def test_sin_compras_con_precio_no_sale_el_banco():
    assert "¿Le gana al banco?" not in pagina(_panel(), AHORA, parado=False)


def _tu_año(**cambios):
    from crypto_tracker.informes.tarjeta_anual import TarjetaAnual

    datos = dict(
        año=2026,
        hasta=date(2026, 12, 17),
        desde=None,
        total=34.5,
        meses={1: 10.0, 2: -5.0, 3: 0.01},
        mejor=("solana", 80.0),
        mejor_mes=(1, 10.0),
        compras=12,
        ventas=1,
        mejor_compra=("solana", 120.0),
        verdes=9,
        juzgadas=12,
    )
    datos.update(cambios)
    return TarjetaAnual(**datos)


def test_tu_año_en_historias():
    html = pagina(_panel(anual=_tu_año()), AHORA, parado=False)
    plano = " ".join(html.split())

    assert '<button class="anual__historias descargar"' in html
    # Fuera de <main>: el refresco de cada minuto lo cerraría a medias.
    assert html.index('<dialog class="historias"') > html.index("</main>")
    # Portada, total, meses, la mejor, movimientos, la mejor compra y el final.
    assert html.count('<section class="historia ') == 7
    assert plano.count("<span><i></i></span>") == 7
    assert '<p class="historia__enorme num--sube">+34,50 %</p>' in plano
    assert "El mejor, <b>enero</b>" in plano
    assert '<b class="historia__enorme">12</b><span>compras</span>' in plano
    assert '<b class="historia__enorme">1</b><span>venta</span>' in plano
    assert "9 de 12 de tus compras del año van en verde" in plano
    assert "¡Feliz 2027!" in plano


def test_historias_sin_lo_que_falta_y_en_enero():
    from datetime import datetime as dt

    año = _tu_año(
        hasta=None,
        total=None,
        meses={},
        mejor=None,
        mejor_mes=None,
        compras=0,
        ventas=0,
        mejor_compra=("bitcoin", -10.0),
    )
    enero = dt(2027, 1, 5, 12, tzinfo=timezone.utc)
    html = pagina(_panel(anual=año), enero, parado=False)

    # Solo la portada, la mejor compra y el final.
    assert html.count('<section class="historia ') == 3
    assert "Así fue tu 2026" in html
    assert 'num--baja">-10,00 %' in html
    assert '<dialog class="historias"' not in pagina(_panel(), AHORA, parado=False)


def test_las_historias_se_quedan_quietas_sin_movimiento():
    html = pagina(_panel(anual=_tu_año()), AHORA, parado=False)

    quieto = html[html.index("@media (prefers-reduced-motion: reduce)") :]
    assert ".historias__barras .actual i { width: 100%; }" in quieto
    # Las teclas del panel no valen con ellas abiertas.
    assert "if (e.target.closest('.historias')) return;" in html


def test_tu_año_en_el_panel():
    html = pagina(_panel(anual=_tu_año()), AHORA, parado=False)

    assert "Tu 2026" in html
    assert 'num--sube">+34,50 %<small>del 1 de enero a hoy' in html
    assert 'title="Enero: +10,00 %"' in html
    assert 'anual__barra--baja" style="--alto:50"' in html
    # Uno casi plano lleva un mínimo para verse, y los meses sin precios, nada.
    assert 'style="--alto:4"' in html
    assert 'title="Abril: sin precios"' in html
    assert "Solana · +80,00 %" in html
    assert "12 compras" in html and "y 1 venta<" in html
    assert "9 de 12 van en verde" in html
    # Va arriba, debajo de la cabecera.
    assert html.index("Tu 2026") < html.index('id="t-grafica"')


def test_tu_año_si_empezo_a_mitad():
    html = pagina(
        _panel(anual=_tu_año(desde=date(2026, 5, 3), hasta=None, mejor=None)),
        AHORA,
        parado=False,
    )

    assert "desde el 03/05, el primer día con precios" in html
    assert "La que mejor fue" not in html


def test_sin_tu_año_no_sale():
    assert 'class="anual__total' not in pagina(_panel(), AHORA, parado=False)


def test_las_de_abajo_entran_al_llegar_a_ellas():
    from crypto_tracker.informes.panel_html import CSS, JS

    # Solo si el navegador sabe: si no, la clase no se pone y entran como siempre.
    assert "CSS.supports('animation-timeline: view()')" in JS
    assert "marcarAsoma();\n  // pagehide" in JS
    assert "pintarVisita();\n        marcarAsoma();" in JS
    assert "animation-timeline: view();" in CSS
    # Y al imprimir, nada a medio aparecer.
    impreso = "@page { margin: 14mm; }\n  .tarjeta.seccion.asoma { animation: none; }"
    assert impreso in CSS


def test_vibra_al_hacer_cosas_con_el_dedo():
    from crypto_tracker.informes.panel_html import JS

    # Solo donde hay con qué, y nada si has pedido menos movimiento.
    assert "if (!navigator.vibrate) return;" in JS
    assert "vibrar('error');\n    boton.classList.remove('temblor');" in JS
    for que in ("coge", "hueco", "suelta", "pliega", "fiesta"):
        assert f"vibrar('{que}');" in JS


def test_los_textos_no_dejan_una_palabra_sola():
    from crypto_tracker.informes.panel_html import CSS

    assert "p, li, dd, small { text-wrap: pretty; }" in CSS
    assert "text-wrap: balance;" in CSS
    pastilla = CSS[CSS.index(".pastilla {") :]
    assert "white-space: nowrap;" in pastilla[: pastilla.index("}")]
    leyenda = CSS[CSS.index(".anillo__leyenda b {") :]
    assert "white-space: nowrap;" in leyenda[: leyenda.index("}")]


def test_el_tramo_de_un_año():
    assert ">1 año</button>" not in pagina(_panel(), AHORA, parado=False)
    assert ">1 año</button>" in pagina(_panel(hay_largo=True), AHORA, parado=False)

    serie = [(AHORA - timedelta(days=d), 1000.0 + d) for d in range(364, -1, -1)]
    html = pagina(_panel(tramo="365d", serie=serie), AHORA, parado=False)

    assert 'data-tramo="365d" aria-pressed="true">1 año</button>' in html
    assert "Los últimos 12 meses" in html
    # Con el año: si no, las dos puntas dirían el mismo día.
    desde, hasta = serie[0][0].astimezone(), serie[-1][0].astimezone()
    assert f"<span>{desde:%d/%m/%y}</span>" in html
    assert f"<span>{hasta:%d/%m/%y}</span>" in html


def test_los_dias_con_movimientos_llevan_un_punto_y_lo_que_hiciste():
    import json
    from html import unescape

    from crypto_tracker.inversion.movimientos import Movimiento

    hoy = AHORA.date()
    ayer = hoy - timedelta(days=1)
    dias = [panel.Dia(ayer, None, None), panel.Dia(hoy, 5100.0, 2.0)]
    movs = [
        Movimiento(1, "bitcoin", "compra", 0.1, 5000.0, None, AHORA),
        Movimiento(2, "bitcoin", "traspaso", 0.001, None, None, AHORA),
        Movimiento(3, "solana", "venta", 2.0, 300.0, None, AHORA - timedelta(days=1)),
    ]
    html = pagina(
        _panel(calendario=dias, por_dia=panel.por_dia(movs)), AHORA, parado=False
    )

    de_ayer, de_hoy = [
        json.loads(unescape(x.split('"')[0])) for x in html.split('data-hechos="')[1:]
    ]
    assert de_ayer == [["▼", "venta", "Venta de Solana", "2 por €300,00"]]
    assert de_hoy == [
        ["▲", "compra", "Compra de Bitcoin", "0,1 por €5.000,00"],
        ["⇢", "traspaso", "Traspaso de Bitcoin", "0,001"],
    ]
    # Aunque ese día no tenga precio, se puede tocar.
    assert 'data-valor="" data-cambio="sin dato"' in html
    assert ": +2,00 % · 2 movimientos" in html
    assert "Los del punto son los que apuntaste algo" in html


def _indices(*valores):
    from crypto_tracker.indicadores.miedo import Indice

    hoy = AHORA.date()
    clases = {12: "Extreme Fear", 30: "Fear", 50: "Neutral"}
    return [
        Indice(v, clases.get(v, "Greed"), hoy - timedelta(days=len(valores) - 1 - i))
        for i, v in enumerate(valores)
    ]


def test_la_tarjeta_del_miedo():
    p = _panel(indices=_indices(50, 70, 50, 30, 12, 12, 30))
    plano = " ".join(pagina(p, AHORA, parado=False).split())

    assert "Miedo y codicia · 30" in plano
    assert 'id="t-miedo"' in plano
    assert plano.count('class="miedo__zona ') == 5
    assert 'class="miedo__hoy miedo__hoy--1"' in plano
    assert 'De media, <b class="num">36</b> en 7 días · 2 en miedo extremo.' in plano


def test_sin_una_semana_del_miedo_no_hay_tarjeta():
    html = pagina(_panel(indices=_indices(50, 30, 12)), AHORA, parado=False)
    assert 'id="t-miedo"' not in html


def test_en_navidad_nieva_y_se_puede_quitar():
    html = pagina(_panel(), datetime(2026, 12, 24, 12, tzinfo=timezone.utc), False)

    assert '<div class="nieve" aria-hidden="true"><span' in html
    assert 'class="quitar-nieve"' in html
    # Dentro de <main> el refresco de cada minuto la cortaría.
    assert html.index('<div class="nieve"') > html.index("</main>")


def test_en_nochevieja_hay_fuegos_y_el_boton_quita_los_dos():
    html = pagina(_panel(), datetime(2026, 12, 31, 12, tzinfo=timezone.utc), False)

    assert '<div class="fuegos" aria-hidden="true"><i' in html
    assert html.count('<b style="--ang:') == 7 * 14
    assert html.index('<div class="fuegos"') > html.index("</main>")
    assert 'aria-pressed="true">nieve y fuegos</button>' in html


def test_en_navidad_hay_nieve_pero_no_fuegos():
    html = pagina(_panel(), datetime(2026, 12, 24, 12, tzinfo=timezone.utc), False)

    assert '<div class="fuegos"' not in html
    assert 'aria-pressed="true">nieve</button>' in html


def test_la_onda_solo_con_el_dedo_y_en_los_botones_con_fondo():
    from crypto_tracker.informes.panel_html import CON_ONDA, CSS, JS

    assert "if (e.pointerType !== 'touch') return;" in JS
    assert f"e.target.closest('{CON_ONDA}')" in JS
    # Los del pie son texto subrayado: con una mancha quedarían raros.
    assert ".colores" not in CON_ONDA and ".quitar-nieve" not in CON_ONDA
    assert ".con-onda { position: relative; overflow: hidden;" in CSS


def test_lo_primero_es_saltar_a_las_tarjetas():
    html = pagina(_panel(), AHORA, parado=False)
    cuerpo = html[html.index("<body") :]

    assert cuerpo.split("\n")[1] == (
        '<a class="saltar" href="#t-grafica">Saltar a las tarjetas</a>'
    )
    assert 'id="t-grafica"' in html


def _hace_un_año(valor, hoy, puesto):
    from datetime import date

    from crypto_tracker.inversion.cartera import Entonces, Valor

    return Entonces(date(2025, 12, 22), [Valor("bitcoin", valor)], [], hoy, puesto)


def test_tal_dia_como_hoy_hace_un_año():
    html = pagina(_panel(hace_un_año=_hace_un_año(4000, 6000, 500)), AHORA, False)
    plano = " ".join(html.split())

    assert (
        "📅 Tal día como hoy en 2025, lo que tenías valía "
        '<b><span class="dinero">€4.000,00</span></b>; hoy, '
        '<b class="sube">+50,00 %</b>, y has metido '
        '<span class="dinero">€500,00</span> desde entonces'
    ) in plano


def test_hace_un_año_sin_meter_ni_sacar_y_sin_datos():
    html = pagina(_panel(hace_un_año=_hace_un_año(8000, 6000, 0)), AHORA, False)
    assert '<b class="baja">-25,00 %</b></p>' in html

    assert 'class="hace-un-año"' not in pagina(_panel(), AHORA, False)
    # Sin movimientos con fecha, son las cantidades de hoy.
    supuesto = _panel(
        hace_un_año=_hace_un_año(8000, 6000, 0), hace_un_año_supuesto=True
    )
    assert "en 2025, lo que tienes valía" in pagina(supuesto, AHORA, False)
    sin_hoy = _panel(hace_un_año=_hace_un_año(8000, None, 0))
    assert 'class="hace-un-año"' not in pagina(sin_hoy, AHORA, False)


def test_el_resto_del_año_no_nieva():
    html = pagina(_panel(), datetime(2026, 10, 1, 12, tzinfo=timezone.utc), False)

    assert '<div class="nieve"' not in html
    assert 'class="quitar-nieve"' not in html


def test_el_numero_del_icono_cuenta_las_que_estan_a_punto():
    alertas = [
        panel.Alerta(1, "bitcoin", 60500.0, True, 60000.0),
        panel.Alerta(2, "bitcoin", 90000.0, True, 60000.0),
    ]

    html = pagina(_panel(alertas=alertas), AHORA, False)

    assert 'data-a-punto="1"' in html
    assert 'data-a-punto="0"' in pagina(_panel(), AHORA, False)


def test_cuanto_se_mueve_cada_una():
    meneos = [
        panel.Meneo("solana", 8.0, 240.0, 35.0),
        panel.Meneo("bitcoin", 2.0, 120.0, -5.0),
    ]
    plano = " ".join(pagina(_panel(meneos=meneos), AHORA, parado=False).split())

    assert 'data-tarjeta="meneo"' in plano
    # La barra va contra la que más se mueve: bitcoin, a la cuarta parte.
    assert '<li class="meneo__fila" style="--hecho:100.0"><b>Solana</b>' in plano
    assert 'style="--hecho:25.0"><b>Bitcoin</b>' in plano
    assert "± 8,0 % al día" in plano
    assert 'unos <span class="dinero">€240,00</span> de lo tuyo' in plano
    # Un 35 % más que antes se dice; un 5 % es el baile de siempre.
    assert "de lo tuyo · más que hace dos semanas" in plano
    assert plano.count("hace dos semanas") == 1


def test_sin_dias_no_sale_cuanto_se_mueve():
    assert 'id="t-meneo"' not in pagina(_panel(), AHORA, parado=False)


def test_la_tarjeta_lo_que_vendiste():
    from crypto_tracker.inversion.movimientos import Movimiento

    movs = [
        Movimiento(1, "bitcoin", "venta", 0.05, 3000.0, None, AHORA),
        Movimiento(2, "solana", "venta", 5.0, 400.0, None, AHORA),
    ]
    v = panel.vendido(movs, {"bitcoin": 80000.0, "solana": 60.0})
    plano = " ".join(pagina(_panel(vendido=v), AHORA, parado=False).split())

    assert 'data-tarjeta="vendido"' in plano
    assert (
        'Si no hubieras vendido, hoy tendrías <b><span class="dinero">€900,00' in plano
    )
    # Bitcoin te daría hoy más: en rojo. Solana menos: en verde.
    assert (
        '<b>Bitcoin</b><span class="vendido__dif num num--baja">'
        '+<span class="dinero">€1.000,00</span>'
    ) in plano
    assert (
        '<span class="vendido__dif num num--sube"><span class="dinero">-€100,00'
        in plano
    )
    assert 'Hoy, <span class="dinero">€4.000,00</span> por 0,05' in plano
    assert plano.index("<b>Bitcoin</b>") < plano.index("<b>Solana</b>")


def test_bien_vendido_y_sin_ventas():
    from crypto_tracker.inversion.movimientos import Movimiento

    movs = [Movimiento(1, "solana", "venta", 5.0, 400.0, None, AHORA)]
    v = panel.vendido(movs, {"solana": 60.0})
    plano = " ".join(pagina(_panel(vendido=v), AHORA, parado=False).split())

    assert 'Bien vendido: hoy te darían <b><span class="dinero">€100,00' in plano
    assert 'id="t-vendido"' not in pagina(_panel(), AHORA, parado=False)


def test_tus_mejores_y_peores_compras():
    from crypto_tracker.inversion import pelotazo
    from crypto_tracker.inversion.movimientos import Movimiento

    cuando = datetime(2026, 3, 12, 12, tzinfo=timezone.utc)
    movs = [
        Movimiento(1, "solana", "compra", 10.0, 500.0, None, cuando),
        Movimiento(2, "bitcoin", "compra", 0.1, 8000.0, None, cuando),
    ]
    p = panel.podio(pelotazo.jugadas(movs, {"solana": 110.0, "bitcoin": 60000.0}))
    plano = " ".join(pagina(_panel(podio=p), AHORA, parado=False).split())

    assert 'data-tarjeta="podio"' in plano
    assert (
        '<li class="podio__fila"><b>Solana</b>'
        '<span class="podio__pct num--sube">+120,00 %</span>'
        '<small>12/03/26 · <span class="dinero">€500,00</span> → '
        '<span class="dinero">€1.100,00</span></small></li>'
    ) in plano
    assert '<span class="podio__pct num--baja">-25,00 %</span>' in plano
    assert (
        plano.index("Las mejores") < plano.index("Solana") < plano.index("Las peores")
    )


def test_con_una_compra_no_hay_podio():
    assert 'id="t-podio"' not in pagina(_panel(), AHORA, parado=False)


def test_los_centimos_del_total_van_aparte():
    from crypto_tracker.informes.panel_html import partir_centimos

    assert partir_centimos("€7.300,45") == ("€7.300", ",45")
    assert partir_centimos("-$0,0123") == ("-$0", ",0123")
    assert partir_centimos("€7.300") == ("€7.300", "")
    assert partir_centimos("—") == ("—", "")


def test_los_title_salen_en_una_burbuja_propia():
    html = pagina(_panel(), AHORA, parado=False)

    assert "burbuja.setAttribute('role', 'tooltip');" in html
    assert "con.removeAttribute('title');" in html
    # Con el dedo: la pastilla de una fila que se abre saca la burbuja y no la abre.
    assert "e.stopPropagation();" in html
    assert ".burbuja--sale { animation: burbuja" in html


def test_lo_que_vigilo_con_el_rango_del_dia():
    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            rango=panel.RangoDia(58000.0, 62000.0, 0.5),
        ),
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'title="En 24 h, entre €58.000,00 y €62.000,00"' in html
    assert 'rango-dia__punto--sube" style="--donde:50.0%"' in html
    # Sin precios de 24 h, sin barra.
    assert html.count('class="rango-dia"') == 1


def test_se_pliegan_todas_de_una_vez():
    html = pagina(_panel(), AHORA, parado=False)

    assert "<dt><kbd>A</kbd></dt><dd>Plegar o desplegar todas las tarjetas</dd>" in html
    assert '<button class="plegar-todas" type="button">plegar todas</button>' in html
    assert "if (e.target.closest('.plegar-todas')) return plegarTodas();" in html
    # Las que hoy no salen se quedan como estaban.
    assert "return aqui.indexOf(k) < 0;" in html


def test_lo_que_vigilo_con_la_cuenta_td():
    from crypto_tracker.indicadores.td import Td

    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            td=Td("baja", 8, True, 60000.0, None),
        ),
        panel.Vigilada(
            "solana",
            Watch("solana", percent=5),
            150.0,
            1.0,
            td=Td("sube", 9, True, 150.0, None),
        ),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert "le falta 1 para el nueve" in html
    assert 'pastilla--neutro pastilla--rsi" title="Como /td: 8 cierres' in html
    assert ">🔢 TD 8/9 ↓</span>" in html
    # Nueve al alza: posible techo, en rojo.
    assert "completado el nueve al alza, posible techo" in html
    assert 'pastilla--baja pastilla--rsi" title="Como /td: hoy' in html


def test_lo_que_vigilo_con_lo_lejos_del_maximo():
    cuando = AHORA - timedelta(days=20)
    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            maximo=panel.Maximo(66000.0, cuando, 90, 9.09),
        ),
        panel.Vigilada(
            "solana",
            Watch("solana", percent=5),
            150.0,
            1.0,
            maximo=panel.Maximo(150.0, AHORA, 90, 0.0),
        ),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert ">🏔️ a -9,09 % del máximo</span>" in html
    assert "Lo más alto de los últimos 90 días: €66.000,00 el " in html
    assert 'pastilla--sube pastilla--rsi" title="Lo más alto' in html
    assert ">🏔️ en máximos de 90 días</span>" in html


def test_lo_que_vigilo_con_un_pico_de_volumen():
    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            60000.0,
            1.0,
            volumen=panel.PicoVolumen(84e9, 30e9),
        ),
        panel.Vigilada("solana", Watch("solana", percent=5), 150.0, 1.0),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert ">📢 volumen ×2,8</span>" in html
    assert (
        "Se han negociado €84.000 millones en 24 h, 2,8 veces lo normal de 30 días "
        "(€30.000 millones)" in html
    )
    assert html.count("📢 volumen ×") == 1


def test_lo_que_vigilo_con_un_cruce_del_macd():
    def macd(hace, arriba):
        hist = 1.0 if arriba else -1.0
        return macd_.Macd(hist, 0.0, 100.0, -hist, hace, 90)

    vigiladas = [
        panel.Vigilada(
            "bitcoin", Watch("bitcoin", percent=5), 1.0, 1.0, macd=macd(0, True)
        ),
        panel.Vigilada(
            "solana", Watch("solana", percent=5), 1.0, 1.0, macd=macd(2, False)
        ),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert ">MACD ↗ hoy</span>" in html
    assert "Como /macd: hoy ha pasado por encima de su señal, coge empuje" in html
    assert (
        'pastilla--baja pastilla--rsi" title="Como /macd: hace 2 días ha caído' in html
    )
    assert ">MACD ↘ hace 2 d</span>" in html


def test_lo_que_vigilo_con_una_divergencia():
    from crypto_tracker.indicadores.divergencia import Par, Pico

    def par(maximos):
        antes = Pico(date(2026, 11, 20), 140.0, 72.4)
        ahora = Pico(date(2026, 12, 10), 141.0, 61.6)
        if not maximos:
            antes, ahora = Pico(antes.dia, 100.0, 28.0), Pico(ahora.dia, 99.0, 35.0)
        return Par(antes, ahora, maximos)

    vigiladas = [
        panel.Vigilada(
            "bitcoin", Watch("bitcoin", percent=5), 1.0, 1.0, divergencia=par(True)
        ),
        panel.Vigilada(
            "solana",
            Watch("solana", percent=5),
            1.0,
            1.0,
            divergencia=par(False),
            divergencia_abierta=True,
        ),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert ">⚠️ divergencia bajista</span>" in html
    assert (
        "el 10/12 hizo un máximo más alto que el del 20/11, pero el RSI bajó de 72 a "
        "62: le falta fuerza a la subida" in html
    )
    assert ">⚠️ divergencia alcista</span>" in html
    assert "subió de 28 a 35: a la bajada le falta fuerza. El pico es de hace" in html


def test_lo_que_vigilo_con_la_vela_de_ayer():
    from crypto_tracker.indicadores.patron import Patron
    from crypto_tracker.indicadores.velas import Vela

    vela = Vela(AHORA - timedelta(days=1), 100.0, 103.5, 90.0, 103.0)
    vigiladas = [
        panel.Vigilada(
            "bitcoin",
            Watch("bitcoin", percent=5),
            1.0,
            1.0,
            vela=Patron("martillo", vela),
        ),
        panel.Vigilada(
            "solana", Watch("solana", percent=5), 1.0, 1.0, vela=Patron("doji", vela)
        ),
    ]

    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert ">🔨 martillo ayer</span>" in html
    assert (
        'pastilla--sube pastilla--rsi" title="Como /patron: la vela de ayer, '
        "martillo. Cayó mucho y lo recuperó casi todo" in html
    )
    assert (
        'pastilla--neutro pastilla--rsi" title="Como /patron: la vela de ayer, doji'
        in html
    )


def test_el_detalle_lleva_los_botones_para_pasar_a_otra():
    html = pagina(_panel(), AHORA, parado=False)

    detalle = html[html.index('id="d-bitcoin"') :]
    # Escondidos hasta que el JS sepa cuáles hay al lado.
    assert detalle.index('<div class="vecinas" hidden>') < detalle.index("</li>")
    assert 'data-paso="-1" hidden' in detalle and 'data-paso="1" hidden' in detalle


def test_los_precios_se_copian_al_tocarlos():
    vigiladas = [
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60000.0, None),
        panel.Vigilada("solana", Watch("solana", percent=5), None, None),
    ]
    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert f'data-k="p-bitcoin">{COPIA}€60.000,00</button>' in html
    # Sin precio no hay nada que copiar.
    assert 'data-k="p-solana">—' in html


def test_la_estrella_para_fijar_lo_que_vigilas():
    dos = [
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60000.0, None),
        panel.Vigilada("solana", Watch("solana", percent=5), 120.5, None),
    ]
    html = pagina(_panel(vigiladas=dos), AHORA, parado=False)

    assert 'data-estrella="solana" aria-pressed="false"' in html
    assert 'aria-label="Fijar Solana arriba"' in html
    # Va en el código de llevar los ajustes a otro sitio.
    assert '"panel-estrellas"' in html
    # Con una sola no hay nada que ordenar.
    sola = pagina(_panel(vigiladas=dos[:1]), AHORA, parado=False)
    assert "data-estrella=" not in sola


def test_el_precio_medio_en_escalones():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [60000.0, 50000.0, 60000.0]},
    )
    pasos = [panel.PasoMedio(0, 0.5, 40000.0), panel.PasoMedio(0.5, 1, 50000.0)]
    html = pagina(
        _panel(filas=filas, pasos_medio={"bitcoin": pasos}), AHORA, parado=False
    )

    # Un solo trazo con el salto en medio, y la escala le hace sitio al de antes.
    assert html.count('<polyline class="detalle__medio"') == 1
    assert ",120.0 300.0,120.0 300.0,60.0 600.0,60.0" in html
    assert "la raya; al empezar, €40.000,00" in html


def test_el_precio_medio_con_un_hueco_son_dos_trazos():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [60000.0, 50000.0]},
    )
    pasos = [panel.PasoMedio(0.1, 0.2, 40000.0), panel.PasoMedio(0.5, 1, 50000.0)]
    html = pagina(
        _panel(filas=filas, pasos_medio={"bitcoin": pasos}), AHORA, parado=False
    )

    assert html.count('<polyline class="detalle__medio"') == 2
    assert "la raya, desde que entraste" in html


def test_conversor_con_las_tuyas_y_las_que_vigilas():
    vigiladas = [
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 60001.0, None),
        panel.Vigilada("solana", Watch("solana", percent=5), 120.5, None),
        panel.Vigilada("cardano", Watch("cardano", percent=5), None, None),
    ]
    html = pagina(_panel(vigiladas=vigiladas), AHORA, parado=False)

    assert 'id="t-conversor"' in html
    assert '<option value="bitcoin" data-cuesta="60000.0">Bitcoin</option>' in html
    assert '<option value="solana" data-cuesta="120.5">Solana</option>' in html
    assert html.count("data-cuesta=") == 2


def test_conversor_sin_precios_no_sale():
    html = pagina(_panel(filas=[]), AHORA, parado=False)

    assert 'id="t-conversor"' not in html


def test_tu_proxima_compra():
    from html import unescape

    huecos = [
        panel.Hueco("bitcoin", 6000.0, 60.0, 60000.0),
        panel.Hueco("solana", 0.0, 40.0, None),
    ]
    html = pagina(_panel(huecos=huecos), AHORA, parado=False)

    assert 'id="t-proxima"' in html
    assert html.count('class="proxima__fila"') == 2
    assert '"monedas": [{"valor": 6000.0, "objetivo": 60.0, "precio": 60000.0}' in (
        unescape(html)
    )
    assert 'id="t-proxima"' not in pagina(_panel(), AHORA, parado=False)


@pytest.mark.parametrize(
    "precio, saca, tope, paso",
    [(60000.0, 100, 600, 5), (2000.0, 3.5, 20, 0.5), (1_000_000.0, 1650, 10000, 50)],
)
def test_lo_que_dura_abre_con_unos_cinco_años(precio, saca, tope, paso):
    from crypto_tracker.informes.panel_html import datos_dura

    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, None)], {"bitcoin": precio}, {}, {}
    )
    p = _panel(filas=filas)
    d = datos_dura(p)

    assert (d["saca"], d["tope"], d["paso"]) == (saca, tope, paso)
    assert 'id="t-dura"' in pagina(p, AHORA, parado=False)


def test_con_casi_nada_no_hay_que_ver_lo_que_dura():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, None)], {"bitcoin": 900.0}, {}, {}
    )

    assert 'id="t-dura"' not in pagina(_panel(filas=filas), AHORA, parado=False)
    assert 'id="t-dura"' not in pagina(_panel(filas=[]), AHORA, parado=False)


def test_tu_historia():
    hitos = [
        panel.Hito(AHORA - timedelta(days=400), "primera", "bitcoin", 600.0, 20.0),
        panel.Hito(AHORA - timedelta(days=90), "numero", "solana", None, None, 25),
        panel.Hito(AHORA - timedelta(days=5), "record", None, 7000.0),
    ]
    html = pagina(_panel(hitos=hitos), AHORA, parado=False)

    assert "<strong>Tu primera compra: Bitcoin</strong>" in html
    assert (
        '<small>por <span class="dinero">€600,00</span> · '
        '<span class="num--sube">+20,00 %</span> desde entonces</small>' in html
    )
    assert "Tu compra número 25: Solana</strong><small></small>" in html
    assert "Lo más que ha valido tu cartera" in html
    assert "<strong>Hoy, 1 año y 1 mes después</strong>" in html
    assert 'id="t-historia"' not in pagina(_panel(), AHORA, parado=False)


def test_llevar_los_ajustes_a_otro_sitio():
    from crypto_tracker.informes import panel_html

    html = pagina(_panel(), AHORA, parado=False)

    assert 'class="llevar-ajustes"' in html
    # Fuera de <main>, o el refresco lo cerraría a medias.
    assert html.index("</main>") < html.index('<dialog class="atajos llevar"')
    # Lo que es de cada dispositivo se queda en él.
    assert panel_html.CLAVE not in panel_html.AJUSTES
    assert "panel-avisos" not in panel_html.AJUSTES
    assert "panel-tramo" in panel_html.AJUSTES


def test_el_orden_de_las_tarjetas_no_pisa_el_de_la_cartera():
    from crypto_tracker.informes import panel_html

    assert panel_html.ORDEN not in [f"panel-{k}" for k in panel_html.RECORDADOS]


def _con_grafica(metido, valores):
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 1.0, metido)], {"bitcoin": valores[-1]}, {}, {}
    )
    serie = [(AHORA - timedelta(hours=9 - i), v) for i, v in enumerate(valores)]
    return pagina(_panel(filas=filas, serie=serie), AHORA, parado=False)


def test_la_grafica_cambia_de_color_en_lo_que_metiste():
    html = _con_grafica(150.0, [100.0, 200.0, 180.0])

    assert '<div class="grafica grafica--sube grafica--dos">' in html
    # A media altura, justo donde va la raya.
    assert '<stop offset="50.0%" class="dos--sube"/>' in html
    assert '<stop offset="50.0%" class="dos--baja"/>' in html


def test_la_grafica_va_en_rojo_si_pierdes_aunque_hoy_suba():
    html = _con_grafica(150.0, [100.0, 110.0, 120.0])

    assert '<div class="grafica grafica--baja grafica--dos">' in html


def test_sin_saber_lo_que_metiste_la_grafica_va_de_un_color():
    html = _con_grafica(None, [100.0, 200.0, 180.0])

    assert '<div class="grafica grafica--sube">' in html
    assert 'id="dos-linea"' not in html


def test_la_letra_mas_grande():
    from crypto_tracker.informes import panel_html

    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="letra" type="button" aria-pressed="false">' in html
    # Ninguna se queda fuera por ir en píxeles a secas.
    assert not re.search(r"font(-size)?: [^;(]*\d+px", panel_html.CSS)
    assert ":root[data-letra] { --letra: 1.2; }" in panel_html.CSS
    assert panel_html.LETRA in panel_html.AJUSTES


def test_cada_tarjeta_sale_en_un_solo_apartado():
    from crypto_tracker.informes import panel_html

    puestas = [k for _, suyas in panel_html.APARTADOS.values() for k in suyas]

    assert sorted(puestas) == sorted(panel_html.PLEGABLES)


def test_los_apartados_sin_tarjetas_no_salen():
    html = pagina(_panel(), AHORA, parado=False)
    nav = html.split('<nav class="apartados')[1].split("</nav>")[0]

    assert 'data-apartado="" aria-pressed="true">Todo<' in nav
    assert 'data-apartado="cartera"' in nav and 'data-apartado="mercado"' in nav
    # Sin compras apuntadas no hay nada que vender ni que ahorrar.
    assert 'data-apartado="hacienda"' not in nav


def test_el_apartado_se_pone_antes_de_pintar_y_se_lleva():
    from crypto_tracker.informes import panel_html

    html = pagina(_panel(), AHORA, parado=False)

    assert html.index("dataset.apartado = apartado") < html.index("<style>")
    assert panel_html.APARTADO in panel_html.AJUSTES


def _con_linea(linea):
    [fila] = _panel().filas
    return pagina(_panel(filas=[replace(fila, larga=linea)]), AHORA, parado=False)


def test_la_grafica_del_detalle_lleva_con_que_hacer_la_alerta():
    html = _con_linea([58000.0, 62000.0, 60000.0])

    # El suelo es tu precio medio, que también cabe en la gráfica.
    assert (
        'data-alerta="bitcoin" data-suelo="50000.0" data-techo="62000.0" '
        'data-simbolo="€"' in html
    )
    assert "se copia su <code>/alerta</code>" in html


def test_con_el_precio_plano_no_hay_alerta_que_copiar():
    html = _con_linea([50000.0, 50000.0])

    assert 'class="detalle__zona">' in html
    assert 'data-alerta="bitcoin"' not in html


def test_el_buscador_tambien_hace_cosas():
    html = pagina(_panel(), AHORA, parado=False)

    assert "Una cripto, una tarjeta u «oscuro»" in html
    for orden in ("Tema oscuro", "Tapar las cifras", "Imprimir o guardar en PDF"):
        assert f"'{orden}'" in html
    # Con una cripto encontrada, Intro no cambia nada.
    assert "if (!filas || !van.firstChild.dataset.orden)" in html


def test_lo_que_has_ido_juntando():
    hace = [AHORA - timedelta(days=d) for d in (100, 50, 0)]
    btc = panel.Juntado("bitcoin", list(zip(hace, (0, 2, 2), strict=True)), 2, 2)
    eth = panel.Juntado("ethereum", list(zip(hace, (0, 1, 4), strict=True)), 4, 1)

    html = pagina(_panel(juntado=[btc, eth]), AHORA, parado=False)
    tarjeta = html.split('id="t-juntado"')[1].split("</section>")[0]

    assert "En los últimos 30 días tienes más <b>Ethereum</b>." in tarjeta
    # A mitad de tramo pasa de nada a todo lo que tiene.
    assert 'd="M0,56.0H0.0V56.0H150.0V0.0H300.0V0.0"' in tarjeta
    assert "igual que hace 30 días" in tarjeta
    assert '<span class="dinero">+3</span> en 30 días' in tarjeta
    assert 'id="t-juntado"' not in pagina(_panel(), AHORA, parado=False)


def test_el_boton_de_taparse_solo():
    from crypto_tracker.informes import panel_html

    html = pagina(_panel(), AHORA, parado=False)

    assert '<button class="taparse-solo" type="button" aria-pressed="false"' in html
    assert "pasas 5 minutos sin tocar nada" in html
    # Como las cifras tapadas: lo decides en cada dispositivo.
    assert panel_html.SOLO not in panel_html.AJUSTES


def test_el_ancho_de_las_tarjetas_se_recuerda():
    from crypto_tracker.informes import panel_html

    html = pagina(_panel(), AHORA, parado=False)
    cabeza = html.split("</head>")[0]

    # Antes de pintar, para que no den un salto al recargar.
    assert "localStorage.getItem('panel-anchos')" in cabeza
    assert "function ponerAnchos(lista)" in cabeza
    assert panel_html.ANCHOS in panel_html.AJUSTES


def test_cada_pieza_del_mosaico_lleva_su_ficha():
    filas = [
        panel.Fila("bitcoin", 2, 300, 600, 300, 7.0, 60, [1.0, 2.0]),
        panel.Fila("solana", 1, 300, 300, 400, None, 30),
        panel.Fila("cardano", 1, 100, 100, None, 1.0, 10),
    ]

    html = pagina(_panel(filas=filas), AHORA, parado=False)
    btc, sol, ada = re.findall(
        r'<button class="pieza .*?<template>(.*?)</template></button>', html, re.S
    )

    assert "<dt>Precio</dt><dd>€300,00</dd>" in btc
    assert "<dt>Ganas</dt>" in btc and "+100,00 %" in btc and "<svg" in btc
    # Lo que es tuyo, con su clase para que se tape con el ojo.
    assert '<dt>Lo que tienes</dt><dd><span class="dinero">€600,00</span>' in btc
    assert '<dt>Pierdes</dt><dd><span class="num--baja">' in sol
    assert '<span class="dinero">€100,00</span> · -25,00 %' in sol
    assert "En 24 h" not in sol and "<svg" not in sol
    assert "Ganas" not in ada and "Pierdes" not in ada


def test_cada_tarjeta_tiene_su_icono_y_no_se_repite():
    from crypto_tracker.informes import panel_html

    assert set(panel_html.ICONOS) == set(panel_html.PLEGABLES)
    assert len(set(panel_html.ICONOS.values())) == len(panel_html.ICONOS)

    html = pagina(_panel(), AHORA, parado=False)
    assert '[data-tarjeta="cartera"] { --icono: "💼"; }' in html
