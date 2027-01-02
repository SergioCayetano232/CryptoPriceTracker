"""Tests de los datos del panel web."""

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.puntuales import Puntual
from crypto_tracker.informes import panel
from crypto_tracker.inversion.movimientos import Movimiento
from crypto_tracker.inversion.record import Record
from crypto_tracker.nucleo.config import Posicion, Watch

AHORA = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)


def _cartera():
    return [
        Posicion("solana", 10, 1000.0),
        Posicion("bitcoin", 0.1, 5000.0),
    ]


def test_cartera_de_la_que_mas_vale_a_la_que_menos():
    filas, faltan = panel.filas_cartera(
        _cartera(), {"bitcoin": 60000.0, "solana": 100.0}, {}, {}
    )

    assert [f.coin_id for f in filas] == ["bitcoin", "solana"]
    assert faltan == []
    assert filas[0].valor == 6000.0
    assert filas[0].peso == pytest.approx(6000 / 7000 * 100)


def test_ganancia_de_cada_una():
    filas, _ = panel.filas_cartera(
        _cartera(), {"bitcoin": 60000.0, "solana": 100.0}, {}, {}
    )
    btc, sol = filas

    assert btc.ganancia == 1000.0
    assert btc.porcentaje == pytest.approx(20.0)
    assert sol.ganancia == 0.0


def test_sin_lo_que_costo_no_hay_ganancia():
    filas, _ = panel.filas_cartera([Posicion("bitcoin", 1)], {"bitcoin": 50.0}, {}, {})

    assert filas[0].ganancia is None
    assert filas[0].porcentaje is None


def test_la_que_no_tiene_precio_se_dice_aparte():
    filas, faltan = panel.filas_cartera(_cartera(), {"bitcoin": 60000.0}, {}, {})

    assert [f.coin_id for f in filas] == ["bitcoin"]
    assert faltan == ["solana"]
    assert filas[0].peso == 100.0


def test_cambio_en_24_horas():
    filas, _ = panel.filas_cartera(
        _cartera(), {"bitcoin": 66000.0, "solana": 100.0}, {"bitcoin": 60000.0}, {}
    )

    assert filas[0].cambio_24h == pytest.approx(10.0)
    assert filas[1].cambio_24h is None


def test_totales_del_panel():
    filas, _ = panel.filas_cartera(
        _cartera(), {"bitcoin": 60000.0, "solana": 100.0}, {}, {}
    )
    p = panel.Panel("eur", filas, [], [], [], AHORA, total_antes=6000.0)

    assert p.total == 7000.0
    assert p.invertido == 6000.0
    assert p.ganancia == 1000.0
    assert p.porcentaje == pytest.approx(100 / 6)
    assert p.cambio_24h == pytest.approx(100 / 6)
    assert p.dinero_24h == 1000.0


def test_panel_sin_cartera():
    p = panel.Panel("eur", [], [], [], [], None)

    assert p.total is None
    assert p.ganancia is None
    assert p.cambio_24h is None


def test_total_de_ayer_necesita_todas():
    assert panel.total_antes(_cartera(), {"bitcoin": 50000.0}) is None
    assert panel.total_antes(
        _cartera(), {"bitcoin": 50000.0, "solana": 90.0}
    ) == pytest.approx(5900.0)


def _alerta(id_, coin_id, objetivo, sube=True):
    return Puntual(id_, coin_id, objetivo, sube)


def test_alertas_primero_las_mas_cercanas():
    lista = panel.alertas(
        [
            _alerta(1, "bitcoin", 80000.0),
            _alerta(2, "bitcoin", 58000.0, sube=False),
            _alerta(3, "rara", 1.0),
        ],
        {"bitcoin": 60000.0},
        None,
    )

    assert [a.id for a in lista] == [2, 1, 3]
    assert lista[0].falta == pytest.approx(-3.333, abs=0.01)
    assert lista[2].falta is None


def test_alerta_de_la_cartera_usa_lo_que_vale_todo():
    [a] = panel.alertas([_alerta(1, "cartera", 8000.0)], {}, 7000.0)

    assert a.precio == 7000.0
    assert a.falta == pytest.approx(100 / 7)


@pytest.mark.parametrize(
    "objetivo, sube, precio, alcanzada",
    [
        (70000.0, True, 60000.0, False),
        (70000.0, True, 70000.0, True),
        (50000.0, False, 49000.0, True),
        (50000.0, False, 60000.0, False),
        (50000.0, False, None, False),
    ],
)
def test_alerta_alcanzada(objetivo, sube, precio, alcanzada):
    assert panel.Alerta(1, "bitcoin", objetivo, sube, precio).alcanzada is alcanzada


@pytest.mark.parametrize(
    "objetivo, sube, precio, cercania",
    [
        (110.0, True, 100.0, 50.0),
        (95.0, False, 100.0, 75.0),
        (200.0, True, 100.0, 0.0),
        (100.0, True, 101.0, 100.0),
        (100.0, True, None, None),
    ],
)
def test_cercania_de_una_alerta(objetivo, sube, precio, cercania):
    a = panel.Alerta(1, "bitcoin", objetivo, sube, precio)

    assert a.cercania == (cercania and pytest.approx(cercania))
    assert replace(a, pausada=True).cercania is None
    assert replace(a, dormida=True).cercania is None


def test_muestrear_se_queda_con_el_ultimo():
    valores = list(range(1000))

    muestra = panel.muestrear(valores, 10)

    assert len(muestra) == 10
    assert muestra[0] == 0
    assert muestra[-1] == 999


def test_muestrear_corto_lo_deja_igual():
    assert panel.muestrear([1, 2, 3], 10) == [1, 2, 3]


def test_trazo_de_abajo_arriba():
    # En SVG la y crece hacia abajo: el mínimo va abajo del todo.
    assert panel.trazo([1.0, 3.0, 2.0], 100, 50) == "M0.0,50.0 L50.0,0.0 L100.0,25.0"


def test_trazo_plano_a_media_altura():
    assert panel.trazo([5.0, 5.0], 10, 20) == "M0.0,10.0 L10.0,10.0"


def test_trazo_con_un_punto_no_dibuja():
    assert panel.trazo([5.0], 10, 20) == ""


@pytest.mark.parametrize(
    "atras, texto",
    [
        (timedelta(seconds=20), "hace un momento"),
        (timedelta(minutes=7), "hace 7 min"),
        (timedelta(hours=5), "hace 5 h"),
        (timedelta(days=3), "hace 3 días"),
    ],
)
def test_hace(atras, texto):
    assert panel.hace(AHORA - atras, AHORA) == texto


def test_hace_sin_precios():
    assert panel.hace(None, AHORA) == "todavía sin precios"


def test_parado_tras_tres_ciclos():
    assert not panel.parado(AHORA - timedelta(minutes=14), AHORA, 300)
    assert panel.parado(AHORA - timedelta(minutes=16), AHORA, 300)
    assert panel.parado(None, AHORA, 300)


def test_en_bitcoin_sigue_al_precio_de_bitcoin_desde_el_principio():
    t0 = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    serie = [
        (t0, 1000.0),
        (t0 + timedelta(hours=1), 1100.0),
        (t0 + timedelta(hours=2), 900.0),
    ]
    # Bitcoin guardado a otras horas: vale el último de antes de cada punto, así
    # que a las 13:00 aún cuenta el de 50.000 y el de 60.000 entra a las 14:00.
    btc = [(t0 - timedelta(minutes=5), 50000.0), (t0 + timedelta(minutes=70), 60000.0)]

    assert panel.en_bitcoin(serie, btc) == [1000.0, 1000.0, 1200.0]


def test_en_bitcoin_sin_precio_al_principio_no_dibuja_nada():
    t0 = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    serie = [(t0, 1000.0), (t0 + timedelta(hours=1), 1100.0)]

    assert panel.en_bitcoin(serie, [(t0 + timedelta(minutes=30), 50000.0)]) == []


def test_dias_cartera_semanas_enteras_con_lo_que_tienes_hoy():
    from datetime import date

    hoy = date(2026, 11, 26)  # miércoles
    cierres = [
        (date(2026, 11, 23), "bitcoin", 100.0),
        (date(2026, 11, 23), "ethereum", 10.0),
        (date(2026, 11, 24), "bitcoin", 110.0),
        (date(2026, 11, 24), "ethereum", 10.0),
        # El 25 falta ethereum: ese día no cuenta, saldría hundido.
        (date(2026, 11, 25), "bitcoin", 120.0),
    ]
    posiciones = [Posicion("bitcoin", 1.0), Posicion("ethereum", 2.0)]

    dias = panel.dias_cartera(posiciones, cierres, hoy)

    assert [d.dia for d in dias][0] == date(2026, 11, 23)  # el lunes
    assert len(dias) == 7  # hasta el domingo
    assert dias[0].valor == 120.0 and dias[0].cambio is None
    assert dias[1].valor == 130.0
    assert round(dias[1].cambio, 2) == 8.33
    assert dias[2].valor is None


def test_dias_cartera_como_mucho_un_año():
    from datetime import date

    hoy = date(2026, 11, 26)
    cierres = [(hoy - timedelta(days=d), "bitcoin", 100.0) for d in range(800)]

    dias = panel.dias_cartera([Posicion("bitcoin", 1.0)], cierres, hoy)

    assert len(dias) == 53 * 7


def test_sin_clave_puesta_el_panel_local_no_la_pide():
    assert panel.acceso("/", "")


def test_con_clave_hay_que_traerla_bien():
    clave = "una-clave-larga-de-verdad"

    assert panel.acceso(f"/?clave={clave}", clave)
    assert panel.acceso(f"/api.json?clave={clave}", clave)
    assert not panel.acceso("/", clave)
    assert not panel.acceso("/?clave=otra", clave)


def test_a_json_lleva_lo_del_widget():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)], {"bitcoin": 60000.0}, {}, {}
    )
    ahora = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    p = panel.Panel("eur", filas, [], [], [], ahora, total_antes=5000.0)

    datos = panel.a_json(p, False)

    assert datos["total"] == 6000.0
    assert round(datos["cambio_24h"], 6) == 20.0
    assert datos["ganancia"] == 1000.0
    assert datos["actualizado"] == "2026-11-20T12:00:00+00:00"
    assert datos["parado"] is False
    assert datos["criptos"][0]["id"] == "bitcoin"
    assert datos["criptos"][0]["peso"] == 100.0
    assert datos["serie"] == []


def test_a_json_lleva_la_semana_en_pocos_puntos():
    ahora = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    serie = [(ahora + timedelta(minutes=5 * i), 100.123 + i) for i in range(2000)]
    p = panel.Panel("eur", [], [], [], serie, ahora)

    puntos = panel.a_json(p, False)["serie"]

    assert len(puntos) == panel.PUNTOS_WIDGET
    assert (puntos[0], puntos[-1]) == (100.12, 2099.12)


def firmado(token, auth_date, usuario=123, **extra):
    """Un initData como el que manda Telegram, firmado con ese token."""
    import hashlib
    import hmac
    import json
    from urllib.parse import urlencode

    campos = {"auth_date": str(auth_date), "user": json.dumps({"id": usuario})}
    campos.update(extra)
    texto = "\n".join(f"{k}={v}" for k, v in sorted(campos.items()))
    clave = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    campos["hash"] = hmac.new(clave, texto.encode(), hashlib.sha256).hexdigest()
    return urlencode(campos)


def test_usuario_telegram_con_la_firma_buena():
    datos = firmado("token", 1000, usuario=42, query_id="AAH")

    assert panel.usuario_telegram(datos, "token", 1000 + 60) == 42


def test_usuario_telegram_con_otro_token_o_tocado():
    datos = firmado("otro", 1000)
    tocado = firmado("token", 1000, usuario=42).replace("42", "43")

    assert panel.usuario_telegram(datos, "token", 1000) is None
    assert panel.usuario_telegram(tocado, "token", 1000) is None
    assert panel.usuario_telegram("", "token", 1000) is None
    assert panel.usuario_telegram("hash=%C3%B1", "token", 1000) is None


def test_usuario_telegram_caducado():
    datos = firmado("token", 1000)

    assert panel.usuario_telegram(datos, "token", 1000 + panel.VIDA_FIRMA + 1) is None


def test_sesion_vale_hasta_que_caduca():
    secreto = b"s" * 32
    pase = panel.sesion(secreto, 1000)
    ruta = f"/app/panel?sesion={pase}"

    assert panel.sesion_valida(ruta, secreto, 1000 + 60)
    assert not panel.sesion_valida(ruta, secreto, 1000 + panel.VIDA_SESION)
    assert not panel.sesion_valida(ruta, b"o" * 32, 1000)
    assert not panel.sesion_valida("/app/panel", secreto, 1000)
    # Alargar la caducidad a mano rompe la firma.
    caduca, _, firma = pase.partition(".")
    otra = f"/app/panel?sesion={int(caduca) + 9999}.{firma}"
    assert not panel.sesion_valida(otra, secreto, 1000)


def test_url_app_sin_barra_final(monkeypatch):
    monkeypatch.setenv("PANEL_URL", " https://mi-panel.example/ ")

    assert panel.url_app() == "https://mi-panel.example"


def test_enlace_firmado_con_el_token_y_de_24_h():
    url = panel.enlace("https://mi-panel.example", "token", 1000)
    ruta = url.removeprefix("https://mi-panel.example")
    secreto = panel.secreto_enlaces("token")

    assert ruta.startswith("/ver?pase=")
    assert panel.sesion_valida(ruta, secreto, 1000 + 60, "pase")
    assert panel.caducidad(ruta, "pase") == 1000 + panel.VIDA_ENLACE
    assert not panel.sesion_valida(ruta, secreto, 1000 + panel.VIDA_ENLACE, "pase")
    # Con otro bot, o sea otro token, no vale.
    assert not panel.sesion_valida(ruta, panel.secreto_enlaces("otro"), 1000, "pase")


@pytest.mark.parametrize(
    "ruta, sale",
    [
        ("/", "7d"),
        ("/?tramo=30d", "30d"),
        ("/?clave=abc&tramo=24h", "24h"),
        ("/app/panel?sesion=1.x&tramo=90d", "90d"),
        ("/?tramo=1y", "7d"),
        ("/?tramo=", "7d"),
    ],
)
def test_tramo_de_la_grafica(ruta, sale):
    assert panel.tramo(ruta) == sale


def _hecho(tipo, cantidad, coste, horas, coin_id="bitcoin"):
    return Movimiento(
        1, coin_id, tipo, cantidad, coste, None, AHORA - timedelta(hours=horas)
    )


def test_recientes_la_mas_nueva_primero_y_con_lo_que_se_ha_movido():
    lista = [
        _hecho("compra", 0.01, 500, 48),
        _hecho("venta", 0.01, 700, 2),
    ]

    sale = panel.recientes(lista, {"bitcoin": 60000.0})

    assert [r.tipo for r in sale] == ["venta", "compra"]
    assert sale[0].precio == pytest.approx(70000)
    assert sale[0].cambio == pytest.approx(-14.2857, abs=1e-3)
    assert sale[1].cambio == pytest.approx(20)


def test_recientes_sin_recompensas_ni_sin_coste_y_como_mucho_cinco():
    lista = [_hecho("compra", 0.01, 600, h) for h in range(8)]
    lista += [_hecho("recompensa", 0.01, 600, 0), _hecho("compra", 0.01, None, 0)]

    sale = panel.recientes(lista, {})

    assert len(sale) == panel.RECIENTES
    assert all(r.tipo == "compra" for r in sale)
    # Sin precio de ahora no hay con qué comparar.
    assert sale[0].cambio is None


def test_detalle_con_la_serie_del_tramo_y_el_precio_medio():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0)],
        {"bitcoin": 60000.0},
        {},
        {},
        {"bitcoin": [58000.0, 61000.0, 60000.0]},
    )

    assert filas[0].larga == [58000.0, 61000.0, 60000.0]
    assert filas[0].medio == 50000
    assert panel.escala_detalle(filas[0].larga, filas[0].medio) == (50000, 61000)


def test_detalle_sin_lo_que_costo():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1)], {"bitcoin": 60000.0}, {}, {}
    )

    assert filas[0].larga == []
    assert filas[0].medio is None
    assert panel.escala_detalle([1.0, 3.0], None) == (1.0, 3.0)


def test_velas_del_detalle_de_una_semana_van_de_cuatro_horas():
    serie = [(AHORA - timedelta(hours=h), 100.0 + h) for h in range(7 * 24, 0, -1)]

    velas = panel.velas_detalle(serie, 7 * 24)

    assert 42 <= len(velas) <= 43
    # Cada una con su apertura, su máximo, su mínimo y su cierre.
    assert all(v.bajo <= min(v.apertura, v.cierre) for v in velas)
    assert all(v.alto >= max(v.apertura, v.cierre) for v in velas)
    assert not velas[0].sube  # va bajando: la serie es de más a menos


def test_con_muy_pocas_velas_no_salen():
    serie = [(AHORA - timedelta(hours=h), 100.0) for h in range(3, 0, -1)]

    assert panel.velas_detalle(serie, 24) == []


def test_la_escala_del_detalle_cabe_las_mechas():
    from crypto_tracker.indicadores.velas import Vela

    vela = Vela(AHORA, 60000.0, 63000.0, 57000.0, 61000.0)

    assert panel.escala_detalle([58000.0, 61000.0], None, [vela]) == (57000, 63000)


def test_las_velas_llegan_a_su_fila():
    from crypto_tracker.indicadores.velas import Vela

    vela = Vela(AHORA, 1.0, 2.0, 0.5, 1.5)
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1)], {"bitcoin": 1.5}, {}, {}, {}, {"bitcoin": [vela]}
    )

    assert filas[0].velas == [vela]


def test_rsi_de_cada_una_con_sus_cierres():
    from datetime import date

    hoy = date(2026, 11, 20)
    # 20 días seguidos subiendo: RSI a tope. Solana con tres días no llega.
    cierres = [(hoy - timedelta(days=20 - i), "bitcoin", 100.0 + i) for i in range(21)]
    cierres += [(hoy - timedelta(days=i), "solana", 50.0) for i in range(3)]

    sale = panel.rsis(cierres)

    assert sale == {"bitcoin": 100.0}


def _calendario(n, cambio):
    """n días seguidos de cartera; cambio(i) es el % de cada día."""
    from datetime import date

    hoy, valor, dias = date(2026, 12, 1), 1000.0, []
    for i in range(n):
        valor *= 1 + cambio(i) / 100
        dias.append(panel.Dia(hoy - timedelta(days=n - 1 - i), valor, None))
    return dias


def _filas_riesgo(*pares):
    filas, _ = panel.filas_cartera(
        [Posicion(c, 1) for c, _ in pares], dict(pares), {}, {}
    )
    return filas


def test_riesgo_con_sharpe_de_la_cartera_y_de_bitcoin():
    calendario = _calendario(100, lambda i: 2 if i % 2 else -1)
    btc = [(d.dia, 100.0 * (1.01 if i % 2 else 0.99)) for i, d in enumerate(calendario)]
    filas = _filas_riesgo(("bitcoin", 700.0), ("solana", 300.0))

    r = panel.riesgo(filas, calendario, btc)

    # Los últimos 91 días: 90 cambios, como /sharpe a secas.
    assert r.sharpe.contados == 90
    assert r.sharpe.ratio > 1
    assert r.sharpe_btc is not None
    # Nunca baja dos días seguidos: su peor caída es de un 1 %.
    assert r.calmar.peor == pytest.approx(-1)
    assert r.calmar.dias == 90
    assert r.reparto.mayor == "bitcoin"
    assert r.reparto.peso == pytest.approx(70)
    assert r.reparto.equivalentes == pytest.approx(1 / (0.7**2 + 0.3**2))


def test_riesgo_sin_un_mes_va_sin_sharpe():
    filas = _filas_riesgo(("bitcoin", 700.0), ("solana", 300.0))

    r = panel.riesgo(filas, _calendario(20, lambda i: 1), [])

    assert r.sharpe is None
    assert r.calmar is None
    assert r.sharpe_btc is None
    assert r.reparto.cuantas == 2


def test_riesgo_solo_con_bitcoin_no_se_compara_consigo():
    calendario = _calendario(60, lambda i: 2 if i % 2 else -1)
    btc = [(d.dia, d.valor) for d in calendario]

    r = panel.riesgo(_filas_riesgo(("bitcoin", 1000.0)), calendario, btc)

    assert r.sharpe is not None
    assert r.sharpe_btc is None


def test_abanico_como_futuro():
    from crypto_tracker.inversion import futuro

    calendario = _calendario(120, lambda i: 2 if i % 2 else -1)
    suyos = [(d.dia, d.valor) for d in calendario][-91:]

    a = panel.abanico(calendario, 5000.0)

    # El último día del abanico es lo mismo que diría /futuro 30d.
    f = futuro.calcular(5000.0, suyos, 30)
    assert a.futuro == f
    assert a.probable[-1] == pytest.approx(f.probable)
    assert a.casi_seguro[-1] == pytest.approx(f.casi_seguro)
    # Hoy empieza cerrado, en lo que vale.
    assert a.probable[0] == (5000.0, 5000.0)
    assert len(a.probable) == 31
    assert len(a.pasado) == 30
    assert a.pasado[-1] == suyos[-1]


def test_el_abanico_se_abre_cada_vez_menos():
    a = panel.abanico(_calendario(60, lambda i: 3 if i % 2 else -2), 1000.0)

    anchos = [arriba - abajo for abajo, arriba in a.casi_seguro]
    pasos = [d - c for c, d in zip(anchos, anchos[1:], strict=False)]
    assert all(p > 0 for p in pasos)
    assert pasos[-1] < pasos[0]


def test_sin_dos_semanas_no_hay_abanico():
    assert panel.abanico(_calendario(10, lambda i: 1), 1000.0) is None


def _lotes_bitcoin(moneda="eur"):
    movimientos = [
        Movimiento(1, "bitcoin", "compra", 0.1, 3000.0, None, AHORA - timedelta(300)),
        Movimiento(
            2,
            "bitcoin",
            "compra",
            0.1,
            7000.0,
            Posicion("bitcoin", 0.1, 3000.0),
            AHORA - timedelta(10),
        ),
    ]
    posiciones = [Posicion("bitcoin", 0.2, 10000.0)]
    filas, _ = panel.filas_cartera(posiciones, {"bitcoin": 60000.0}, {}, {})
    return panel.lotes(filas, posiciones, movimientos, AHORA.year, moneda)


def test_lotes_como_lotes_y_sivendo():
    [b] = _lotes_bitcoin()

    # El más viejo sale primero: es el que más gana.
    assert [v.coste for v in b.lotes.vivos] == [3000.0, 7000.0]
    assert b.lotes.vivos[0].ganancia == pytest.approx(3000)
    assert b.lotes.vivos[1].ganancia == pytest.approx(-1000)
    # Vendiéndolo todo a 60.000: 12.000 de 10.000, y el 19 % de 2.000.
    assert b.ganancia == pytest.approx(2000)
    assert b.hacienda == pytest.approx(380)


def test_lotes_en_dolares_sin_hacienda():
    [b] = _lotes_bitcoin("usd")

    assert b.ganancia == pytest.approx(2000)
    assert b.hacienda is None


def test_sin_cartera_no_hay_lotes():
    assert panel.lotes([], [], [], AHORA.year, "eur") == []


@pytest.mark.parametrize(
    "total, meta, sale",
    [
        (6000.0, 10000.0, 10000.0),  # tu /meta
        (12000.0, 10000.0, 30000.0),  # ya la pasaste: el doble, redondo
        (12500.0, None, 30000.0),
        (430.0, None, 900.0),
        (None, None, 10000.0),
        (0.0, None, 10000.0),
    ],
)
def test_la_meta_con_la_que_abre_el_plan(total, meta, sale):
    assert panel.meta_plan(total, meta) == sale


def _movido(id_, dias, coste, cantidad=0.01, tipo="compra"):
    return Movimiento(
        id_, "bitcoin", tipo, cantidad, coste, None, AHORA - timedelta(days=dias)
    )


def _serie_btc(precio_de):
    return [(AHORA - timedelta(days=d), precio_de(d)) for d in range(60, -1, -1)]


def test_compras_como_timing_con_lo_guardado():
    # La de hace 30 días salió a 500 (50.000) con todo alrededor a 60.000.
    movs = [_movido(1, 30, 500.0), _movido(2, 400, 300.0)]

    c = panel.compras(movs, {"bitcoin": _serie_btc(lambda d: 60000.0)}, [], {})

    assert len(c.timing.compras) == 1
    # La de hace 400 días no tiene precios guardados alrededor: fuera.
    assert c.timing.fuera == 1
    assert c.timing.ahorro == pytest.approx(100 / 6)
    assert c.sesgo is None


def test_compras_como_sesgo_con_los_indices():
    from crypto_tracker.indicadores.miedo import Indice

    movs = [_movido(i, i, 500.0) for i in (1, 2, 3)]
    indices = [
        Indice(20, "Extreme Fear", (AHORA - timedelta(days=i)).date())
        for i in (1, 2, 3)
    ]

    c = panel.compras(movs, {}, indices, {"bitcoin": 60000.0})

    assert c.timing is None
    assert c.sesgo.compras.humor == "miedo"
    assert c.sesgo.compras.grupos[0].cambio == pytest.approx(20)


def test_sin_compras_ni_indices_no_hay_tarjeta():
    assert panel.compras([], {}, [], {}) is None
    assert panel.compras([_movido(1, 400, 300.0)], {}, [], {}) is None


def test_equilibrio_como_el_comando():
    filas, _ = panel.filas_cartera(
        [
            Posicion("bitcoin", 0.1, 5000.0),
            Posicion("solana", 10.0, 3000.0),
            Posicion("pepe", 1000.0),
        ],
        {"bitcoin": 60000.0, "solana": 150.0, "pepe": 0.01},
        {},
        {},
    )

    e = panel.equilibrio(filas)

    # Solana salió a 300 y está a 150: le falta un 100 %. Bitcoin ya gana.
    assert [c.coin_id for c in e.criptos] == ["solana", "bitcoin"]
    assert e.criptos[0].falta == pytest.approx(100)
    assert e.criptos[1].falta < 0
    assert e.sin_coste == ["pepe"]
    # Sin saber lo que costó pepe, el total saldría de menos.
    assert e.total is None


def test_sin_lo_que_costo_no_hay_equilibrio():
    filas, _ = panel.filas_cartera([Posicion("pepe", 10.0)], {"pepe": 1.0}, {}, {})

    assert panel.equilibrio(filas) is None


def test_arrastre_como_escenario():
    filas = _filas_riesgo(
        ("bitcoin", 500.0), ("solana", 300.0), ("tether", 100.0), ("pepe", 100.0)
    )

    sale = panel.arrastre(filas, {"solana": 1.6, "pepe": None})

    # Las estables no se mueven y las que no tienen días van como bitcoin.
    assert sale == {"bitcoin": 1.0, "solana": 1.6, "tether": 0.0, "pepe": 1.0}


def test_sin_cartera_no_hay_arrastre():
    assert panel.arrastre([], {}) == {}


def test_sin_cartera_no_hay_riesgo():
    assert panel.riesgo([], _calendario(60, lambda i: 1), []) is None


def _serie_cascada(antes, ahora):
    t0 = datetime(2026, 11, 1, tzinfo=timezone.utc)
    return [(t0, antes), (t0 + timedelta(days=7), ahora)]


def test_cascada_de_lo_que_valia_a_lo_que_vale():
    serie = _serie_cascada(
        {"bitcoin": 1000.0, "ethereum": 500.0, "solana": 200.0},
        {"bitcoin": 1100.0, "ethereum": 450.0, "solana": 230.0},
    )

    c = panel.cascada(serie)

    assert (c.antes, c.ahora) == (1700.0, 1780.0)
    # Primero las que empujan hacia donde ha ido: ha subido.
    assert [(e.coin_id, e.desde, e.hasta) for e in c.escalones] == [
        ("bitcoin", 1700.0, 1800.0),
        ("solana", 1800.0, 1830.0),
        ("ethereum", 1830.0, 1780.0),
    ]
    assert sum(e.puntos for e in c.escalones) == pytest.approx(c.porcentaje)
    # El eje va de un poco por debajo de lo más bajo a lo más alto.
    assert c.alto == 1830.0
    assert c.bajo == pytest.approx(1700 - 130 * 0.4)
    assert c.altura(c.alto) == 1
    assert 0 < c.altura(c.antes) < c.altura(c.ahora) < 1


def test_cascada_junta_en_otras_las_que_menos_ponen():
    antes = {f"c{i}": 100.0 for i in range(8)}
    ahora = {f"c{i}": 100.0 + i for i in range(8)}

    c = panel.cascada(_serie_cascada(antes, ahora))

    nombres = [e.coin_id for e in c.escalones]
    assert len(nombres) == panel.ESCALONES
    assert nombres[:5] == ["c7", "c6", "c5", "c4", "c3"]
    otras = c.escalones[-1]
    assert otras.coin_id == "otras"
    assert otras.cambio == 0 + 1 + 2
    assert c.escalones[-1].hasta == c.ahora == 828.0


@pytest.mark.parametrize(
    "antes, ahora",
    [
        ({"bitcoin": 1000.0}, {"bitcoin": 1100.0}),  # una sola: sería la cartera
        ({"bitcoin": 10.0, "eth": 5.0}, {"bitcoin": 10.0, "eth": 5.0}),  # quieta
    ],
)
def test_sin_cascada(antes, ahora):
    assert panel.cascada(_serie_cascada(antes, ahora)) is None


def test_cascada_sin_bastante_tramo():
    t0 = datetime(2026, 11, 1, tzinfo=timezone.utc)
    serie = [(t0, {"a": 1.0, "b": 1.0}), (t0 + timedelta(minutes=5), {"a": 2, "b": 1})]

    assert panel.cascada(serie) is None


def _vigilada(coin_id, precio, cambio=1.0):
    return panel.Vigilada(coin_id, Watch(coin_id, percent=5), precio, cambio)


def test_la_cinta_lleva_las_que_tienen_precio():
    vigiladas = [
        _vigilada("bitcoin", 60000.0),
        _vigilada("cardano", None),
        _vigilada("solana", 150.0),
    ]

    assert [v.coin_id for v in panel.cinta(vigiladas)] == ["bitcoin", "solana"]


def test_sin_dos_con_precio_no_hay_cinta():
    assert panel.cinta([_vigilada("bitcoin", 60000.0), _vigilada("eth", None)]) == []
    assert panel.cinta([]) == []


@pytest.mark.parametrize("n, sale", [(0, 0), (1, 8), (2, 4), (3, 3), (8, 1), (12, 1)])
def test_vueltas_de_la_cinta_hasta_llenar_el_ancho(n, sale):
    assert panel.vueltas_cinta(n) == sale


def _cierres_semaforo():
    from datetime import date

    hoy = date(2026, 11, 20)
    # Bitcoin sube un 2 % cada día, solana baja otro tanto y ethereum lleva tres.
    cierres = [
        (hoy - timedelta(days=89 - i), "bitcoin", 100.0 * 1.02**i) for i in range(90)
    ]
    cierres += [
        (hoy - timedelta(days=89 - i), "solana", 100.0 * 0.98**i) for i in range(90)
    ]
    cierres += [(hoy - timedelta(days=i), "ethereum", 50.0) for i in range(3)]
    return hoy, cierres


def test_impulso_de_cada_una():
    _, cierres = _cierres_semaforo()

    sale = panel.impulsos(cierres[::-1])

    assert sale["bitcoin"].hoy == "verde"
    assert sale["solana"].hoy == "rojo"
    # Con tres días no le da para el MACD.
    assert "ethereum" not in sale


def test_supertrend_de_cada_una():
    inicio = datetime(2026, 11, 1, 12, tzinfo=timezone.utc)
    # Un precio cada día: en la vela, alto, bajo y cierre son el mismo.
    sube = [(inicio + timedelta(days=i), 100.0 + 2 * i) for i in range(30)]
    baja = [(inicio + timedelta(days=i), 200.0 - 3 * i) for i in range(30)]

    sale = panel.supertrends({"bitcoin": sube, "solana": baja, "ethereum": sube[:5]})

    assert sale["bitcoin"].sube
    assert not sale["solana"].sube
    assert "ethereum" not in sale


def test_lateral_de_cada_una_sin_las_de_en_medio():
    inicio = datetime(2026, 11, 1, tzinfo=timezone.utc)

    def serie(cierres):
        # Cuatro precios al día: abre, toca arriba y abajo y cierra.
        puntos = []
        for d, c in enumerate(cierres):
            dia = inicio + timedelta(days=d)
            for h, p in ((1, c - 1), (6, c + 2), (12, c - 2), (23, c)):
                puntos.append((dia + timedelta(hours=h), p))
        return puntos

    recta = serie([100.0 + 10 * i for i in range(20)])
    vaiven = serie([100.0, 110.0] * 10)

    sale = panel.laterales({"bitcoin": recta, "solana": vaiven, "eth": recta[:8]})

    assert sale["bitcoin"].zona == "tendencia"
    assert sale["solana"].zona == "lado"
    assert "eth" not in sale


def test_comprimir_solo_lo_que_gana_algo():
    import gzip

    from crypto_tracker.informes.panel import comprimir

    pagina = b"<p>hola</p>" * 500

    menos = comprimir(pagina, "text/html; charset=utf-8", "br, gzip;q=0.8")
    assert gzip.decompress(menos) == pagina
    assert len(menos) < len(pagina) / 3
    assert comprimir(pagina, "text/html", "") is None
    assert comprimir(pagina, "text/html", "br, gzip;q=0") is None
    assert comprimir(pagina, "image/png", "gzip") is None
    assert comprimir(b"corto", "text/html", "gzip") is None


def test_cabeceras_solo_telegram_puede_meterlo_en_un_marco():
    from crypto_tracker.informes.panel import cabeceras

    for ruta in ("", "/", "/?clave=/app", "/ver?pase=1", "/api.json"):
        politica = cabeceras(ruta)["Content-Security-Policy"]
        assert "frame-ancestors 'none'" in politica
        assert "telegram" not in politica
    for ruta in ("/app", "/app/panel?sesion=1.a"):
        politica = cabeceras(ruta)["Content-Security-Policy"]
        assert "frame-ancestors https://*.telegram.org" in politica
        assert "https://telegram.org" in politica
    assert cabeceras("/")["Referrer-Policy"] == "no-referrer"


def test_semaforo_de_cada_una_con_el_miedo_de_hoy():
    from crypto_tracker.indicadores.miedo import Indice

    hoy, cierres = _cierres_semaforo()

    sale = panel.semaforos(cierres, Indice(10, "Extreme Fear", hoy))

    assert sale["bitcoin"].luz == "verde"
    assert [v.nombre for v in sale["bitcoin"].votos] == [
        "RSI 100",
        "MACD",
        "Bollinger",
        "Medias",
        "Miedo 10",
    ]
    assert sale["solana"].luz == "ambar"
    # Con tres días no vota ninguno de sus precios: el miedo solo no basta.
    assert "ethereum" not in sale


def test_semaforo_sin_el_miedo_vota_con_lo_suyo():
    _, cierres = _cierres_semaforo()

    sale = panel.semaforos(cierres, None)

    assert sale["bitcoin"].luz == "ambar"
    assert len(sale["bitcoin"].votos) == 4


def test_semaforo_con_los_cierres_desordenados():
    from crypto_tracker.indicadores.miedo import Indice

    hoy, cierres = _cierres_semaforo()
    indice = Indice(10, "Extreme Fear", hoy)

    assert panel.semaforos(cierres[::-1], indice) == panel.semaforos(cierres, indice)


@pytest.mark.parametrize(
    "valor, sale",
    [(75, "caliente"), (70, "caliente"), (50, ""), (30, "fria"), (12, "fria")],
)
def test_zona_rsi(valor, sale):
    assert panel.zona_rsi(valor) == sale


@pytest.mark.parametrize(
    "ruta, sale",
    [
        ("/", "valor"),
        ("/?orden=24h", "24h"),
        ("/?tramo=30d&orden=ganancia", "ganancia"),
        ("/?orden=nombre", "valor"),
    ],
)
def test_orden_de_la_cartera(ruta, sale):
    assert panel.orden(ruta) == sale


@pytest.mark.parametrize(
    "ruta, sale",
    [
        ("/", "tuyo"),
        ("/?orden=24h&vigilo=rsi", "rsi"),
        ("/?vigilo=ganancia", "tuyo"),
    ],
)
def test_orden_de_lo_que_vigilas(ruta, sale):
    assert panel.orden_vigilo(ruta) == sale


@pytest.mark.parametrize(
    "como, sale",
    [
        ("tuyo", ["solana", "cardano", "bitcoin"]),
        ("24h", ["bitcoin", "solana", "cardano"]),
        ("rsi", ["cardano", "bitcoin", "solana"]),
        ("nombre", ["bitcoin", "cardano", "solana"]),
    ],
)
def test_ordenar_lo_que_vigilas(como, sale):
    # A cardano le falta el de 24 h y a solana el RSI: van al final.
    lista = [
        panel.Vigilada("solana", Watch("solana", percent=5), 1.0, -2.0),
        panel.Vigilada("cardano", Watch("cardano", percent=5), 1.0, None, rsi=70.0),
        panel.Vigilada("bitcoin", Watch("bitcoin", percent=5), 1.0, 3.0, rsi=40.0),
    ]

    assert [v.coin_id for v in panel.ordenar_vigiladas(lista, como)] == sale


def _filas_para_ordenar():
    filas, _ = panel.filas_cartera(
        [
            Posicion("bitcoin", 0.1, 5000.0),  # vale 6000, gana un 20 %
            Posicion("solana", 10, 500.0),  # vale 1000, gana un 100 %
            Posicion("ethereum", 1),  # vale 3000, sin lo que costó
        ],
        {"bitcoin": 60000.0, "solana": 100.0, "ethereum": 3000.0},
        {"bitcoin": 66000.0, "solana": 90.0},
        {},
    )
    return filas


@pytest.mark.parametrize(
    "como, sale",
    [
        ("valor", ["bitcoin", "ethereum", "solana"]),
        # ethereum no tiene precio de ayer: al final
        ("24h", ["solana", "bitcoin", "ethereum"]),
        ("ganancia", ["solana", "bitcoin", "ethereum"]),
    ],
)
def test_ordenar_la_cartera(como, sale):
    assert [f.coin_id for f in panel.ordenar(_filas_para_ordenar(), como)] == sale


# --- las próximas fechas ---


def _local(y, m, d, h=12):
    from datetime import datetime as dt

    return dt(y, m, d, h).astimezone()


def _compra(y, m, d, coin_id="bitcoin"):
    from datetime import datetime as dt

    return Movimiento(
        1, coin_id, "compra", 0.01, 600, None, dt(y, m, d, 12).astimezone()
    )


def test_fechas_sin_hora_de_resumen_ni_compras():
    fechas = panel.proximas(_local(2026, 11, 29), None, [])

    assert [f.que for f in fechas] == [
        "Abre la campaña de la Renta",
        "El halving de bitcoin, más o menos",
    ]
    assert fechas[0].dia.isoformat() == "2027-04-01"


def test_fechas_con_los_resumenes_lo_mas_cerca_primero():
    from datetime import time

    # Domingo 29 a mediodía, con el resumen a las 9: el de la semana ya pasó.
    fechas = panel.proximas(_local(2026, 11, 29), time(9), [])

    assert [(f.dia.isoformat(), f.emoji) for f in fechas[:3]] == [
        ("2026-12-01", "📆"),
        ("2026-12-06", "🗓️"),
        ("2027-01-01", "🎆"),
    ]
    assert fechas[0].que == "El resumen del mes, a las 09:00"


def test_si_hoy_toca_y_aun_no_es_la_hora_sale_hoy():
    from datetime import time

    fechas = panel.proximas(_local(2026, 11, 29, 8), time(9), [])

    assert fechas[0].dia.isoformat() == "2026-11-29"
    assert fechas[0].emoji == "🗓️"


def test_cumpleanos_de_las_compras_en_los_proximos_dos_meses():
    compras = [
        _compra(2025, 12, 10),  # cumple 1 año en 11 días
        _compra(2024, 1, 15, "solana"),  # 3 años, en 47 días
        _compra(2025, 6, 1),  # queda lejos
        _compra(2026, 11, 1),  # aún no cumple nada
    ]

    fechas = panel.proximas(_local(2026, 11, 29), None, compras)
    cumples = [f.que for f in fechas if f.emoji == "🎂"]

    assert cumples == [
        "Tu compra de Bitcoin cumple 1 año",
        "Tu compra de Solana cumple 3 años",
    ]


def test_la_compra_de_un_29_de_febrero_cumple_el_28():
    fechas = panel.proximas(_local(2027, 2, 20), None, [_compra(2024, 2, 29)])

    assert [f.dia.isoformat() for f in fechas if f.emoji == "🎂"] == ["2027-02-28"]


def test_las_compras_de_recordar_salen_el_dia_que_tocan():
    from crypto_tracker.avisos.recordar import Recordatorio

    # Domingo 29: el lunes es mañana y el jueves, el 3.
    lista = [Recordatorio("bitcoin", 0, 50), Recordatorio("solana", 3, 20.5)]
    fechas = panel.proximas(_local(2026, 11, 29), None, [], recordatorios=lista)
    compras = [(f.dia.isoformat(), f.que) for f in fechas if f.emoji == "🛒"]

    assert compras == [
        ("2026-11-30", "Tus €50,00 de Bitcoin de cada lunes"),
        ("2026-12-03", "Tus €20,50 de Solana de cada jueves"),
    ]


def test_la_compra_de_hoy_pasa_a_la_semana_que_viene_si_ya_se_mando():
    from datetime import date, time

    from crypto_tracker.avisos.recordar import Recordatorio

    domingo = Recordatorio("bitcoin", 6, 50)
    mandado = Recordatorio("bitcoin", 6, 50, ultimo=date(2026, 11, 29))

    def dia(r, hora, h):
        fechas = panel.proximas(
            _local(2026, 11, 29, h), hora, [], recordatorios=[r], moneda="usd"
        )
        return next(f.dia.isoformat() for f in fechas if f.emoji == "🛒")

    assert dia(domingo, time(10), 9) == "2026-11-29"
    assert dia(domingo, time(10), 11) == "2026-12-06"
    # Sin /horario, a las 9 de recordar.HORA.
    assert dia(domingo, None, 8) == "2026-11-29"
    assert dia(domingo, None, 9) == "2026-12-06"
    assert dia(mandado, time(23), 9) == "2026-12-06"


def test_como_mucho_cinco_fechas():
    from datetime import time

    compras = [_compra(2020, 12, d) for d in range(1, 10)]

    assert len(panel.proximas(_local(2026, 11, 29), time(9), compras)) == panel.FECHAS


def test_reparto_con_el_color_por_su_sitio_en_la_cartera():
    filas = panel.ordenar(_filas_para_ordenar(), "ganancia")

    trozos = panel.reparto(filas, ["bitcoin", "solana", "ethereum"])

    # De más a menos, pero bitcoin es el color 0 por ir primero en la cartera.
    assert [(t.coin_id, t.color) for t in trozos] == [
        ("bitcoin", 0),
        ("ethereum", 2),
        ("solana", 1),
    ]
    assert sum(t.peso for t in trozos) == pytest.approx(100)


def _con_ideal():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 0.1, 5000.0), Posicion("solana", 10, 500.0)],
        {"bitcoin": 60000.0, "solana": 200.0},
        {},
        {},
    )
    return filas, panel.reparto(filas, ["bitcoin", "solana"])


def test_objetivos_del_ideal_en_el_orden_del_anillo():
    from crypto_tracker.inversion.ideal import Ideal

    filas, trozos = _con_ideal()
    suyo = Ideal({"solana": 30, "bitcoin": 50, "cardano": 20}, margen=5)

    lista = panel.objetivos(filas, trozos, suyo, [])

    # A solana le faltan 5 puntos, justo el margen: ya cuenta como fuera.
    assert [(o.coin_id, o.objetivo, o.color, o.fuera) for o in lista] == [
        ("bitcoin", 50, 0, True),
        ("solana", 30, 1, True),
        ("cardano", 20, None, True),
    ]
    assert lista[0].peso == pytest.approx(75)
    assert lista[2].peso == 0


def test_lo_que_no_esta_en_el_ideal_se_quiere_a_cero():
    from crypto_tracker.inversion.ideal import Ideal

    filas, trozos = _con_ideal()

    lista = panel.objetivos(filas, trozos, Ideal({"bitcoin": 80}, margen=10), [])

    assert [(o.coin_id, o.objetivo, o.fuera) for o in lista] == [
        ("bitcoin", 80, False),
        ("solana", 0, True),
    ]


def test_sin_ideal_o_sin_algun_precio_no_hay_objetivos():
    from crypto_tracker.inversion.ideal import Ideal

    filas, trozos = _con_ideal()
    suyo = Ideal({"bitcoin": 50, "solana": 50})

    assert panel.objetivos(filas, trozos, None, []) == []
    assert panel.objetivos(filas, trozos, suyo, ["cardano"]) == []
    assert panel.objetivos(filas[:1], trozos[:1], suyo, []) == []


def test_las_alertas_dormidas_van_al_final():
    lista = [
        Puntual(1, "bitcoin", 70000, True, repite=True, dormida=True),
        Puntual(2, "solana", 120, False),
    ]

    sale = panel.alertas(lista, {"bitcoin": 70100.0, "solana": 133.0}, None)

    assert [a.id for a in sale] == [2, 1]


def test_siguiente_aviso_por_porcentaje():
    w = Watch("bitcoin", percent=5)

    assert panel.siguiente_aviso(w, "%60000.0", 61000.0) == (63000.0, 57000.0)


def test_siguiente_aviso_por_escalones():
    w = Watch("bitcoin", step=1000)

    assert panel.siguiente_aviso(w, "60000", 60400.0) == (61000.0, 60000.0)


def test_siguiente_aviso_no_repite_lo_que_dice_la_regla():
    w = Watch("bitcoin", min_price=50000, max_price=70000)

    assert panel.siguiente_aviso(w, None, 60000.0) == (None, None)


def test_siguiente_aviso_sin_precio_o_recien_puesta():
    w = Watch("bitcoin", percent=5)

    assert panel.siguiente_aviso(w, "%60000.0", None) == (None, None)
    assert panel.siguiente_aviso(w, None, 60000.0) == (None, None)


def test_record_cuenta_lo_que_vale_ahora():
    serie = [(AHORA - timedelta(days=2), 1000.0), (AHORA - timedelta(days=1), 1500.0)]

    r = panel.record(serie, 1200.0, AHORA)

    assert r.maximo == 1500.0
    assert r.ahora == 1200.0
    assert r.caida == pytest.approx(-20.0)


def test_record_si_ahora_vale_mas_que_nunca():
    serie = [(AHORA - timedelta(days=1), 1000.0)]

    r = panel.record(serie, 1100.0, AHORA)

    assert r.en_record
    assert r.cuando == AHORA


def test_record_sin_serie():
    assert panel.record([], 1000.0, AHORA) is None


def test_sin_precio_de_ayer_no_hay_dinero_24h():
    filas, _ = panel.filas_cartera(
        _cartera(), {"bitcoin": 60000.0, "solana": 100.0}, {}, {}
    )

    assert panel.Panel("eur", filas, [], [], [], AHORA).dinero_24h is None


def _vig(coin_id, cambio):
    return panel.Vigilada(coin_id, Watch(coin_id, percent=5), 100.0, cambio)


def test_la_que_mas_sube_y_la_que_mas_baja():
    lista = [_vig("bitcoin", 1.2), _vig("solana", -4.0), _vig("ethereum", 3.5)]

    assert panel.extremos_24h(lista) == ("ethereum", "solana")


def test_si_todas_suben_ninguna_baja():
    lista = [_vig("bitcoin", 1.2), _vig("ethereum", 3.5)]

    assert panel.extremos_24h(lista) == ("ethereum", None)


def test_con_una_o_sin_cambio_no_se_marca_nada():
    assert panel.extremos_24h([_vig("bitcoin", 2.0)]) == (None, None)
    assert panel.extremos_24h([_vig("bitcoin", 2.0), _vig("solana", None)]) == (
        None,
        None,
    )


def test_posicion_del_medio_en_la_mini():
    linea = [100.0, 120.0, 110.0]

    assert panel.posicion_medio(linea, 110.0) == (0.5, "dentro")
    assert panel.posicion_medio(linea, 150.0) == (0.0, "arriba")
    assert panel.posicion_medio(linea, 80.0) == (1.0, "abajo")


def test_posicion_del_medio_sin_coste_o_sin_linea():
    assert panel.posicion_medio([100.0, 120.0], None) is None
    assert panel.posicion_medio([100.0], 100.0) is None
    assert panel.posicion_medio([100.0, 100.0], 100.0) == (0.5, "dentro")


def _venta(cantidad, cobrado, antes, coin_id="bitcoin"):
    return Movimiento(1, coin_id, "venta", cantidad, cobrado, antes, AHORA)


def test_realizada_suma_lo_ganado_en_cada_venta():
    lista = [
        _venta(0.05, 3000, Posicion("bitcoin", 0.1, 5000.0)),
        _venta(5, 400, Posicion("solana", 10, 1000.0), "solana"),
        _hecho("compra", 0.01, 500, 2),
    ]

    # 3000 - 2500 de bitcoin y 400 - 500 de solana
    assert panel.realizada(lista) == pytest.approx(400.0)


def test_realizada_sin_ventas_que_contar_es_none():
    assert panel.realizada([]) is None
    assert panel.realizada([_hecho("compra", 0.01, 500, 2)]) is None
    # De antes de apuntar a cuánto vendías: no se sabe lo que dio.
    assert (
        panel.realizada([_venta(0.05, None, Posicion("bitcoin", 0.1, 5000.0))]) is None
    )


def test_busca_por_nombre_y_por_simbolo():
    assert panel.busca("bitcoin") == "bitcoin btc"
    assert panel.busca("shiba-inu") == "shiba inu shib"
    # Una que no está entre las conocidas, solo por su nombre.
    assert panel.busca("una-rara") == "una rara"


def _con_comision(comision, cuando, tipo="compra"):
    return Movimiento(1, "bitcoin", tipo, 0.01, 600, None, cuando, comision=comision)


def test_comisiones_solo_las_de_este_año():
    lista = [
        _con_comision(1.5, AHORA),
        _con_comision(0.5, AHORA - timedelta(days=3), "venta"),
        _con_comision(9.0, AHORA - timedelta(days=400)),
    ]

    c = panel.comisiones(lista, 2026)

    assert c.total == pytest.approx(2.0)
    assert c.con == 2


def test_sin_comisiones_apuntadas_no_hay_nada_que_enseñar():
    assert panel.comisiones([], 2026) is None
    assert panel.comisiones([_con_comision(None, AHORA)], 2026) is None


def test_hodl_de_cada_una_por_su_id():
    compra = Movimiento(
        1, "bitcoin", "compra", 0.1, 5000, None, AHORA - timedelta(days=40)
    )

    sale = panel.hodl([Posicion("bitcoin", 0.1, 5000.0)], [compra], AHORA.date())

    assert list(sale) == ["bitcoin"]
    assert sale["bitcoin"].dias(AHORA.date()) == 40
    assert not sale["bitcoin"].venta


def test_hodl_sin_movimientos_no_sabe_desde_cuando():
    assert panel.hodl([Posicion("bitcoin", 0.1, 5000.0)], [], AHORA.date()) == {}


def test_recientes_con_su_nota():
    con = Movimiento(
        1, "bitcoin", "compra", 0.01, 500, None, AHORA, nota="aprovechando la bajada"
    )

    sale = panel.recientes([con, _hecho("venta", 0.01, 700, 2)], {})

    assert sale[0].nota == "aprovechando la bajada"
    assert sale[1].nota is None


def _dias(*cambios):
    from datetime import date

    inicio = date(2026, 11, 2)
    # "-" es un día sin valor: los que aún no han llegado de esta semana.
    return [
        panel.Dia(
            inicio + timedelta(days=i), *((None, None) if c == "-" else (100.0, c))
        )
        for i, c in enumerate(cambios)
    ]


def test_racha_de_ahora_y_la_mas_larga_en_verde():
    # 1 verde, 3 verdes, 1 rojo, 2 verdes, y lo que falta de la semana
    dias = _dias(1.0, -1.0, 2.0, 1.0, 0.5, -0.3, 1.0, 2.0, "-", "-")

    ahora, larga = panel.rachas(dias, 0.05)

    assert (ahora.dias, ahora.sube) == (2, True)
    assert larga.dias == 3
    assert larga.desde.isoformat() == "2026-11-04"
    assert larga.hasta.isoformat() == "2026-11-06"


def test_racha_un_dia_plano_la_corta():
    ahora, larga = panel.rachas(_dias(1.0, 1.0, 0.01, -1.0, -2.0), 0.05)

    assert (ahora.dias, ahora.sube) == (2, False)
    assert larga.dias == 2


def test_racha_sin_datos_o_sin_verdes():
    assert panel.rachas([], 0.05) == (None, None)
    ahora, larga = panel.rachas(_dias(None, -1.0), 0.05)
    assert (ahora.dias, ahora.sube) == (1, False)
    assert larga is None


def _foto(horas, bitcoin):
    from crypto_tracker.indicadores.dominancia import Foto

    return Foto(AHORA - timedelta(hours=horas), bitcoin, None, None)


def test_dominio_con_lo_que_ha_cambiado_desde_ayer():
    d = panel.dominio([_foto(30, 56.9), _foto(5, 57.3)], AHORA)

    assert d.bitcoin == 57.3
    assert d.cambio == pytest.approx(0.4)


def test_dominio_sin_la_de_ayer_no_hay_cambio():
    d = panel.dominio([_foto(5, 57.3)], AHORA)

    assert d.bitcoin == 57.3
    assert d.cambio is None


def test_dominio_con_la_serie_y_lo_de_30_dias():
    fotos = [_foto(24 * d + 5, 60.0 - d * 0.1) for d in range(40, -1, -1)]

    d = panel.dominio(fotos, AHORA)

    assert len(d.serie) == 41
    assert d.serie[-1] == (fotos[-1].cuando, 60.0)
    # Hace 30 días era 57: ha ganado 3 puntos.
    assert d.largo == (30, pytest.approx(3.0))


def test_dominio_con_una_semana_se_queda_en_7_dias():
    fotos = [_foto(24 * d + 5, 58.0 + d) for d in range(8, -1, -1)]

    assert panel.dominio(fotos, AHORA).largo == (7, pytest.approx(-7.0))
    assert panel.dominio(fotos[-3:], AHORA).largo is None


def test_dominio_vieja_o_sin_fotos_no_sale():
    assert panel.dominio([], AHORA) is None
    # Una de hace dos días ya no es la de hoy.
    assert panel.dominio([_foto(48, 57.3)], AHORA) is None


def test_desde_la_primera_compra():
    vieja = Movimiento(
        1, "bitcoin", "compra", 0.01, 500, None, AHORA - timedelta(days=79)
    )
    venta = _hecho("venta", 0.01, 700, 24 * 100)

    assert panel.desde([venta, vieja, _hecho("compra", 0.01, 500, 2)]) == (
        (AHORA - timedelta(days=79)).astimezone().date()
    )


def test_desde_sin_compras():
    assert panel.desde([]) is None


def test_hacienda_cuenta_las_ventas_de_este_año():
    lista = [
        _venta(0.05, 3000, Posicion("bitcoin", 0.1, 5000.0)),
        Movimiento(
            2,
            "solana",
            "venta",
            5,
            900,
            Posicion("solana", 10, 1000.0),
            AHORA - timedelta(days=400),
        ),
    ]

    h = panel.hacienda(lista, 2026, "eur")

    # 3000 - 2500; la de solana es del año pasado
    assert h.ganancia == pytest.approx(500.0)
    assert h.total == pytest.approx(95.0)


def test_hacienda_sin_ventas_que_contar_o_en_dolares_es_none():
    vendida = _venta(0.05, 3000, Posicion("bitcoin", 0.1, 5000.0))

    assert panel.hacienda([], 2026, "eur") is None
    assert panel.hacienda([vendida], 2026, "usd") is None
    assert panel.hacienda([vendida], 2025, "eur") is None
    sin_cobro = _venta(0.05, None, Posicion("bitcoin", 0.1, 5000.0))
    assert panel.hacienda([sin_cobro], 2026, "eur") is None


def _mov_medio(hace, antes, tipo="compra"):
    cuando = AHORA - timedelta(days=hace)
    return Movimiento(hace, "bitcoin", tipo, 0.1, 5000, antes, cuando)


def _pasos(lista, ahora=50000.0):
    tramo = {"bitcoin": (AHORA - timedelta(days=10), AHORA)}
    return [
        (round(e.desde, 2), round(e.hasta, 2), round(e.medio))
        for e in panel.pasos_medio(lista, tramo, {"bitcoin": ahora}).get("bitcoin", [])
    ]


def test_el_precio_medio_cambia_con_cada_compra():
    lista = [
        _mov_medio(20, None),
        _mov_medio(5, Posicion("bitcoin", 0.1, 4000.0)),
        # Vender no lo mueve.
        _mov_medio(2, Posicion("bitcoin", 0.2, 10000.0), "venta"),
    ]
    assert _pasos(lista) == [(0, 0.5, 40000), (0.5, 1, 50000)]


def test_el_precio_medio_si_entras_a_mitad_o_sales_y_vuelves():
    assert _pasos([_mov_medio(5, None)]) == [(0.5, 1, 50000)]
    lista = [
        _mov_medio(8, Posicion("bitcoin", 0.1, 4000.0), "venta"),
        _mov_medio(5, None),
    ]
    assert _pasos(lista) == [(0, 0.2, 40000), (0.5, 1, 50000)]


def test_sin_cambios_de_precio_medio_no_hay_escalones():
    igual = Posicion("bitcoin", 0.1, 5000.0)
    assert _pasos([_mov_medio(20, None)]) == []
    assert _pasos([_mov_medio(5, igual)]) == []
    assert _pasos([_mov_medio(5, None)], ahora=None) == []


def test_marcas_solo_las_del_tramo_y_en_su_sitio():
    desde, hasta = AHORA - timedelta(days=10), AHORA
    lista = [
        Movimiento(1, "bitcoin", "compra", 0.1, 5000, None, AHORA - timedelta(days=5)),
        Movimiento(2, "bitcoin", "compra", 0.1, 4000, None, AHORA - timedelta(days=20)),
        Movimiento(3, "solana", "compra", 1, 100, None, AHORA - timedelta(days=1)),
        _venta(0.05, 3000, Posicion("bitcoin", 0.2, 9000.0)),
    ]

    sale = panel.marcas(lista, {"bitcoin": (desde, hasta)})

    assert list(sale) == ["bitcoin"]
    compra, venta = sale["bitcoin"]
    assert (compra.tipo, compra.precio, compra.x) == ("compra", 50000, 0.5)
    assert (venta.tipo, venta.precio, venta.x) == ("venta", 60000, 1.0)


def test_marcas_sin_precio_o_sin_tramo_no_salen():
    sin_coste = Movimiento(1, "bitcoin", "compra", 0.1, None, None, AHORA)

    assert (
        panel.marcas([sin_coste], {"bitcoin": (AHORA - timedelta(days=1), AHORA)}) == {}
    )
    assert panel.marcas([sin_coste], {"bitcoin": (AHORA, AHORA)}) == {}


def _filas_con_ganancia(*pares):
    posiciones = [Posicion(c, 1.0, invertido) for c, invertido, _ in pares]
    precios = {c: precio for c, _, precio in pares}
    filas, _ = panel.filas_cartera(posiciones, precios, {}, {})
    return filas


def test_aportes_de_la_que_mas_gana_a_la_que_mas_pierde():
    filas = _filas_con_ganancia(
        ("bitcoin", 100.0, 500.0), ("solana", 300.0, 100.0), ("ethereum", 50.0, 150.0)
    )

    sale = panel.aportes(filas)

    assert [a.coin_id for a in sale] == ["bitcoin", "ethereum", "solana"]
    assert [a.ganancia for a in sale] == [400.0, 100.0, -200.0]
    assert [a.ancho for a in sale] == [1.0, 0.25, 0.5]


def test_aportes_con_una_sola_o_sin_coste_no_salen():
    assert panel.aportes(_filas_con_ganancia(("bitcoin", 100.0, 500.0))) == []
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 1.0, None), Posicion("solana", 1.0, None)],
        {"bitcoin": 5.0, "solana": 1.0},
        {},
        {},
    )
    assert panel.aportes(filas) == []


def test_aportes_se_queda_con_las_que_mas_mueven():
    pares = [(f"moneda-{i}", 100.0, 100.0 + i) for i in range(1, 9)]

    sale = panel.aportes(_filas_con_ganancia(*pares))

    assert len(sale) == panel.APORTES
    assert sale[-1].coin_id == "moneda-3"


def test_marcas_de_la_cartera_juntas_y_por_fecha():
    serie = [(AHORA - timedelta(days=10), 100.0), (AHORA, 120.0)]
    lista = [
        Movimiento(1, "solana", "compra", 1, 100, None, AHORA - timedelta(days=2)),
        Movimiento(2, "bitcoin", "compra", 0.1, 5000, None, AHORA - timedelta(days=5)),
        Movimiento(3, "bitcoin", "compra", 0.1, 4000, None, AHORA - timedelta(days=20)),
    ]

    sale = panel.marcas_cartera(lista, serie)

    assert [(m.coin_id, m.x) for m in sale] == [("bitcoin", 0.5), ("solana", 0.8)]


def test_marcas_de_la_cartera_sin_serie():
    compra = Movimiento(1, "bitcoin", "compra", 0.1, 5000, None, AHORA)

    assert panel.marcas_cartera([compra], [(AHORA, 1.0)]) == []


def test_al_año_saca_el_porcentaje_de_rentabilidad():
    compra = Movimiento(1, "bitcoin", "compra", 0.1, 1000, None, AHORA - timedelta(365))

    # 1000 que hoy valen 1100, justo un año después
    assert panel.al_año([compra], {"bitcoin": 11000.0}, AHORA) == pytest.approx(10.0)


def test_al_año_con_menos_de_un_mes_o_sin_precio_es_none():
    reciente = Movimiento(1, "bitcoin", "compra", 0.1, 1000, None, AHORA - timedelta(5))
    vieja = Movimiento(2, "solana", "compra", 1, 100, None, AHORA - timedelta(90))

    assert panel.al_año([reciente], {"bitcoin": 11000.0}, AHORA) is None
    assert panel.al_año([vieja], {}, AHORA) is None
    assert panel.al_año([], {}, AHORA) is None


def _puesta(objetivo, coin_id="bitcoin", nota=None):
    return panel.Alerta(1, coin_id, objetivo, True, 60000.0, nota)


def test_rayas_de_las_alertas_dentro_del_tramo():
    alertas = [_puesta(55000, nota="comprar"), _puesta(3000, "ethereum")]

    rayas = panel.rayas(alertas, "bitcoin", (50000.0, 70000.0))

    assert len(rayas) == 1
    assert rayas[0].altura == pytest.approx(0.75)
    assert (rayas[0].zona, rayas[0].nota, rayas[0].stop) == ("dentro", "comprar", False)


def test_rayas_fuera_del_tramo_solo_la_mas_cercana_de_cada_lado():
    alertas = [_puesta(90000), _puesta(80000), _puesta(40000), _puesta(65000)]

    rayas = panel.rayas(alertas, "bitcoin", (50000.0, 70000.0))

    assert [(r.objetivo, r.zona) for r in rayas] == [
        (80000, "arriba"),
        (65000, "dentro"),
        (40000, "abajo"),
    ]


def test_rayas_del_stop_sin_su_nota():
    stop = _puesta(51000, nota="Stop: -15% sobre lo que te costó")

    raya = panel.rayas([stop], "bitcoin", (50000.0, 70000.0))[0]

    assert raya.stop
    assert raya.nota is None


def test_rebalanceo_para_volver_al_ideal():
    from crypto_tracker.inversion.ideal import Ideal

    filas, trozos = _con_ideal()
    suyo = Ideal({"bitcoin": 50, "solana": 50}, margen=5)
    precios = {"bitcoin": 60000.0, "solana": 200.0}

    pasos = panel.rebalanceo(
        filas, suyo, panel.objetivos(filas, trozos, suyo, []), precios
    )

    # 6000 y 2000 de 8000: a 4000 cada una
    assert [(p.coin_id, p.mover) for p in pasos] == [
        ("bitcoin", pytest.approx(-2000)),
        ("solana", pytest.approx(2000)),
    ]
    assert pasos[1].cantidad == pytest.approx(10)


def test_sin_rebalanceo_dentro_del_margen_o_sin_precio():
    from crypto_tracker.inversion.ideal import Ideal

    filas, trozos = _con_ideal()
    precios = {"bitcoin": 60000.0, "solana": 200.0}
    cerca = Ideal({"bitcoin": 72, "solana": 28}, margen=5)
    con_otra = Ideal({"bitcoin": 50, "cardano": 50}, margen=5)

    assert (
        panel.rebalanceo(
            filas, cerca, panel.objetivos(filas, trozos, cerca, []), precios
        )
        == []
    )
    lista = panel.objetivos(filas, trozos, con_otra, [])
    assert panel.rebalanceo(filas, con_otra, lista, precios) == []
    assert panel.rebalanceo(filas, None, [], precios) == []


def _dia(y, m, d, valor):
    from datetime import date

    return panel.Dia(date(y, m, d), valor, None)


def test_meses_del_cierre_de_uno_al_del_siguiente():
    from datetime import date

    dias = [
        _dia(2026, 9, 20, 1000.0),
        _dia(2026, 9, 30, 1100.0),
        _dia(2026, 10, 1, None),
        _dia(2026, 10, 31, 1210.0),
        _dia(2026, 11, 3, 968.0),
    ]

    lista = panel.meses(dias)

    assert [(m.mes, m.desde) for m in lista] == [
        (date(2026, 9, 1), date(2026, 9, 20)),
        (date(2026, 10, 1), None),
        (date(2026, 11, 1), None),
    ]
    assert [m.cambio for m in lista] == [
        pytest.approx(10.0),
        pytest.approx(10.0),
        pytest.approx(-20.0),
    ]


def test_meses_con_un_solo_dia_no_hay_nada():
    assert panel.meses([_dia(2026, 9, 20, 1000.0)]) == []
    assert panel.meses([]) == []


def test_caida_de_la_cartera_con_lo_de_ahora():
    serie = [
        (AHORA - timedelta(days=3), 1000.0),
        (AHORA - timedelta(days=2), 800.0),
        (AHORA - timedelta(days=1), 1100.0),
    ]

    c = panel.caida(serie, 990.0, AHORA)

    assert c.peor == pytest.approx(-20.0)
    assert c.recuperado == AHORA - timedelta(days=1)


def test_sin_caida_que_contar_es_none():
    serie = [(AHORA - timedelta(days=2), 1000.0), (AHORA - timedelta(days=1), 990.0)]

    assert panel.caida(serie, None, AHORA) is None
    assert panel.caida([], None, AHORA) is None


def test_fiesta_por_la_meta_o_por_el_record_del_dia():
    from datetime import date

    from crypto_tracker.inversion.record import Record

    hoy = date(2026, 11, 20)
    en_record = Record(1000.0, AHORA, 1000.0, AHORA - timedelta(30))
    lejos = Record(1200.0, AHORA, 1000.0, AHORA - timedelta(30))

    assert panel.fiesta(en_record, 1000.0, 900.0, hoy) == "meta-900"
    assert panel.fiesta(en_record, 1000.0, 5000.0, hoy) == "record-2026-11-20"
    assert panel.fiesta(lejos, 1000.0, None, hoy) is None
    assert panel.fiesta(None, None, 900.0, hoy) is None


def test_recompensas_de_este_año():
    lista = [
        Movimiento(1, "ethereum", "recompensa", 0.01, 30.0, None, AHORA),
        Movimiento(
            2, "ethereum", "recompensa", 0.01, 25.0, None, AHORA - timedelta(400)
        ),
        Movimiento(3, "solana", "recompensa", 1, None, None, AHORA),
        Movimiento(4, "bitcoin", "compra", 0.01, 600.0, None, AHORA),
    ]

    assert panel.recompensas(lista, 2026) == pytest.approx(30.0)
    assert panel.recompensas(lista[2:], 2026) is None


def test_rachas_de_tres_dias_o_mas():
    from datetime import date

    def dias(coin_id, precios):
        return [(date(2026, 11, 1 + i), coin_id, p) for i, p in enumerate(precios)]

    cierres = [
        *dias("bitcoin", [100, 90, 95, 99, 104]),
        *dias("solana", [10, 11, 10.5]),
        *dias("ethereum", [50, 48, 47, 45]),
    ]

    salen = panel.rachas_criptos(cierres)

    assert set(salen) == {"bitcoin", "ethereum"}
    assert (salen["bitcoin"].sube, salen["bitcoin"].dias) == (True, 3)
    assert (salen["ethereum"].sube, salen["ethereum"].dias) == (False, 3)


def _con_avisos(avisos, precios):
    vigiladas = [
        panel.Vigilada(c, Watch(c, percent=5), precio, None)
        for c, precio in precios.items()
    ]
    return panel.Panel("eur", [], vigiladas, [], [], AHORA, avisos=avisos)


def test_ultimos_avisos_el_mas_nuevo_primero_y_lo_movido_desde_entonces():
    from crypto_tracker.avisos.avisados import Aviso

    avisos = {
        "bitcoin": Aviso(AHORA - timedelta(days=2), 60000.0, True),
        "solana": Aviso(AHORA - timedelta(hours=1), 200.0, False),
    }
    p = _con_avisos(avisos, {"bitcoin": 63000.0, "solana": 190.0, "ethereum": 3000.0})

    lista = panel.ultimos_avisos(p)

    # ethereum no ha avisado nunca: aquí no pinta nada.
    assert [u.coin_id for u in lista] == ["solana", "bitcoin"]
    assert lista[1].desde_entonces == pytest.approx(5.0)


def test_ultimos_avisos_sin_las_que_ya_no_vigilas_y_como_mucho_cinco():
    from crypto_tracker.avisos.avisados import Aviso

    ids = [f"cripto-{i}" for i in range(7)]
    avisos = {
        c: Aviso(AHORA - timedelta(hours=i), 1.0, True) for i, c in enumerate(ids)
    }
    avisos["dogecoin"] = Aviso(AHORA, 0.1, True)

    lista = panel.ultimos_avisos(_con_avisos(avisos, dict.fromkeys(ids, 1.0)))

    assert [u.coin_id for u in lista] == ids[:5]


def test_ultimos_avisos_sin_ninguno():
    assert panel.ultimos_avisos(_con_avisos({}, {"bitcoin": 1.0})) == []


def _trozos(*ids):
    from crypto_tracker.inversion.reparto import OTRAS, Trozo

    return [Trozo(c, 0, 0, None if c == OTRAS else i) for i, c in enumerate(ids)]


def test_capas_del_reparto_apiladas_hasta_el_cien():
    serie = [
        (AHORA - timedelta(hours=1), {"bitcoin": 50.0, "solana": 50.0}),
        (AHORA, {"bitcoin": 75.0, "solana": 25.0}),
    ]

    btc, sol = panel.capas(serie, _trozos("bitcoin", "solana"), 100)

    assert btc.abajo == [0, 0]
    assert btc.arriba == pytest.approx([50, 75])
    assert sol.arriba == pytest.approx([100, 100])
    assert (btc.antes, btc.ahora) == pytest.approx((50, 75))
    assert sol.color == 1


def test_capas_juntan_las_pequenas_en_otras():
    serie = [
        (AHORA - timedelta(hours=1), {"bitcoin": 80.0, "doge": 10.0, "pepe": 10.0}),
        (AHORA, {"bitcoin": 60.0, "doge": 30.0, "pepe": 10.0}),
    ]

    btc, otras = panel.capas(serie, _trozos("bitcoin", "otras"), 100)

    assert otras.coin_id == "otras"
    assert otras.color is None
    assert (otras.antes, otras.ahora) == pytest.approx((20, 40))


def test_sin_capas_con_una_sola_cripto_o_un_solo_punto():
    una = [(AHORA, {"bitcoin": 1.0}), (AHORA, {"bitcoin": 2.0})]
    assert panel.capas(una, _trozos("bitcoin"), 100) == []

    dos = [(AHORA, {"bitcoin": 1.0, "solana": 1.0})]
    assert panel.capas(dos, _trozos("bitcoin", "solana"), 100) == []


def test_colores_de_comparar_como_en_el_anillo_y_los_demas_libres():
    trozos = _trozos("solana", "bitcoin")  # solana el 0, bitcoin el 1

    colores = panel.colores_comparar(
        ["bitcoin", "ethereum", "solana", "dogecoin"], trozos
    )

    assert colores == {"bitcoin": 1, "ethereum": 2, "solana": 0, "dogecoin": 3}


def test_colores_de_comparar_se_acaban_en_gris():
    ids = [f"c{i}" for i in range(7)]

    assert panel.colores_comparar(ids, [])["c6"] is None


def test_trazo_en_tiempo_pone_cada_punto_en_su_hora():
    desde = AHORA - timedelta(hours=10)
    puntos = [(desde, 100.0), (desde + timedelta(hours=8), 110.0), (AHORA, 90.0)]

    d = panel.trazo_en_tiempo(puntos, desde, AHORA, 100, 50, (90, 110))

    assert d == "M0.0,25.0 L80.0,0.0 L100.0,50.0"


def _con_valor(*pares):
    """(cripto, valor, cambio en 24 h): precio 1 y la cantidad es el valor."""
    posiciones = [Posicion(c, v, None) for c, v, _ in pares]
    precios = {c: 1.0 for c, _, _ in pares}
    antes = {c: 1 / (1 + x / 100) for c, _, x in pares if x is not None}
    filas, _ = panel.filas_cartera(posiciones, precios, antes, {})
    return filas


def _area(p):
    return p.ancho * p.alto


def test_mosaico_cada_una_ocupa_lo_que_pesa():
    filas = _con_valor(("bitcoin", 600, 2.0), ("solana", 300, -4.0), ("eth", 100, 0))

    piezas = panel.mosaico(filas)

    assert [p.coin_id for p in piezas] == ["bitcoin", "solana", "eth"]
    assert [round(p.peso) for p in piezas] == [60, 30, 10]
    total = sum(_area(p) for p in piezas)
    assert total == pytest.approx(100 * 100)
    for p in piezas:
        assert _area(p) / total * 100 == pytest.approx(p.peso)
        # Todas dentro de la caja
        assert p.x >= -1e-9 and p.y >= -1e-9
        assert p.x + p.ancho <= 100 + 1e-9 and p.y + p.alto <= 100 + 1e-9
    assert piezas[1].cambio_24h == pytest.approx(-4.0)


def test_mosaico_sin_solaparse():
    filas = _con_valor(*[(f"c{i}", 10 + i * 7, None) for i in range(9)])

    piezas = panel.mosaico(filas)

    for i, a in enumerate(piezas):
        for b in piezas[i + 1 :]:
            fuera = (
                a.x + a.ancho <= b.x + 1e-9
                or b.x + b.ancho <= a.x + 1e-9
                or a.y + a.alto <= b.y + 1e-9
                or b.y + b.alto <= a.y + 1e-9
            )
            assert fuera, (a.coin_id, b.coin_id)


def test_mosaico_junta_las_pequenas_en_otras():
    pares = [(f"c{i}", 100 - i, 1.0) for i in range(panel.PIEZAS)]
    filas = _con_valor(*pares, ("x", 2, 10.0), ("y", 2, -10.0))

    piezas = panel.mosaico(filas)

    assert len(piezas) == panel.PIEZAS + 1
    otras = next(p for p in piezas if p.coin_id == "otras")
    assert otras.valor == pytest.approx(4)
    # Lo que valían ayer las dos juntas, contra lo de hoy
    ayer = 2 / 1.1 + 2 / 0.9
    assert otras.cambio_24h == pytest.approx((4 / ayer - 1) * 100)


def test_mosaico_con_una_sobrante_va_con_su_nombre_y_con_una_sola_no_sale():
    pares = [(f"c{i}", 100 - i, None) for i in range(panel.PIEZAS)]
    piezas = panel.mosaico(_con_valor(*pares, ("x", 2, None)))
    assert "x" in [p.coin_id for p in piezas]
    assert panel.mosaico(_con_valor(("bitcoin", 1, None))) == []


def test_la_escala_de_la_grafica_llega_a_lo_metido():
    assert panel.escala_grafica([100, 120], [110], None) == (100, 120)
    assert panel.escala_grafica([100, 120], [], 200) == (100, 200)
    assert panel.escala_grafica([100, 120], [90], 50) == (50, 120)


def test_stop_atr_como_el_de_atr():
    from datetime import date as fecha

    from crypto_tracker.indicadores import atr
    from crypto_tracker.indicadores.estocastico import Vela

    # Cada día de 98 a 102, y cierra en 100: se mueve 4 al día
    inicio = datetime(2026, 10, 1, 12, tzinfo=timezone.utc)
    serie = []
    for d in range(20):
        dia = inicio + timedelta(days=d)
        serie += [(dia, 98.0), (dia + timedelta(hours=1), 102.0)]
        serie.append((dia + timedelta(hours=2), 100.0))

    assert panel.stop_atr(serie) == 92.0
    velas = [Vela(fecha(2026, 10, d), 102, 98, 100) for d in range(1, 21)]
    assert atr.calcular(velas).stop(2.0) == 92.0
    assert panel.stop_atr(serie[:9]) is None


def test_raya_del_stop_atr():
    raya = panel.raya_atr(90.0, (80.0, 120.0))

    assert raya.atr and not raya.stop
    assert raya.zona == "dentro"
    assert raya.altura == 0.75
    assert panel.raya_atr(70.0, (80.0, 120.0)).zona == "abajo"
    assert panel.raya_atr(None, (80.0, 120.0)) is None


def _cierres(**cambios):
    """Cierres de 20 días: cada cripto repite su lista de cambios diarios."""
    from datetime import date as fecha

    salen = []
    for coin_id, lista in cambios.items():
        precio = 100.0
        for d in range(20):
            precio *= 1 + lista[d % len(lista)]
            salen.append((fecha(2026, 11, 1) + timedelta(days=d), coin_id, precio))
    return salen


def test_correlaciones_todas_contra_todas():
    base = [0.01, -0.02, 0.03, -0.01, 0.02]
    cierres = _cierres(
        bitcoin=base,
        ethereum=[2 * c for c in base],
        tether=[-c for c in base],
    )

    m = panel.correlaciones(cierres, ["bitcoin", "ethereum", "tether", "nada"])

    assert m.ids == ["bitcoin", "ethereum", "tether"]
    assert m.de("bitcoin", "ethereum") == pytest.approx(1)
    assert m.de("tether", "bitcoin") == pytest.approx(-1)


def test_correlaciones_con_menos_de_tres_no_salen():
    cierres = _cierres(bitcoin=[0.01, -0.02], ethereum=[0.02, -0.01])

    assert panel.correlaciones(cierres, ["bitcoin", "ethereum"]) is None


def _dias_histo(*cambios):
    from datetime import date as fecha

    return [
        panel.Dia(fecha(2026, 1, 1) + timedelta(days=i), 100.0, c)
        for i, c in enumerate(cambios)
    ]


def test_histograma_cuenta_los_dias_de_cada_punto():
    dias = _dias_histo(None, *([0.5] * 10), *([-1.5] * 6), *([2.2] * 4))

    h = panel.histograma(dias, 3.4)

    # De -2 (el -1,5) a +3 (el de hoy)
    assert h.desde == -2
    assert h.barras == [6, 0, 10, 0, 4, 0]
    assert h.dias == 20
    assert h.barra(3.4) == 5
    assert h.barra(-1.5) == 0
    # Las 10 de 0,5 y las 6 de 1,5 se mueven menos que hoy, y las 4 de 2,2 también
    assert h.menos_que_hoy == 100
    # Ordenados, el 10.º es 0,5 y el 11.º 1,5: la mediana queda en medio
    assert h.mediana == 1.0


def test_histograma_junta_lo_de_fuera_en_los_bordes():
    dias = _dias_histo(*([0.2] * 18), -25.0, 14.0)

    h = panel.histograma(dias, None)

    assert h.desde == -10
    assert len(h.barras) == 20
    assert h.barras[0] == 1 and h.barras[-1] == 1
    assert h.menos_que_hoy is None


def test_histograma_con_pocos_dias():
    assert panel.histograma(_dias_histo(*([1.0] * 19)), 1.0) is None


def _zigzag(dias: int) -> list[tuple[datetime, float]]:
    # Rebota entre 90 y 110 cada tres días, y hoy acaba en 100.
    inicio = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)
    precios = [90.0, 100.0, 110.0, 100.0]
    serie = [(inicio + timedelta(days=d), precios[d % 4]) for d in range(dias)]
    return serie + [(serie[-1][0] + timedelta(hours=1), 100.0)]


def test_niveles_del_detalle_como_soporte_y_pivotes():
    serie = _zigzag(40)
    hoy = serie[-1][0].astimezone().date()

    n = panel.niveles(serie, hoy)

    assert n.soporte == 90.0
    assert n.resistencia == 110.0
    # Ayer fue un solo precio: sin rango no hay pivote.
    assert n.pivote is None


def test_niveles_con_pivote_de_ayer():
    ayer = datetime(2026, 10, 9, 12, tzinfo=timezone.utc)
    serie = [(ayer, 90.0), (ayer + timedelta(hours=1), 120.0)]
    serie.append((ayer + timedelta(hours=2), 105.0))
    serie.append((ayer + timedelta(days=1), 100.0))

    n = panel.niveles(serie, ayer.astimezone().date() + timedelta(days=1))

    assert n == panel.Niveles(None, None, 105.0)
    assert panel.niveles([], date(2026, 10, 10)) is None
    assert panel.niveles(serie[:1], date(2026, 10, 10)) is None


def test_rayas_de_los_niveles_solo_las_de_dentro():
    n = panel.Niveles(soporte=90.0, resistencia=130.0, pivote=100.0)

    lista = panel.rayas_niveles(n, (80.0, 120.0))

    assert [(r.nivel, r.altura) for r in lista] == [("soporte", 0.75), ("pivote", 0.5)]
    assert not any(r.stop or r.atr for r in lista)
    assert panel.rayas_niveles(None, (80.0, 120.0)) == []


def _valores(*vs: float) -> list[tuple[datetime, float]]:
    return [(AHORA - timedelta(days=len(vs) - i), v) for i, v in enumerate(vs)]


def test_bajo_record_cuenta_desde_el_maximo_de_cada_momento():
    b = panel.bajo_record(_valores(100, 120, 90, 108, 130), 117.0, AHORA)

    assert [round(v, 1) for _, v in b.puntos] == [0, 0, -25.0, -10.0, 0, -10.0]
    assert b.peor == -25.0
    assert b.cuando_peor == AHORA - timedelta(days=3)
    assert b.ultimo_record == AHORA - timedelta(days=1)
    assert round(b.ahora, 1) == -10.0


def test_bajo_record_sin_bajar_de_verdad_no_sale():
    assert panel.bajo_record(_valores(100, 99, 101, 100), None, AHORA) is None
    assert panel.bajo_record(_valores(100), None, AHORA) is None
    assert panel.bajo_record([], None, AHORA) is None


def test_bajo_record_al_recortar_no_pierde_el_peor_momento():
    # 1.000 puntos con un solo hueco hondo en medio: a saltos se lo saltaría.
    vs = [100.0] * 1000
    vs[501] = 50.0
    b = panel.bajo_record(_valores(*vs), None, AHORA, n=20)

    assert len(b.puntos) <= 20
    assert min(v for _, v in b.puntos) == -50.0
    assert b.puntos[-1] == (AHORA - timedelta(days=1), 0.0)


def test_volumenes_por_trozos_de_tiempo():
    desde = AHORA - timedelta(hours=4)
    serie = [
        (desde, 100.0),
        (desde + timedelta(minutes=30), 300.0),
        (desde + timedelta(hours=2), 400.0),
        (AHORA, 800.0),
    ]

    v = panel.volumenes(serie, desde, AHORA, n=4)

    # Media de cada hora; la segunda no tiene nada y el último cae en la cuarta.
    assert v.barras == [0.25, 0.0, 0.5, 1.0]
    assert v.ahora == 800.0
    assert v.normal == 350.0
    assert round(v.veces, 2) == 2.29
    assert v.tope == 800.0
    assert round(v.veces_barra(0), 2) == 0.57


def test_volumenes_sin_bastante_no_salen():
    desde = AHORA - timedelta(hours=4)
    assert panel.volumenes([], desde, AHORA) is None
    # Dos datos, pero en el mismo trozo: no hay barras que comparar.
    junto = [(AHORA, 5.0), (AHORA - timedelta(minutes=1), 6.0)]
    assert panel.volumenes(junto, desde, AHORA, n=4) is None
    # Los ceros y lo de fuera del tramo no cuentan.
    fuera = [(desde - timedelta(hours=1), 5.0), (desde, 0.0), (AHORA, 6.0)]
    assert panel.volumenes(fuera, desde, AHORA, n=4) is None


def test_rsis_del_detalle_los_ultimos_dias_de_cada_una():
    hoy = date(2026, 11, 20)
    cierres = [
        (hoy - timedelta(days=40 - i), "bitcoin", 100.0 + (i % 3)) for i in range(41)
    ]
    cierres += [(hoy - timedelta(days=i), "solana", 50.0) for i in range(5, 0, -1)]

    salen = panel.rsis_detalle(cierres, n=10)

    assert list(salen) == ["bitcoin"]  # a solana le faltan días
    assert len(salen["bitcoin"]) == 10
    assert salen["bitcoin"][-1][0] == hoy
    assert all(0 <= v <= 100 for _, v in salen["bitcoin"])


def _de_mes(id, tipo, coste, año, mes, dia=15):
    cuando = datetime(año, mes, dia, 12, tzinfo=timezone.utc)
    return Movimiento(id, "bitcoin", tipo, 1, coste, None, cuando)


def test_metido_por_mes_con_los_huecos():
    lista = [
        _de_mes(1, "compra", 100, 2026, 8),
        _de_mes(2, "compra", 50, 2026, 8, 20),
        _de_mes(3, "venta", 30, 2026, 10),
        _de_mes(4, "recompensa", 999, 2026, 9),
        _de_mes(5, "compra", None, 2026, 9),
    ]

    meses = panel.metido_por_mes(lista, date(2026, 11, 20))

    assert [(m.mes.month, m.comprado, m.vendido) for m in meses] == [
        (8, 150, 0),
        (9, 0, 0),
        (10, 0, 30),
        (11, 0, 0),
    ]


def test_metido_por_mes_solo_el_ultimo_año():
    lista = [_de_mes(1, "compra", 100, 2024, 1), _de_mes(2, "compra", 7, 2026, 1)]

    meses = panel.metido_por_mes(lista, date(2026, 11, 20))

    assert len(meses) == 12
    assert meses[0].mes == date(2025, 12, 1)


def test_metido_por_mes_sin_nada_que_comparar():
    hoy = date(2026, 11, 20)
    assert panel.metido_por_mes([], hoy) == []
    assert panel.metido_por_mes([_de_mes(1, "compra", 5, 2026, 11)], hoy) == []
    assert panel.metido_por_mes([_de_mes(1, "compra", 5, 2024, 11)], hoy) == []


def _cada_hora(hasta, horas, valor):
    """valor(i) es lo que vale en la hora i, de la más vieja a la última."""
    return [(hasta - timedelta(hours=horas - i), valor(i)) for i in range(horas + 1)]


def test_el_tramo_anterior_sale_del_mismo_punto():
    # 48 h: las primeras 24 pasa de 100 a 124 y luego se queda en 200
    historia = _cada_hora(AHORA, 48, lambda i: 100.0 + i if i <= 24 else 200.0)
    serie = [(c, v) for c, v in historia if c >= AHORA - timedelta(hours=23)]

    antes = panel.tramo_anterior(historia, serie, 24)

    assert antes[0] == (AHORA - timedelta(hours=24), 200.0)
    assert antes[-1] == (AHORA, pytest.approx(248.0))


def test_sin_el_tramo_anterior_entero_no_sale():
    historia = _cada_hora(AHORA, 40, lambda i: 100.0)
    serie = historia[-24:]

    assert panel.tramo_anterior(historia, serie, 24) == []
    assert panel.tramo_anterior([], serie, 24) == []
    assert panel.tramo_anterior(historia, [], 24) == []


def _para_ahorrar():
    def mov(id, coin, tipo, cantidad, coste, antes):
        return Movimiento(id, coin, tipo, cantidad, coste, antes, AHORRO)

    return [
        mov(1, "bitcoin", "compra", 1.0, 1000.0, None),
        mov(2, "ethereum", "compra", 1.0, 900.0, None),
        mov(3, "bitcoin", "venta", 0.5, 1000.0, Posicion("bitcoin", 1.0, 1000.0)),
    ]


AHORRO = datetime(2026, 5, 1, tzinfo=timezone.utc)


def test_ahorrar_solo_con_ganancia_y_algo_en_perdidas():
    movs = _para_ahorrar()
    tienes = [Posicion("bitcoin", 0.5, 500.0), Posicion("ethereum", 1.0, 900.0)]
    precios = {"bitcoin": 2000.0, "ethereum": 600.0, "solana": 5.0}

    c = panel.ahorrar(movs, tienes, precios, 2026, "eur")

    assert [(v.coin_id, v.perdida, v.todo) for v in c.ventas] == [
        ("ethereum", 300.0, True)
    ]
    assert c.ahorro == pytest.approx(57)
    # Nada en pérdidas, sin ventas ese año o en dólares: no hay tarjeta.
    assert panel.ahorrar(movs, tienes, {"ethereum": 950.0}, 2026, "eur") is None
    assert panel.ahorrar(movs, tienes, precios, 2025, "eur") is None
    assert panel.ahorrar(movs, tienes, precios, 2026, "usd") is None


def test_el_boton_del_año_solo_con_mas_de_90_dias():
    dia = timedelta(days=1)

    assert not panel.hay_largo([], AHORRO)
    assert not panel.hay_largo([(AHORRO - 90 * dia, 1.0)], AHORRO)
    assert panel.hay_largo([(AHORRO - 120 * dia, 1.0)], AHORRO)


def test_en_el_año_no_hay_velas():
    serie = [(AHORRO + timedelta(hours=6 * i), 100.0 + i) for i in range(200)]

    assert panel.velas_detalle(serie, 90 * 24)
    assert panel.velas_detalle(serie, 365 * 24) == []


@pytest.mark.parametrize(
    "dia, si",
    [
        (date(2026, 12, 19), False),
        (date(2026, 12, 20), True),
        (date(2026, 12, 31), True),
        (date(2027, 1, 6), True),
        (date(2027, 1, 7), False),
        (date(2026, 7, 1), False),
    ],
)
def test_nieva_de_navidad_a_reyes(dia, si):
    assert panel.nieva(dia) is si


@pytest.mark.parametrize(
    "cambio, tinte",
    [
        (None, None),
        (0.2, None),
        (-0.29, None),
        (0.3, ("sube", 5)),
        (-3.0, ("baja", 50)),
        (6.0, ("sube", 100)),
        (-15.0, ("baja", 100)),
    ],
)
def test_el_tinte_del_dia_va_con_lo_que_se_mueve(cambio, tinte):
    assert panel.tinte_dia(cambio) == tinte


@pytest.mark.parametrize(
    "dia, si",
    [
        (date(2026, 12, 30), False),
        (date(2026, 12, 31), True),
        (date(2027, 1, 1), True),
        (date(2027, 1, 2), False),
    ],
)
def test_fuegos_en_nochevieja_y_año_nuevo(dia, si):
    assert panel.hay_fuegos(dia) is si


@pytest.mark.parametrize(
    "objetivo, sube, extra, si",
    [
        (102.0, True, {}, True),
        (98.0, False, {}, True),
        (103.0, True, {}, False),
        (90.0, True, {}, True),  # ya ha pasado de largo
        (101.0, True, {"dormida": True}, False),
        (101.0, True, {"pausada": True}, False),
    ],
)
def test_alerta_a_punto(objetivo, sube, extra, si):
    assert panel.Alerta(1, "bitcoin", objetivo, sube, 100.0, **extra).a_punto is si


def test_alerta_sin_precio_no_esta_a_punto():
    assert panel.Alerta(1, "bitcoin", 100.0, True, None).a_punto is False


@pytest.mark.parametrize(
    "hoy, entonces",
    [
        (date(2026, 12, 22), date(2025, 12, 22)),
        (date(2028, 2, 29), date(2027, 2, 28)),
        (date(2027, 1, 1), date(2026, 1, 1)),
    ],
)
def test_hace_un_año(hoy, entonces):
    assert panel.hace_un_año(hoy) == entonces


def test_el_dia_mas_cerca_de_hace_un_año():
    hoy = date(2026, 12, 22)
    cierres = [
        (date(2025, 12, 20), "bitcoin", 90000.0),
        (date(2025, 12, 24), "bitcoin", 95000.0),
        (date(2025, 12, 24), "solana", 120.0),
        # Fuera del margen: aunque sea el único con solana, no vale.
        (date(2025, 12, 28), "solana", 130.0),
        (date(2026, 12, 21), "bitcoin", 60000.0),
    ]

    # El 20 y el 24 están a dos días: con empate, el de antes.
    assert panel.dia_de_hace_un_año(cierres, hoy) == (
        date(2025, 12, 20),
        {"bitcoin": 90000.0},
    )
    assert panel.dia_de_hace_un_año(cierres[1:], hoy) == (
        date(2025, 12, 24),
        {"bitcoin": 95000.0, "solana": 120.0},
    )
    assert panel.dia_de_hace_un_año(cierres[3:], hoy) is None


def _serie_meneo(mecha, dias=30):
    # Tres precios al día alrededor de 100: lo que se mueve es la mecha.
    inicio = datetime(2026, 11, 1, 12, tzinfo=timezone.utc)
    serie = []
    for d in range(dias):
        dia = inicio + timedelta(days=d)
        serie += [
            (dia - timedelta(hours=4), 100 - mecha),
            (dia, 100 + mecha),
            (dia + timedelta(hours=4), 100.0),
        ]
    return serie


def test_meneos_de_la_que_mas_se_mueve_a_la_que_menos():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 10.0), Posicion("solana", 30.0)],
        {"bitcoin": 100.0, "solana": 100.0},
        {},
        {},
    )

    m = panel.meneos({"bitcoin": _serie_meneo(2), "solana": _serie_meneo(5)}, filas)

    # Cada día va de 100 - mecha a 100 + mecha: el doble de la mecha.
    assert [x.coin_id for x in m] == ["solana", "bitcoin"]
    assert m[0].pct == pytest.approx(10)
    assert m[0].dinero == pytest.approx(300)
    assert m[1].pct == pytest.approx(4)
    assert m[1].cambio == pytest.approx(0)


def test_sin_dias_bastantes_no_sale_en_meneos():
    filas, _ = panel.filas_cartera(
        [Posicion("bitcoin", 1.0), Posicion("pepe", 10.0)],
        {"bitcoin": 100.0, "pepe": 1.0},
        {},
        {},
    )

    m = panel.meneos({"bitcoin": _serie_meneo(1), "pepe": _serie_meneo(1, 5)}, filas)

    assert [x.coin_id for x in m] == ["bitcoin"]


def _compras_podio(*costes):
    # Una de cada a 100 hoy; lo que costó decide cómo va.
    from crypto_tracker.inversion import pelotazo

    movs = [
        Movimiento(i, "bitcoin", "compra", 1.0, c, None, AHORA - timedelta(days=i))
        for i, c in enumerate(costes, 1)
    ]
    return pelotazo.jugadas(movs, {"bitcoin": 100.0})


def test_podio_tres_arriba_y_tres_abajo():
    p = panel.podio(_compras_podio(50, 200, 80, 100, 25, 125, 400))

    assert [j.compra.coste for j in p.mejores] == [25, 50, 80]
    # De la peor a la menos mala.
    assert [j.compra.coste for j in p.peores] == [400, 200, 125]


def test_podio_con_pocas_no_repite_ninguna():
    p = panel.podio(_compras_podio(50, 200, 80))

    assert [j.compra.coste for j in p.mejores] == [50, 80]
    assert [j.compra.coste for j in p.peores] == [200]
    assert panel.podio(_compras_podio(50)) is None


def test_gratis_como_el_comando_y_la_que_antes_sale_primero():
    posiciones = [
        Posicion("bitcoin", 0.1, 5000.0),
        Posicion("solana", 10.0, 3000.0),
        Posicion("pepe", 1000.0),
    ]
    precios = {"bitcoin": 60000.0, "solana": 150.0, "pepe": 0.01}

    lista = panel.gratis(posiciones, [], precios)

    # De pepe no sé lo que metí, así que no sale.
    assert [g.coin_id for g in lista] == ["bitcoin", "solana"]
    assert lista[0].parte == pytest.approx(5000 / 6000 * 100)
    assert not lista[1].llega


def test_gratis_cuenta_lo_que_ya_sacaste_vendiendo():
    antes = Posicion("bitcoin", 0.2, 10000.0)
    venta = Movimiento(1, "bitcoin", "venta", 0.1, 8000.0, antes, AHORA)

    (g,) = panel.gratis(
        [Posicion("bitcoin", 0.1, 5000.0)], [venta], {"bitcoin": 60000.0}
    )

    # Metió 10.000 y sacó 8.000: le quedan 2.000 por recuperar, no los 5.000.
    assert g.metido == pytest.approx(2000)


def _fantasma(**cambios):
    from crypto_tracker.inversion import fantasma

    f = fantasma.nueva(1000.0, AHORA, 50000.0)
    f = fantasma.comprar(f, "solana", 400.0, 100.0)
    f = fantasma.comprar(f, "bitcoin", 300.0, 50000.0)
    return replace(f, **cambios)


def test_fantasma_con_los_precios_guardados():
    p = panel.fantasma(_fantasma(), {"solana": 150.0, "bitcoin": 60000.0})

    # Solana 4 a 150 = 600, bitcoin 0,006 a 60.000 = 360, y 300 sin invertir.
    assert p.valor == pytest.approx(1260)
    assert p.cambio == pytest.approx(26)
    assert [h.coin_id for h in p.huecos] == ["solana", "bitcoin"]
    assert p.en_bitcoin == pytest.approx(1200)
    assert p.contra_bitcoin == "gana"


def test_fantasma_sin_un_precio_no_da_total():
    p = panel.fantasma(_fantasma(), {"bitcoin": 60000.0})

    assert p.valor is None
    assert p.huecos[-1].vale is None
    assert p.contra_bitcoin is None
    assert panel.fantasma(None, {}) is None


def test_medias_del_detalle_en_los_puntos_de_la_linea():
    ahora = datetime.now(timezone.utc)
    hoy = ahora.astimezone().date()
    # Quieta en 100 y hoy a 170: la de 7 días sube 10.
    cierres = [(hoy - timedelta(days=i), "bitcoin", 100.0) for i in range(12, 0, -1)]
    cierres.append((hoy, "bitcoin", 170.0))
    serie = [(ahora - timedelta(hours=h), 100.0) for h in range(48, -1, -1)]

    salen = panel.medias_detalle(cierres, {"bitcoin": serie, "solana": serie}, ahora)

    # Con 13 días no hay media de 30, y de solana no hay cierres.
    assert list(salen) == ["bitcoin"]
    [corta] = salen["bitcoin"]
    assert corta.dias == 7
    assert len(corta.puntos) == len(serie)
    assert corta.puntos[0] == pytest.approx(100)
    assert corta.ahora == pytest.approx(110)


def test_calmas_solo_las_muy_quietas():
    hoy = date(2026, 12, 1)
    cierres = []
    for i in range(60, -1, -1):
        dia = hoy - timedelta(days=i)
        # Bitcoin deja de moverse la última semana; ethereum sigue igual.
        meneo = 5 * (i % 2)
        cierres.append((dia, "bitcoin", 100.0 + (meneo if i > 7 else 0)))
        cierres.append((dia, "ethereum", 100.0 + meneo))

    salen = panel.calmas(cierres)

    assert list(salen) == ["bitcoin"]
    assert salen["bitcoin"].rango == 0
    assert panel.calmas(cierres[-40:]) == {}  # veinte días no bastan


def test_filtros_de_lo_que_vigilas():
    cambios = {"bitcoin": 2.0, "ethereum": -1.0, "solana": None, "cardano": 0.5}
    lista = [
        panel.Vigilada(c, Watch(c, percent=5), 100.0, cambio)
        for c, cambio in cambios.items()
    ]

    f = panel.filtros_vigiladas(lista, {"bitcoin", "dogecoin"})

    assert f["todas"] == set(cambios)
    assert f["suben"] == {"bitcoin", "cardano"}
    assert f["bajan"] == {"ethereum"}
    assert f["faltan"] == {"ethereum", "solana", "cardano"}
    # Teniéndolas todas o ninguna, ese botón sobra; y con tres, todos.
    assert "faltan" not in panel.filtros_vigiladas(lista, set(cambios))
    assert "faltan" not in panel.filtros_vigiladas(lista, set())
    assert panel.filtros_vigiladas(lista[:3], set()) == {}


def test_filtros_de_las_alertas():
    def alerta(n, sube, **mas):
        return panel.Alerta(n, "bitcoin", 100.0, sube, 90.0, **mas)

    lista = [alerta(1, True), alerta(2, True), alerta(3, False)]
    paradas = [alerta(4, True, pausada=True), alerta(5, False, dormida=True)]

    assert panel.filtros_alertas(lista + paradas) == {
        "todas": {1, 2, 3, 4, 5},
        "alza": {1, 2},
        "baja": {3},
        "paradas": {4, 5},
    }
    # Con tres, o si todas son iguales, los botones sobran.
    assert panel.filtros_alertas(lista) == {}
    assert panel.filtros_alertas([alerta(n, True) for n in range(6)]) == {}


def test_semana_necesita_cuatro_de_cada_dia():
    hoy = date(2026, 12, 1)
    # Los lunes sube un 10 % y los martes lo pierde.
    dias = []
    for i in range(36, -1, -1):
        dia = hoy - timedelta(days=i)
        dias.append((dia, 110.0 if dia.weekday() == 0 else 100.0))

    s = panel.semana("bitcoin", dias, hoy)

    assert s.semana.mejor.nombre == "Lunes"
    assert s.semana.mejor.media == pytest.approx(10)
    assert s.semana.peor.nombre == "Martes"
    # Sábados y domingos no se mueve nada.
    assert s.finde.cuanto == "menos"
    assert s.finde.mueve_finde == 0
    assert panel.semana("bitcoin", dias[-28:], hoy) is None


def test_la_semana_no_cuenta_hoy():
    hoy = date(2026, 12, 1)
    dias = [(hoy - timedelta(days=i), 100.0) for i in range(40, 0, -1)]

    s = panel.semana("bitcoin", [*dias, (hoy, 500.0)], hoy)

    assert s.semana.mejor.media == 0


def test_salirse_con_un_mes_guardado():
    inicio = date(2026, 10, 1)
    # Un 0,1 % cada día y un 5 % el día 10.
    dias, p = [], 100.0
    for i in range(40):
        p *= 1.05 if i == 10 else 1.001
        dias.append((inicio + timedelta(days=i), p))

    s = panel.salirse("bitcoin", dias)

    assert s.desde == inicio
    assert s.dias.mejores[0].dia == inicio + timedelta(days=10)
    assert s.dias.sin_mejores < s.dias.total
    assert panel.salirse("bitcoin", dias[:20]) is None


def test_cuenta_atras_solo_en_nochevieja():
    tarde = datetime(2026, 12, 31, 18, 30).astimezone()

    hasta = panel.cuenta_atras(tarde)

    assert hasta == datetime(2027, 1, 1).astimezone()
    assert hasta - tarde == timedelta(hours=5, minutes=30)
    assert panel.cuenta_atras(datetime(2026, 12, 30, 23, 59).astimezone()) is None
    assert panel.cuenta_atras(datetime(2027, 1, 1, 0, 5).astimezone()) is None


def test_vendido_compara_lo_cobrado_con_hoy():
    lista = [
        _venta(0.05, 3000, Posicion("bitcoin", 0.1, 5000.0)),
        _venta(5, 400, Posicion("solana", 10, 1000.0), "solana"),
        _venta(1, None, Posicion("ethereum", 2, 4000.0), "ethereum"),
        _movido(4, 10, 600),
    ]

    v = panel.vendido(lista, {"bitcoin": 80000.0, "solana": 60.0, "ethereum": 3000.0})

    # Bitcoin hoy daría 4.000 por lo que te pagaron 3.000; solana, 300 por 400.
    assert [x.coin_id for x in v.vendidas] == ["bitcoin", "solana"]
    assert v.total == pytest.approx(900)
    assert v.sin_datos == 1


def test_sin_ventas_con_precio_no_hay_vendido():
    assert panel.vendido([_movido(1, 10, 600)], {"bitcoin": 80000.0}) is None
    venta = _venta(0.05, 3000, Posicion("bitcoin", 0.1, 5000.0))
    assert panel.vendido([venta], {}) is None


def test_rango_del_dia_dice_donde_esta_el_precio():
    r = panel.rango_dia([100.0, 120.0, 90.0, 110.0], 105.0)

    assert (r.minimo, r.maximo) == (90.0, 120.0)
    assert r.donde == pytest.approx(0.5)


def test_rango_del_dia_cuenta_el_precio_de_ahora():
    # Si acaba de romper el máximo, está arriba del todo.
    r = panel.rango_dia([100.0, 110.0], 130.0)

    assert r.maximo == 130.0
    assert r.donde == 1.0


def test_sin_rango_del_dia_si_no_hay_con_que():
    assert panel.rango_dia([100.0], 100.0) is None
    assert panel.rango_dia([100.0, 110.0], None) is None
    assert panel.rango_dia([100.0, 100.0], 100.0) is None


def _serie_td(precios):
    t0 = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)
    return [(t0 + timedelta(days=i), p) for i, p in enumerate(precios)]


def test_la_cuenta_td_solo_sale_cerca_del_nueve():
    cerca = [100.0] * 9 + [100.0 - i for i in range(1, 8)]
    lejos = [100.0] * 9 + [100.0 - i for i in range(1, 6)]

    salen = panel.tds({"bitcoin": _serie_td(cerca), "solana": _serie_td(lejos)})

    assert list(salen) == ["bitcoin"]
    assert (salen["bitcoin"].cuenta, salen["bitcoin"].lado) == (7, "baja")


def test_lo_lejos_que_esta_del_maximo():
    t0 = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)
    serie = [
        (t0 + timedelta(days=i), p) for i, p in enumerate([100.0, 120.0, 90.0] * 4)
    ]

    m = panel.maximo(serie, 108.0)

    assert (m.precio, m.cuando, m.dias) == (120.0, t0 + timedelta(days=10), 11)
    assert m.lejos == pytest.approx(10.0)
    assert not m.en_el


def test_si_rompe_el_maximo_esta_en_el():
    t0 = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)
    serie = [(t0 + timedelta(days=i), 100.0 + i) for i in range(10)]

    m = panel.maximo(serie, 115.0)

    assert (m.precio, m.lejos) == (115.0, 0.0)
    assert m.en_el


def test_sin_una_semana_no_hay_maximo():
    t0 = datetime(2026, 9, 1, 12, tzinfo=timezone.utc)
    serie = [(t0 + timedelta(days=i), 100.0) for i in range(5)]

    assert panel.maximo(serie, 100.0) is None
    assert panel.maximo([], 100.0) is None


def test_pico_de_volumen_desde_el_doble():
    ahora = datetime(2026, 9, 20, 12, tzinfo=timezone.utc)
    serie = [(ahora - timedelta(days=d), 100.0) for d in range(14, 0, -1)]

    assert panel.pico_volumen(serie + [(ahora, 190.0)], ahora) is None
    p = panel.pico_volumen(serie + [(ahora, 250.0)], ahora)
    assert (p.actual, p.normal, p.veces) == (250.0, 100.0, 2.5)


def test_sin_una_semana_de_volumen_no_hay_pico():
    ahora = datetime(2026, 9, 20, 12, tzinfo=timezone.utc)
    serie = [(ahora - timedelta(days=d), 100.0) for d in range(3, 0, -1)]

    assert panel.pico_volumen(serie + [(ahora, 900.0)], ahora) is None
    assert panel.pico_volumen([], ahora) is None


def test_el_cruce_del_macd_solo_si_es_reciente():
    hoy = date(2026, 9, 30)

    def de(coin_id, precios):
        n = len(precios)
        return [
            (hoy - timedelta(days=n - 1 - i), coin_id, p) for i, p in enumerate(precios)
        ]

    subida = [100.0 * 1.02**i for i in range(50)]
    # Bitcoin sube y hoy cae un 15 %: cruza hoy. Ethereum cayó hace seis días y
    # se quedó ahí. Solana sigue subiendo.
    cierres = de("bitcoin", subida + [subida[-1] * 0.85])
    cierres += de("ethereum", subida[:44] + [subida[43] * 0.8] * 7)
    cierres += de("solana", subida + [subida[-1] * 1.02])

    salen = panel.macds(cierres)

    assert list(salen) == ["bitcoin"]
    assert salen["bitcoin"].cruce_hace == 0
    assert not salen["bitcoin"].arriba


def test_las_divergencias_solo_las_que_no_cuadran():
    # La de los tests de /divergencia: sube con fuerza hasta 140, cae y vuelve a
    # subir a trompicones hasta 141, con menos RSI.
    techo = [100.0]
    for a, b, n in [(100, 102, 8), (102, 98, 8), (98, 140, 10), (140, 120, 6)]:
        techo += [a + (b - a) * (i + 1) / n for i in range(n)]
    techo += [126, 123, 130, 126, 134, 130, 138, 134, 141, 138]
    hoy = date(2026, 12, 13)

    def de(coin_id, precios):
        n = len(precios)
        return [
            (hoy - timedelta(days=n - 1 - i), coin_id, p) for i, p in enumerate(precios)
        ]

    cierres = de("bitcoin", techo) + de(
        "solana", [100.0 + i for i in range(len(techo))]
    )

    salen = panel.divergencias(cierres)

    assert list(salen) == ["bitcoin"]
    assert salen["bitcoin"].par.maximos


def test_la_vela_de_ayer_si_tiene_patron():
    dia = datetime(2026, 12, 1).astimezone()
    bajando = [(140, 141, 129, 130), (130, 131, 119, 120), (120, 121, 109, 110)]
    bajando += [(110, 111, 99, 100)]

    def serie(velas):
        # Cuatro precios por día: apertura, alto, bajo y cierre, en ese orden.
        puntos = []
        for i, (a, alto, bajo, c) in enumerate(velas):
            inicio = dia + timedelta(days=i)
            for h, p in zip((0, 6, 12, 23), (a, alto, bajo, c), strict=True):
                puntos.append((inicio + timedelta(hours=h), float(p)))
        return puntos

    martillo = (100, 103.5, 90, 103)
    hoy = (dia + timedelta(days=5)).date()
    series = {
        "bitcoin": serie([*bajando, martillo, (103, 104, 102, 103.5)]),
        "solana": serie([*bajando, (100, 101, 89, 90), (90, 91, 79, 80)]),
    }

    salen = panel.velas_ayer(series, hoy)

    assert list(salen) == ["bitcoin"]
    assert salen["bitcoin"].clave == "martillo"


def test_mosaico_con_lo_que_ganas():
    def fila(coin_id, valor, invertido):
        return panel.Fila(coin_id, 1, valor, valor, invertido, 1.0, 0)

    filas = [fila("bitcoin", 600, 400), fila("solana", 300, None)]
    filas += [fila(f"c{i}", 10, 8) for i in range(panel.PIEZAS)]

    piezas = {p.coin_id: p.gana for p in panel.mosaico(filas)}

    assert piezas["bitcoin"] == pytest.approx(50)
    assert piezas["solana"] is None
    # Dos de 10 que costaron 8 cada una.
    assert piezas["otras"] == pytest.approx(25)


def test_huecos_junta_lo_que_tienes_y_lo_que_quieres():
    from crypto_tracker.inversion.ideal import Ideal

    precios = {"bitcoin": 60000.0, "cardano": 1.0, "solana": 150.0}
    filas, _ = panel.filas_cartera(
        [Posicion("cardano", 100, None), Posicion("bitcoin", 0.1, None)],
        precios,
        {},
        {},
    )
    suyo = Ideal({"solana": 30.0, "bitcoin": 60.0, "ethereum": 10.0})

    lista = panel.huecos(filas, suyo, [], precios)

    assert [(h.coin_id, h.valor, h.objetivo, h.precio) for h in lista] == [
        ("bitcoin", 6000.0, 60.0, 60000.0),
        ("solana", 0.0, 30.0, 150.0),
        ("ethereum", 0.0, 10.0, None),
        ("cardano", 100.0, 0.0, 1.0),
    ]
    assert panel.huecos(filas, None, [], precios) == []
    assert panel.huecos(filas, suyo, ["bitcoin"], precios) == []


def _mov(n, coin_id="bitcoin", tipo="compra", coste=100.0):
    dia = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=n)
    return Movimiento(n, coin_id, tipo, 1.0, coste, None, dia)


def test_hitos_cada_movimiento_sale_una_vez():
    lista = [
        _mov(1),
        _mov(2, "solana", coste=900.0),
        _mov(3, "ethereum", coste=None),
        _mov(4),
        _mov(5, tipo="venta"),
        _mov(6, tipo="venta"),
    ]

    # La de solana es la más grande y también cuando entró: sale solo como grande.
    assert [(h.que, h.coin_id) for h in panel.hitos(lista, {"bitcoin": 150}, None)] == [
        ("primera", "bitcoin"),
        ("grande", "solana"),
        ("nueva", "ethereum"),
        ("venta", "bitcoin"),
    ]
    primera, _, _, venta = panel.hitos(lista, {"bitcoin": 150}, None)
    assert primera.cambio == pytest.approx(50)
    assert venta.cambio is None


def test_hitos_si_no_caben_se_caen_las_nuevas():
    lista = [_mov(n, f"moneda-{n}") for n in range(1, 31)]
    mejor = Record(9.0, lista[3].cuando, 8.0, lista[0].cuando)

    hitos = panel.hitos(lista, {}, mejor)

    assert len(hitos) == panel.HITOS
    assert [h.numero for h in hitos if h.que == "numero"] == [10, 25]
    # Todas costaron lo mismo: la más grande es la primera, y no se repite.
    assert {h.que for h in hitos} == {"primera", "record", "numero", "nueva"}
    assert [h.cuando for h in hitos] == sorted(h.cuando for h in hitos)


def test_sin_historia_con_dos_cosas_o_sin_compras():
    mejor = Record(9.0, _mov(1).cuando, 8.0, _mov(1).cuando)

    assert panel.hitos([_mov(1)], {}, mejor) == []
    assert panel.hitos([], {}, mejor) == []


def _mov_cantidad(id_, hace, cantidad, tenia, tipo="compra"):
    antes = Posicion("bitcoin", tenia, None) if tenia else None
    cuando = AHORA - timedelta(days=hace)
    return Movimiento(id_, "bitcoin", tipo, cantidad, 100, antes, cuando)


def test_lo_juntado_va_a_saltos():
    filas, _ = panel.filas_cartera([Posicion("bitcoin", 3)], {"bitcoin": 10.0}, {}, {})
    movs = [
        _mov_cantidad(3, 10, 2, 2),
        _mov_cantidad(1, 90, 3, 0),
        _mov_cantidad(2, 50, 1, 3, "venta"),
        _mov_cantidad(4, 5, 1, 4, "traspaso"),
    ]

    [j] = panel.juntado(filas, movs, AHORA)

    assert [q for _, q in j.pasos] == [0, 3, 2, 4, 3, 3]
    assert (j.hace_un_mes, j.ahora) == (2, 3)


def test_lo_juntado_cuenta_lo_que_ya_tenias():
    filas, _ = panel.filas_cartera([Posicion("bitcoin", 8)], {"bitcoin": 10.0}, {}, {})

    [j] = panel.juntado(
        filas, [_mov_cantidad(1, 9, 1, 5), _mov_cantidad(2, 3, 2, 6)], AHORA
    )

    assert j.pasos[0][1] == 5 and j.hace_un_mes == 5


def test_con_un_solo_movimiento_no_hay_nada_juntado():
    filas, _ = panel.filas_cartera([Posicion("bitcoin", 1)], {"bitcoin": 10.0}, {}, {})

    assert panel.juntado(filas, [_mov_cantidad(1, 9, 1, 0)], AHORA) == []
