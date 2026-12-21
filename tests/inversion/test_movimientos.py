"""Tests de apuntar compras y ventas de la cartera desde Telegram."""

from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.alerts import formatear_compra, formatear_movimientos
from crypto_tracker.hacienda import fifo
from crypto_tracker.inversion import (
    comisiones,
    corregir,
    emocion,
    gratis,
    hodl,
    rentabilidad,
    sesgo,
    vsbolsa,
    vsbtc,
)
from crypto_tracker.inversion.movimientos import (
    Filtro,
    Movimiento,
    MovimientoError,
    buscar,
    cobrado,
    combinar,
    comprar,
    descuadre,
    filtrar,
    interpretar_compra,
    interpretar_deshacer,
    interpretar_filtro,
    interpretar_traspaso,
    interpretar_venta,
    marcas,
    pagina,
    precio_medio,
    separar_pagina,
    texto_cantidad,
    totales,
    traspasar,
    vender,
)
from crypto_tracker.nucleo.config import Posicion

# --- leer lo que escribes ---


@pytest.mark.parametrize(
    "argumento, esperado",
    [
        ("bitcoin 0.01 600", ("bitcoin", 0.01, 600)),
        ("Bitcoin 0,01 600€", ("bitcoin", 0.01, 600)),
        ("ethereum 2 3.000", ("ethereum", 2, 3000)),
        ("solana 5", ("solana", 5, None)),
        ("solana 5 0", ("solana", 5, 0)),
        # con @, el precio de cada una en vez del total
        ("bitcoin 0.01 @60000", ("bitcoin", 0.01, 600)),
        ("bitcoin 0.01 @60k", ("bitcoin", 0.01, 600)),
        ("bitcoin 0,5 @ 60.000€", ("bitcoin", 0.5, 30000)),
        ("sol 4 @150,5", ("solana", 4, 602)),
    ],
)
def test_interpretar_compra(argumento, esperado):
    assert interpretar_compra(argumento) == esperado


@pytest.mark.parametrize("argumento", ["", "bitcoin", "bitcoin 1 2 3", "btc 1 @"])
def test_interpretar_compra_formato_malo(argumento):
    with pytest.raises(MovimientoError, match="/compra bitcoin 0.01 600"):
        interpretar_compra(argumento)


@pytest.mark.parametrize(
    "argumento, mensaje",
    [
        ("bitcoin mucho", "no es un número"),
        ("bitcoin 0 600", "mayor que 0"),
        ("bitcoin -1 600", "mayor que 0"),
        ("bitcoin 1 -600", "negativo"),
        ("bitcoin 1 gratis", "no es un número"),
        ("bitcoin 1 @gratis", "no es un número"),
        ("bitcoin 1 @-5", "negativo"),
    ],
)
def test_interpretar_compra_numeros_malos(argumento, mensaje):
    with pytest.raises(MovimientoError, match=mensaje):
        interpretar_compra(argumento)


@pytest.mark.parametrize(
    "argumento, esperado",
    [
        ("bitcoin 0.005", ("bitcoin", 0.005, None)),
        ("Bitcoin todo", ("bitcoin", None, None)),
        ("bitcoin TODO", ("bitcoin", None, None)),
        ("bitcoin 0.005 400", ("bitcoin", 0.005, "400")),
        ("bitcoin todo @ 70000", ("bitcoin", None, "@70000")),
    ],
)
def test_interpretar_venta(argumento, esperado):
    assert interpretar_venta(argumento) == esperado


@pytest.mark.parametrize(
    "precio, esperado",
    [("400", 400), ("400,50", 400.5), ("@70000", 350), ("@70k", 350)],
)
def test_cobrado(precio, esperado):
    assert cobrado(precio, 0.005) == pytest.approx(esperado)


@pytest.mark.parametrize("precio", ["mucho", "-5"])
def test_cobrado_malo(precio):
    with pytest.raises(MovimientoError):
        cobrado(precio, 0.005)


@pytest.mark.parametrize(
    "argumento", ["", "bitcoin", "bitcoin 0.005 400 más", "bitcoin 0.005 @"]
)
def test_interpretar_venta_formato_malo(argumento):
    with pytest.raises(MovimientoError, match="/venta bitcoin todo"):
        interpretar_venta(argumento)


def test_interpretar_venta_cantidad_mala():
    with pytest.raises(MovimientoError, match="mayor que 0"):
        interpretar_venta("bitcoin 0")


# --- comprar ---


def test_comprar_algo_nuevo():
    assert comprar(None, "solana", 5, 700) == Posicion("solana", 5, 700)


def test_comprar_suma_cantidad_y_coste():
    despues = comprar(Posicion("bitcoin", 0.016, 1000), "bitcoin", 0.01, 600)
    assert despues.cantidad == pytest.approx(0.026)
    assert despues.invertido == 1600


def test_comprar_sin_saber_lo_de_antes_no_inventa_el_coste():
    despues = comprar(Posicion("bitcoin", 0.016), "bitcoin", 0.01, 600)
    assert despues.invertido is None


# --- vender ---


def test_vender_una_parte_baja_lo_invertido_en_proporcion():
    antes = Posicion("bitcoin", 0.02, 1000)
    despues = vender(antes, "bitcoin", 0.005)
    assert despues.cantidad == pytest.approx(0.015)
    assert despues.invertido == pytest.approx(750)


def test_vender_sin_coste_sigue_sin_coste():
    assert vender(Posicion("bitcoin", 1), "bitcoin", 0.5) == Posicion("bitcoin", 0.5)


def test_vender_todo():
    assert vender(Posicion("bitcoin", 0.02, 1000), "bitcoin", None) is None


def test_vender_justo_lo_que_tienes_es_venderlo_todo():
    # 0.1 + 0.2 no da 0.3 exacto; que no quede un resto de 0,00000000000004
    antes = Posicion("bitcoin", 0.1 + 0.2, 1000)
    assert vender(antes, "bitcoin", 0.3) is None


def test_vender_mas_de_lo_que_tienes():
    with pytest.raises(MovimientoError, match="Solo tienes 0,02 de bitcoin"):
        vender(Posicion("bitcoin", 0.02, 1000), "bitcoin", 0.5)


def test_vender_lo_que_no_tienes():
    with pytest.raises(MovimientoError, match="No tienes solana"):
        vender(None, "solana", 1)


# --- juntar con el .env ---

ENV = (Posicion("bitcoin", 0.016, 1000), Posicion("ethereum", 0.4))


def test_combinar_sin_cambios():
    assert combinar(ENV, {}) == ENV


def test_combinar_cambia_quita_y_anade():
    cambios = {
        "bitcoin": Posicion("bitcoin", 0.026, 1600),
        "ethereum": None,
        "solana": Posicion("solana", 5, 700),
    }
    assert combinar(ENV, cambios) == (
        Posicion("bitcoin", 0.026, 1600),
        Posicion("solana", 5, 700),
    )


def test_combinar_vendida_que_no_estaba_en_el_env():
    assert combinar(ENV, {"solana": None}) == ENV


def test_buscar():
    assert buscar(ENV, "ethereum") == Posicion("ethereum", 0.4)
    assert buscar(ENV, "solana") is None


@pytest.mark.parametrize(
    "valor, texto",
    [(0.016, "0,016"), (1500, "1.500"), (2.5, "2,5"), (0.00000001, "0,00000001")],
)
def test_texto_cantidad(valor, texto):
    assert texto_cantidad(valor) == texto


# --- /deshacer ---


def test_deshacer_a_secas_es_la_ultima():
    assert interpretar_deshacer("") is None


def test_deshacer_con_el_numero_del_boton():
    assert interpretar_deshacer("12") == 12


@pytest.mark.parametrize("argumento", ["bitcoin", "-1", "1.5"])
def test_deshacer_mal_escrito(argumento):
    with pytest.raises(MovimientoError):
        interpretar_deshacer(argumento)


# --- el precio medio al comprar ---


def test_precio_medio():
    assert precio_medio(Posicion("bitcoin", 0.02, 1200.0)) == 60000.0


def test_precio_medio_sin_lo_que_costo():
    assert precio_medio(Posicion("bitcoin", 0.02)) is None
    assert precio_medio(None) is None


def test_compra_que_baja_el_precio_medio():
    antes = Posicion("bitcoin", 0.01, 700.0)
    ahora = comprar(antes, "bitcoin", 0.01, 500.0)

    texto = formatear_compra(0.01, 500.0, ahora, "eur", antes)

    assert "🔻 Te sale a €60.000,00 cada una, antes a €70.000,00." in texto


def test_compra_que_sube_el_precio_medio():
    antes = Posicion("bitcoin", 0.01, 500.0)
    ahora = comprar(antes, "bitcoin", 0.01, 700.0)

    texto = formatear_compra(0.01, 700.0, ahora, "eur", antes)

    assert "🔺 Te sale a €60.000,00 cada una, antes a €50.000,00." in texto


def test_primera_compra_sin_precio_medio():
    ahora = comprar(None, "bitcoin", 0.01, 600.0)

    texto = formatear_compra(0.01, 600.0, ahora, "eur")

    assert "Te sale a" not in texto
    assert texto.endswith("que te costaron €600,00. Mira /cartera")


# --- el total de /movimientos ---

CUANDO = datetime(2026, 10, 1, 12, 0, tzinfo=timezone.utc)


def _mov(tipo: str, coste: float | None, coin_id: str = "bitcoin") -> Movimiento:
    return Movimiento(1, coin_id, tipo, 0.01, coste, None, CUANDO)


def test_totales():
    lista = [_mov("compra", 600), _mov("compra", 400), _mov("venta", 350)]

    assert totales(lista) == (1000, 350)


def test_totales_sin_lo_que_costo_no_suma():
    assert totales([_mov("compra", None), _mov("venta", 200)]) == (0, 200)


def test_movimientos_con_el_total():
    lista = [_mov("venta", 350), _mov("compra", 600, "ethereum")]

    texto = formatear_movimientos(lista, "eur")

    assert texto.endswith("\n\nEn total: €600,00 comprado · €350,00 vendido")


def test_movimientos_total_de_todos_aunque_salgan_menos():
    todos = [_mov("compra", 100)] * 12

    texto = formatear_movimientos(todos[:10], "eur", todos=todos)

    assert "En total de los 12: €1.200,00 comprado" in texto


def test_movimientos_sin_precios_sin_total():
    texto = formatear_movimientos([_mov("compra", None)], "eur")

    assert "En total" not in texto


# --- compras que no cuadran con el precio ---


def test_compra_normal_no_descuadra():
    assert descuadre(0.01, 620, 60000) is None


def test_compra_con_un_cero_de_mas():
    assert descuadre(0.01, 6000, 60000) == pytest.approx(900)


def test_compra_con_un_cero_de_menos():
    assert descuadre(0.1, 600, 60000) == pytest.approx(-90)


def test_descuadre_sin_precio_o_sin_cantidad():
    assert descuadre(0.01, 6000, None) is None
    assert descuadre(0, 6000, 60000) is None


# --- las compras y ventas en la gráfica de /historico ---


def _hecho(tipo, cantidad, coste, dia):
    cuando = datetime(2026, 11, dia, 10, tzinfo=timezone.utc)
    return Movimiento(1, "bitcoin", tipo, cantidad, coste, None, cuando)


def test_marcas_con_el_precio_de_cada_una_y_en_orden():
    lista = [_hecho("venta", 0.01, 700, 20), _hecho("compra", 0.02, 1200, 10)]

    sale = marcas(lista, datetime(2026, 11, 1, tzinfo=timezone.utc))

    assert [(c.day, round(p), t) for c, p, t in sale] == [
        (10, 60000, "compra"),
        (20, 70000, "venta"),
    ]


def test_marcas_deja_fuera_lo_de_antes_del_tramo():
    lista = [_hecho("compra", 0.01, 600, 5), _hecho("compra", 0.01, 650, 25)]

    sale = marcas(lista, datetime(2026, 11, 20, tzinfo=timezone.utc))

    assert [c.day for c, _, _ in sale] == [25]


def test_marcas_sin_coste_ni_recompensas():
    lista = [
        _hecho("compra", 0.01, None, 10),
        _hecho("compra", 0.01, 0, 11),
        _hecho("recompensa", 0.01, 600, 12),
    ]

    assert marcas(lista, datetime(2026, 11, 1, tzinfo=timezone.utc)) == []


@pytest.mark.parametrize(
    "texto, sale",
    [
        ("", Filtro()),
        ("btc", Filtro("bitcoin")),
        ("ventas 2025", Filtro(año=2025, tipo="venta")),
        (
            "BTC Compras 2025 el halving",
            Filtro("bitcoin", 2025, "compra", "el halving"),
        ),
        # No es de las conocidas, pero la tienes apuntada
        ("rarita", Filtro("rarita")),
        ("halving", Filtro(texto="halving")),
    ],
)
def test_interpretar_filtro(texto, sale):
    assert interpretar_filtro(texto, {"rarita"}) == sale


def test_filtrar():
    def mov(id, coin_id, tipo, año, nota=None):
        cuando = datetime(año, 6, 1, 12, tzinfo=timezone.utc)
        return Movimiento(id, coin_id, tipo, 1, 100, None, cuando, nota)

    lista = [
        mov(4, "bitcoin", "venta", 2026),
        mov(3, "bitcoin", "venta", 2025, "Para el SOFÁ"),
        mov(2, "solana", "venta", 2025),
        mov(1, "bitcoin", "compra", 2025),
    ]

    def ids(f):
        return [m.id for m in filtrar(lista, f)]

    assert ids(Filtro()) == [4, 3, 2, 1]
    assert ids(Filtro(año=2025, tipo="venta")) == [3, 2]
    assert ids(Filtro("bitcoin", 2025)) == [3, 1]
    assert ids(Filtro(texto="sofa")) == [3]

    texto = formatear_movimientos(lista, "eur")
    assert "01/06/26 · #4" in texto
    assert "01/06/25 · #3" in texto


# --- /traspaso ---

INICIO_T = datetime(2025, 1, 1, tzinfo=timezone.utc)


def _con_traspasos():
    """Dos compras, lo que cobra la red dos veces y una venta."""
    pasos = [
        ("compra", 1.0, 100.0),
        ("traspaso", 0.1, None),
        ("compra", 1.0, 300.0),
        ("traspaso", 0.1, None),
        ("venta", 0.8, 400.0),
    ]
    lista, tienes = [], None
    for i, (tipo, cantidad, coste) in enumerate(pasos):
        m = Movimiento(
            i + 1,
            "bitcoin",
            tipo,
            cantidad,
            coste,
            tienes,
            INICIO_T + timedelta(days=100 * i),
        )
        lista.append(m)
        tienes = corregir._aplicar(tienes, m)
    return lista, tienes


def test_interpretar_traspaso():
    assert interpretar_traspaso("btc 0.0002") == ("bitcoin", 0.0002)
    for mal in ("", "btc", "btc 0", "btc -1", "btc 0.1 600"):
        with pytest.raises(MovimientoError):
            interpretar_traspaso(mal)


def test_traspasar_quita_cantidad_y_no_lo_que_costo():
    tenias = Posicion("bitcoin", 1.0, 600.0)

    assert traspasar(tenias, "bitcoin", 0.1) == Posicion("bitcoin", 0.9, 600.0)
    assert traspasar(Posicion("bitcoin", 1.0, None), "bitcoin", 0.1).invertido is None


def test_traspasar_mas_de_lo_que_hay_o_todo():
    tenias = Posicion("bitcoin", 1.0, 600.0)
    for cantidad in (1.0, 2.0):
        with pytest.raises(MovimientoError):
            traspasar(tenias, "bitcoin", cantidad)
    with pytest.raises(MovimientoError, match="No tienes"):
        traspasar(None, "bitcoin", 0.1)


def test_un_traspaso_no_junta_ni_borra_los_lotes():
    lista, _ = _con_traspasos()

    # Quedaban 0,8 del primero, con sus 100 enteros, y se venden justo esos.
    [(_, coste)] = fifo.ventas(lista)
    assert coste == pytest.approx(100)
    lotes = fifo.lotes(lista, (Posicion("bitcoin", 1.0, 300.0),))["bitcoin"]
    assert [(round(x.cantidad, 6), x.coste) for x in lotes] == [(1.0, 300.0)]
    assert lotes[0].cuando == lista[2].cuando


def test_si_la_red_se_come_un_lote_entero_lo_que_costo_pasa_al_siguiente():
    una = Movimiento(1, "bitcoin", "compra", 0.1, 10.0, None, INICIO_T)
    dia = timedelta(days=1)
    dos = Movimiento(
        2, "bitcoin", "compra", 1, 300.0, Posicion("bitcoin", 0.1, 10.0), INICIO_T + dia
    )
    red = Movimiento(
        3,
        "bitcoin",
        "traspaso",
        0.2,
        None,
        Posicion("bitcoin", 1.1, 310.0),
        INICIO_T + 2 * dia,
    )

    [lote] = fifo.lotes([una, dos, red], (Posicion("bitcoin", 0.9, 310.0),))["bitcoin"]

    assert lote.cantidad == pytest.approx(0.9)
    assert lote.coste == pytest.approx(310)
    assert lote.cuando == dos.cuando


def test_el_traspaso_no_cuenta_como_venta_en_ninguna_cuenta():
    lista, _ = _con_traspasos()
    ahora = INICIO_T + timedelta(days=600)
    precios = {"bitcoin": 500.0}
    btc = [(m.cuando, 100.0) for m in lista]

    r = rentabilidad.calcular(lista, precios, ahora)
    assert (r.metido, r.sacado, r.fuera) == (400, 400, 0)
    assert r.vale == pytest.approx(500)  # 1 bitcoin, no 1,2

    contra = vsbtc.calcular(lista, btc, precios)
    assert contra.real == pytest.approx(500)
    assert (contra.contados, contra.fuera) == (3, 0)

    bolsa = vsbolsa.calcular(
        lista, [(m.cuando.date(), 10.0) for m in lista], 10.0, precios, ("X", "X")
    )
    assert bolsa.real == pytest.approx(500)
    assert (bolsa.contados, bolsa.fuera) == (3, 0)

    c = comisiones.calcular(lista)
    assert (c.con, c.sin) == (0, 3)
    assert emocion.calcular(lista, precios).sin == 3
    assert gratis.metido(Posicion("bitcoin", 1.0, 300.0), lista) == 0
    s = sesgo.calcular(lista, [], precios)
    assert s.sin_indice == 3


def test_el_traspaso_no_reinicia_los_dias_sin_vender():
    lista, _ = _con_traspasos()
    [h], _ = hodl.calcular(
        [Posicion("bitcoin", 1.8, 400.0)], lista[:4], INICIO_T.date()
    )
    assert (h.desde, h.venta) == (lista[0].cuando, False)


def test_separar_pagina():
    assert separar_pagina("btc ventas p2") == ("btc ventas", 2)
    assert separar_pagina("") == ("", 1)
    assert separar_pagina("p3") == ("", 3)
    assert separar_pagina("halving 2") == ("halving 2", 1)
    assert separar_pagina("p2 btc") == ("p2 btc", 1)


@pytest.mark.parametrize(
    "pides, sale, primero, cuantos",
    [(1, 1, 0, 10), (2, 2, 10, 10), (3, 3, 20, 5), (9, 3, 20, 5), (0, 1, 0, 10)],
)
def test_pagina(pides, sale, primero, cuantos):
    lista, cual, hay = pagina(list(range(25)), pides)

    assert (cual, hay) == (sale, 3)
    assert lista == list(range(primero, primero + cuantos))


def test_pagina_justa_y_vacia():
    assert pagina(list(range(10)), 1)[2] == 1
    assert pagina([], 1) == ([], 1, 1)
