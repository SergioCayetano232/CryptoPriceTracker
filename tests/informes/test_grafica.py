"""Tests de la grafica. No miran el dibujo, eso se mira a ojo."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.informes.grafica import (
    CLARA,
    OSCURA,
    GraficaError,
    _eje,
    _formato_eje,
    _margen_eje,
    dibujar,
    dibujar_velas,
)

AHORA = datetime(2026, 9, 29, 12, 0, tzinfo=timezone.utc)


def _serie(precios):
    return [
        (AHORA - timedelta(minutes=5 * i), p) for i, p in enumerate(reversed(precios))
    ][::-1]


@pytest.mark.parametrize(
    "precios",
    [
        [60000.0, 61000.0, 59000.0, 62000.0],  # normal
        [100.0, 100.0, 100.0],  # plano: sin rango no puede petar
        [0.34, 0.33],  # de centimos
        [1.0, 2.0],  # lo minimo
    ],
)
def test_sale_un_png(precios):
    png = dibujar("bitcoin", _serie(precios), "eur", 24)

    assert png.startswith(b"\x89PNG")


def _esquina(png):
    import io

    from matplotlib.image import imread

    return [round(float(v) * 255) for v in imread(io.BytesIO(png))[0, 0][:3]]


def test_en_oscuro_cambia_el_fondo():
    serie = _serie([60000.0, 61000.0, 59000.0])

    assert _esquina(dibujar("bitcoin", serie, "eur", 24)) == [255, 255, 255]
    assert _esquina(dibujar("bitcoin", serie, "eur", 24, tinta=OSCURA)) == [11, 18, 32]
    # Un color por cripto en las dos, o en una faltaría alguno.
    assert len(CLARA.paleta) == len(OSCURA.paleta)


def test_con_un_solo_precio_no_dibuja():
    with pytest.raises(GraficaError):
        dibujar("bitcoin", _serie([60000.0]), "eur", 24)


def test_sin_matplotlib_avisa_claro(monkeypatch):
    import builtins

    importar = builtins.__import__

    def sin_matplotlib(nombre, *a, **k):
        if nombre.startswith("matplotlib"):
            raise ImportError(nombre)
        return importar(nombre, *a, **k)

    monkeypatch.setattr(builtins, "__import__", sin_matplotlib)

    with pytest.raises(GraficaError, match="pip install"):
        dibujar("bitcoin", _serie([1.0, 2.0]), "eur", 24)


def test_numeros_del_eje():
    assert _eje(63000) == "63.000"
    assert _eje(0.3421) == "0,3421"
    assert _eje(0.00001234) == "0,00001234"


def test_el_eje_deja_sitio_a_los_numeros_largos():
    assert _margen_eje(80000) == 0.08  # lo de siempre no se mueve
    assert _margen_eje(0.0000055) > 0.08


def test_sale_un_png_de_una_cripto_de_centimos():
    serie = [(AHORA - timedelta(hours=h), 0.0000052 + h * 1e-9) for h in (2, 1, 0)]

    assert dibujar("shiba-inu", serie, "eur", 24).startswith(b"\x89PNG")


def test_sale_un_png_de_una_semana():
    serie = [(AHORA - timedelta(hours=h), 60000.0 + h) for h in range(168, -1, -1)]

    assert dibujar("bitcoin", serie, "eur", 168).startswith(b"\x89PNG")


@pytest.mark.parametrize(
    "horas, formato", [(24, "%H:%M"), (12, "%H:%M"), (48, "%d/%m %Hh"), (168, "%d/%m")]
)
def test_el_eje_pone_fechas_en_tramos_largos(horas, formato):
    assert _formato_eje(horas) == formato


def test_sale_un_png_de_la_cartera_con_lo_invertido():
    serie = _serie([1800.0, 2100.0, 1950.0])

    png = dibujar("cartera", serie, "eur", 168, titulo="Tu cartera", invertido=2000)

    assert png.startswith(b"\x89PNG")


def test_con_tus_compras_ventas_y_precio_medio_lejos():
    serie = _serie([60000.0, 61000.0, 62000.0])
    marcas = [
        (AHORA - timedelta(minutes=8), 45000.0, "compra"),
        (AHORA - timedelta(minutes=3), 70000.0, "venta"),
    ]

    png = dibujar("bitcoin", serie, "eur", 24, marcas=marcas, medio=50000)

    assert png.startswith(b"\x89PNG")


def _letreros(alertas, bajo=100.0, alto=200.0):
    """Lo que escribe _alertas en un eje de bajo a alto."""
    from matplotlib.figure import Figure

    from crypto_tracker.informes.grafica import CLARA, _alertas

    ax = Figure().add_subplot()
    ax.set_ylim(bajo, alto)
    _alertas(ax, alertas, [alto, bajo], "€", CLARA)
    assert ax.get_ylim() == (bajo, alto)
    return [t.get_text() for t in ax.texts], len(ax.lines)


def test_las_alertas_de_dentro_llevan_raya_y_de_las_de_fuera_la_mas_cercana():
    textos, rayas = _letreros(
        [(150, False), (120, True), (900, False), (300, False), (90, False), (10, True)]
    )

    assert textos == [
        "Stop €120,00",
        "Alerta €150,00",
        "↑ Alerta €300,00",
        "↓ Alerta €90,00",
    ]
    assert rayas == 2


def test_dos_alertas_pegadas_no_pisan_su_letrero():
    textos, rayas = _letreros([(150, False), (152, False), (170, False)])

    assert textos == ["Alerta €150,00", "Alerta €170,00"]
    assert rayas == 3


def test_el_letrero_se_aparta_de_la_linea():
    from crypto_tracker.informes.grafica import _sitio_letrero

    baja = [200.0 - i for i in range(100)]

    assert _sitio_letrero(baja, 195) == 0.82
    assert _sitio_letrero(baja, 105) == 0.36


def test_sin_alertas_no_pinta_nada():
    assert _letreros([]) == ([], 0)


def test_velas_con_tus_compras_y_las_de_fuera_del_tramo():
    from crypto_tracker.indicadores.velas import Vela

    velas = [
        Vela(AHORA - timedelta(hours=h), 100.0, 110.0, 95.0, 105.0)
        for h in range(10, 0, -1)
    ]
    marcas = [
        (AHORA - timedelta(hours=5, minutes=30), 80.0, "compra"),  # lejos: amplía
        (AHORA - timedelta(days=30), 50.0, "venta"),  # fuera: no sale
    ]

    png = dibujar_velas("bitcoin", velas, 1, "eur", 10, marcas=marcas, medio=90.0)

    assert png.startswith(b"\x89PNG")


def test_con_volumen_las_fechas_salen_una_vez_y_abajo(monkeypatch):
    from matplotlib.figure import Figure

    from crypto_tracker.indicadores.velas import Vela

    figuras = []
    original = Figure.savefig
    monkeypatch.setattr(
        Figure,
        "savefig",
        lambda f, *a, **kw: figuras.append(f) or original(f, *a, **kw),
    )
    inicios = [AHORA - timedelta(days=d) for d in range(10, 0, -1)]
    volumen = {d: 3e9 if i == 4 else 1e9 for i, d in enumerate(inicios)}
    velas = [Vela(d, 100.0, 110.0, 95.0, 105.0) for d in inicios]

    dibujar("bitcoin", [(d, 100.0) for d in inicios], "eur", 240, volumen=volumen)
    dibujar_velas("bitcoin", velas, 24, "eur", 240, volumen=volumen)

    for figura in figuras:
        debajo, precio = figura.axes
        assert len(debajo.patches) == 10
        assert "doble de lo normal" in debajo.get_title(loc="left")
        textos = [t.get_text() for t in debajo.get_xticklabels() if t.get_visible()]
        assert any(textos)
        assert not any(t.label1.get_visible() for t in precio.xaxis.get_major_ticks())


def test_lo_invertido_lejos_de_la_serie_no_peta():
    assert dibujar("cartera", _serie([1.0, 2.0]), "eur", 24, invertido=1000).startswith(
        b"\x89PNG"
    )


# --- /tarjeta ---


def _tarjeta(total=66.7, tramo=12.5, linea=(0, 6, 12.5)):
    from datetime import date

    from crypto_tracker.informes.tarjeta import Tarjeta
    from crypto_tracker.inversion.reparto import Trozo

    reparto = [Trozo("bitcoin", 0, 75, 0), Trozo("otras", 0, 25, None)]
    return Tarjeta(total, tramo, 720, list(linea), reparto, date(2026, 11, 16))


def test_tarjeta_sale_un_png():
    from crypto_tracker.informes.grafica import dibujar_tarjeta

    assert dibujar_tarjeta(_tarjeta()).startswith(b"\x89PNG")


def test_tarjeta_sin_lo_invertido_ni_linea():
    from crypto_tracker.informes.grafica import dibujar_tarjeta

    assert dibujar_tarjeta(_tarjeta(total=None, linea=())).startswith(b"\x89PNG")


def test_tarjeta_sin_ningun_porcentaje():
    from crypto_tracker.informes.grafica import GraficaError, dibujar_tarjeta

    with pytest.raises(GraficaError):
        dibujar_tarjeta(_tarjeta(total=None, tramo=None, linea=()))


@pytest.mark.parametrize(
    "horas, sale",
    [
        (720, "en los últimos 30 días"),
        (24, "en las últimas 24 h"),
        (1, "en la última hora"),
    ],
)
def test_en_el_tramo(horas, sale):
    from crypto_tracker.informes.grafica import _en_el_tramo

    assert _en_el_tramo(horas) == sale


def test_comparar_nombres_cortos_y_el_cero_sin_signo():
    from crypto_tracker.informes.grafica import _corto, _pct_eje

    assert _corto("avalanche-2") == "AVAX"
    assert _corto("pepe") == "Pepe"
    assert _corto("una-cripto-larguisima") == "Una Cripto …"
    assert _pct_eje(0.0, 0) == "0%"
    assert _pct_eje(-0.3, 0) == "0%"
    assert _pct_eje(-0.3, 1) == "-0,3%"
    assert _pct_eje(10, 0) == "+10%"


def test_comparar_dibuja_y_rechaza_demasiadas():
    from datetime import datetime, timedelta, timezone

    from crypto_tracker.informes.grafica import GraficaError, dibujar_comparar

    ahora = datetime.now(timezone.utc)
    serie = [(ahora - timedelta(hours=1), 100.0), (ahora, 105.0)]

    assert dibujar_comparar([("bitcoin", serie)], 24).startswith(b"\x89PNG")
    with pytest.raises(GraficaError):
        dibujar_comparar([(f"c{i}", serie) for i in range(7)], 24)
    with pytest.raises(GraficaError):
        dibujar_comparar([], 24)


@pytest.mark.parametrize(
    "donde, sale",
    [(0.0, "left"), (0.11, "left"), (0.5, "center"), (0.89, "right"), (1.0, "right")],
)
def test_alineacion_de_las_etiquetas_en_los_bordes(donde, sale):
    from crypto_tracker.informes.grafica import _alineacion

    assert _alineacion(donde) == sale


def test_las_etiquetas_de_los_bordes_van_hacia_dentro(monkeypatch):
    # El mínimo al principio y el máximo al final, como en una subida.
    from matplotlib.axes import Axes

    from crypto_tracker.informes.grafica import dibujar

    puestas = []
    original = Axes.annotate

    def annotate(self, texto, *a, **k):
        puestas.append((texto, k.get("ha")))
        return original(self, texto, *a, **k)

    monkeypatch.setattr(Axes, "annotate", annotate)
    ahora = datetime(2026, 11, 23, tzinfo=timezone.utc)
    serie = [(ahora - timedelta(hours=100 - i), 1000.0 + i) for i in range(100)]

    dibujar("bitcoin", serie, "eur", 100)

    assert ("€1.099,00", "right") in puestas
    assert ("€1.000,00", "left") in puestas


def test_mapa_sale_un_png_con_una_o_con_treinta():
    from crypto_tracker.indicadores.mapa import Casilla, Mapa
    from crypto_tracker.informes.grafica import dibujar_mapa

    una = Mapa([Casilla("bitcoin", "BTC", 1.0, 0.0)])
    treinta = Mapa(
        [Casilla(f"c{i}", f"C{i}", 1e12 / (i + 1) ** 2, i - 15.0) for i in range(30)]
    )

    assert dibujar_mapa(una, set()).startswith(b"\x89PNG")
    assert dibujar_mapa(treinta, {"c0", "c29"}).startswith(b"\x89PNG")


@pytest.mark.parametrize(
    "variacion, sale",
    [(0, "#334155"), (8, "#15803d"), (-20, "#b91c1c")],
)
def test_color_del_mapa(variacion, sale):
    from crypto_tracker.informes.grafica import _color_mapa

    assert _color_mapa(variacion) == sale


def test_en_el_mapa_lo_que_se_mueve_poco_sale_flojo():
    from crypto_tracker.informes.grafica import _color_mapa

    assert _color_mapa(0.5) not in {"#334155", "#15803d"}
    assert _color_mapa(0.5) != _color_mapa(4)


def test_ratio_y_miedo_salen_en_png():
    from datetime import date, timedelta

    from crypto_tracker.indicadores.miedo import Indice, tramo
    from crypto_tracker.indicadores.ratio import Ratio
    from crypto_tracker.informes.grafica import OSCURA, dibujar_miedo, dibujar_ratio

    hoy = date(2026, 12, 20)
    dias = [(hoy - timedelta(days=9 - i), 0.03 + i * 0.001) for i in range(10)]
    r = Ratio(dias)
    assert dibujar_ratio("ethereum", "bitcoin", r, 240).startswith(b"\x89PNG")
    assert dibujar_ratio("ethereum", "bitcoin", r, 240, OSCURA).startswith(b"\x89PNG")

    t = tramo([Indice(10 * i, "Neutral", d) for i, (d, _) in enumerate(dias)])
    assert dibujar_miedo(t).startswith(b"\x89PNG")


def test_dominancia_sale_en_png():
    from datetime import datetime, timedelta, timezone

    from crypto_tracker.indicadores.dominancia import Foto, tramo
    from crypto_tracker.informes.grafica import OSCURA, dibujar_dominancia

    ahora = datetime(2026, 12, 20, tzinfo=timezone.utc)
    t = tramo([Foto(ahora - timedelta(days=d), 60 - d, None, None) for d in range(9)])
    assert dibujar_dominancia(t).startswith(b"\x89PNG")
    assert dibujar_dominancia(t, OSCURA).startswith(b"\x89PNG")


def test_zigzag_sale_en_png():
    from datetime import date, timedelta

    from crypto_tracker.indicadores import zigzag
    from crypto_tracker.informes.grafica import OSCURA, dibujar_zigzag

    hoy = date(2026, 12, 20)
    precios = [100, 110, 120, 105, 95, 100, 115, 125, 118, 110, 112]
    dias = [
        (hoy - timedelta(days=len(precios) - 1 - i), p) for i, p in enumerate(precios)
    ]
    z = zigzag.calcular(dias)

    assert dibujar_zigzag("bitcoin", z, 90 * 24).startswith(b"\x89PNG")
    assert dibujar_zigzag("bitcoin", z, 90 * 24, OSCURA).startswith(b"\x89PNG")
