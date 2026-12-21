"""Tests de la base de datos, sobre un fichero temporal."""

from datetime import date, datetime, timedelta, timezone

import pytest

from crypto_tracker.avisos.puntuales import Saltada
from crypto_tracker.nucleo import database
from crypto_tracker.nucleo.config import Posicion


@pytest.fixture
def db(tmp_path):
    ruta = str(tmp_path / "test.db")
    database.init_db(ruta)
    return ruta


def test_init_crea_la_carpeta(tmp_path):
    ruta = str(tmp_path / "sub" / "otra" / "test.db")
    database.init_db(ruta)

    assert (tmp_path / "sub" / "otra" / "test.db").exists()


def test_init_se_puede_llamar_dos_veces(db):
    database.init_db(db)


def test_guardar_y_leer_ultimo_precio(db):
    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    assert database.get_last_price(db, "bitcoin") == 63000.0


def test_ultimo_precio_sin_datos(db):
    assert database.get_last_price(db, "bitcoin") is None


def test_guardar_varios(db):
    filas = database.save_prices(db, {"bitcoin": 63000.0, "ethereum": 3200.0}, "eur")

    assert filas == 2


def test_guardar_vacio_no_hace_nada(db):
    assert database.save_prices(db, {}, "eur") == 0


def test_historico_ordenado_del_mas_nuevo_al_mas_viejo(db):
    database.save_prices(db, {"bitcoin": 61000.0}, "eur")
    database.save_prices(db, {"bitcoin": 62000.0}, "eur")
    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    filas = database.get_history(db, "bitcoin")

    assert [f["price"] for f in filas] == [63000.0, 62000.0, 61000.0]


def test_historico_respeta_el_limite(db):
    for precio in range(60000, 60010):
        database.save_prices(db, {"bitcoin": float(precio)}, "eur")

    assert len(database.get_history(db, "bitcoin", limit=3)) == 3


def test_estado_va_y_vuelve(db):
    database.save_state(db, {"bitcoin": "alto", "ethereum": "63000.0"})

    assert database.load_state(db) == {"bitcoin": "alto", "ethereum": "63000.0"}


def test_estado_se_pisa(db):
    database.save_state(db, {"bitcoin": "alto"})
    database.save_state(db, {"bitcoin": "bajo"})

    assert database.load_state(db) == {"bitcoin": "bajo"}


def test_estado_vacio(db):
    assert database.load_state(db) == {}


def test_purga_respeta_lo_reciente(db):
    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    assert database.purge_old_prices(db, 90) == 0
    assert database.get_last_price(db, "bitcoin") == 63000.0


def test_purga_borra_lo_viejo(db):
    import sqlite3

    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO prices (coin_id, price, currency, created_at) VALUES (?,?,?,?)",
        ("bitcoin", 30000.0, "eur", "2020-01-01T00:00:00+00:00"),
    )
    conn.commit()
    conn.close()

    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    assert database.purge_old_prices(db, 90) == 1
    assert database.get_last_price(db, "bitcoin") == 63000.0


def test_purga_con_cero_no_borra(db):
    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    assert database.purge_old_prices(db, 0) == 0


def test_error_si_la_ruta_es_imposible():
    with pytest.raises(database.DatabaseError):
        database.init_db("/ruta/que/no/existe/y/no/se/puede/crear/x.db")


def _insertar_con_fecha(db, coin_id, precio, horas_atras):
    """Mete un precio fechado en el pasado, que save_prices siempre usa ahora."""
    import sqlite3
    from datetime import datetime, timedelta, timezone

    cuando = (datetime.now(timezone.utc) - timedelta(hours=horas_atras)).isoformat(
        timespec="seconds"
    )
    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO prices (coin_id, price, currency, created_at) VALUES (?,?,?,?)",
        (coin_id, precio, "eur", cuando),
    )
    conn.commit()
    conn.close()


def test_precio_de_hace_24h(db):
    _insertar_con_fecha(db, "bitcoin", 60000.0, 30)
    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    assert database.get_price_at(db, "bitcoin", 24) == 60000.0


def test_precio_de_hace_24h_coge_el_mas_cercano(db):
    _insertar_con_fecha(db, "bitcoin", 50000.0, 80)
    _insertar_con_fecha(db, "bitcoin", 60000.0, 26)
    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    assert database.get_price_at(db, "bitcoin", 24) == 60000.0


def test_precio_de_hace_24h_sin_historico(db):
    database.save_prices(db, {"bitcoin": 63000.0}, "eur")

    # solo hay un precio de ahora mismo, nada de hace 24h
    assert database.get_price_at(db, "bitcoin", 24) is None


def test_precio_de_hace_24h_de_otra_cripto(db):
    _insertar_con_fecha(db, "ethereum", 3000.0, 30)

    assert database.get_price_at(db, "bitcoin", 24) is None


def test_precio_de_hace_24h_ignora_lo_demasiado_viejo(db):
    # el bot estuvo parado una semana: eso no es "variacion en 24h"
    _insertar_con_fecha(db, "bitcoin", 40000.0, 24 * 7)

    assert database.get_price_at(db, "bitcoin", 24) is None


def test_precio_de_hace_24h_acepta_dentro_del_margen(db):
    _insertar_con_fecha(db, "bitcoin", 60000.0, 34)

    assert database.get_price_at(db, "bitcoin", 24) == 60000.0


# --- silencio ---


def test_sin_silencio_de_entrada(db):
    assert database.silenciado_hasta(db) is None


def test_silenciar_y_leerlo(db):
    from datetime import datetime, timedelta, timezone

    hasta = datetime.now(timezone.utc) + timedelta(hours=2)
    database.silenciar_hasta(db, hasta)

    guardado = database.silenciado_hasta(db)

    assert guardado is not None
    assert abs((guardado - hasta).total_seconds()) < 2


def test_silencio_con_salvo(db):
    from datetime import datetime, timedelta, timezone

    hasta = datetime.now(timezone.utc) + timedelta(days=7)
    database.silenciar_hasta(db, hasta, salvo=12.5)
    assert database.silencio_salvo(db) == 12.5

    # Un /mute nuevo sin salvo lo quita, y /unmute también.
    database.silenciar_hasta(db, hasta)
    assert database.silencio_salvo(db) is None
    database.silenciar_hasta(db, hasta, salvo=10)
    database.silenciar_hasta(db, None)
    assert database.silencio_salvo(db) is None


def test_ultimo_salvo_por_cripto(db):
    from datetime import datetime, timezone

    cuando = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)
    assert database.ultimo_salvo(db, "bitcoin") is None

    database.guardar_salvo(db, "bitcoin", cuando)

    assert database.ultimo_salvo(db, "bitcoin") == cuando
    assert database.ultimo_salvo(db, "ethereum") is None


def test_el_silencio_caduca_solo(db):
    from datetime import datetime, timedelta, timezone

    database.silenciar_hasta(db, datetime.now(timezone.utc) - timedelta(minutes=1))

    assert database.silenciado_hasta(db) is None


def test_quitar_el_silencio(db):
    from datetime import datetime, timedelta, timezone

    database.silenciar_hasta(db, datetime.now(timezone.utc) + timedelta(hours=2))
    database.silenciar_hasta(db, None)

    assert database.silenciado_hasta(db) is None


def test_callar_una_cripto(db):
    from datetime import datetime, timedelta, timezone

    ahora = datetime.now(timezone.utc)
    database.callar_cripto(db, "bitcoin", ahora + timedelta(hours=2))
    database.callar_cripto(db, "solana", ahora - timedelta(minutes=1))  # ya paso

    assert set(database.criptos_calladas(db)) == {"bitcoin"}
    assert database.silenciado_hasta(db) is None  # las demas siguen avisando

    database.callar_cripto(db, "bitcoin", None)
    assert database.criptos_calladas(db) == {}


def test_hora_del_resumen(db):
    from datetime import time

    assert database.hora_resumen(db) == (False, None)  # manda la del .env

    database.guardar_hora_resumen(db, time(8, 30))
    assert database.hora_resumen(db) == (True, time(8, 30))

    database.guardar_hora_resumen(db, None)
    assert database.hora_resumen(db) == (True, None)  # sin resumen, aunque el .env diga


def test_descallar_todas(db):
    from datetime import datetime, timedelta, timezone

    hasta = datetime.now(timezone.utc) + timedelta(hours=2)
    database.callar_cripto(db, "bitcoin", hasta)
    database.callar_cripto(db, "solana", hasta)
    database.silenciar_hasta(db, hasta)

    assert database.descallar_todas(db) == 2
    assert database.criptos_calladas(db) == {}
    assert database.silenciado_hasta(db) is not None  # ese va aparte


def test_silenciar_pisa_lo_anterior(db):
    from datetime import datetime, timedelta, timezone

    ahora = datetime.now(timezone.utc)
    database.silenciar_hasta(db, ahora + timedelta(hours=5))
    database.silenciar_hasta(db, ahora + timedelta(hours=1))

    guardado = database.silenciado_hasta(db)

    assert (guardado - ahora).total_seconds() < 3700


def test_un_silencio_ilegible_no_revienta(db):
    import sqlite3

    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO ajustes (clave, valor) VALUES (?, ?)",
        (database.SILENCIO, "esto no es una fecha"),
    )
    conn.commit()
    conn.close()

    assert database.silenciado_hasta(db) is None


# --- ultimas horas ---


def test_precios_de_las_ultimas_horas(db):
    _insertar_con_fecha(db, "bitcoin", 50000.0, 30)  # fuera
    _insertar_con_fecha(db, "bitcoin", 60000.0, 20)
    _insertar_con_fecha(db, "bitcoin", 61000.0, 10)
    _insertar_con_fecha(db, "ethereum", 3000.0, 5)  # otra cripto

    # del mas viejo al mas nuevo, que es como se dibuja
    assert database.get_prices_since(db, "bitcoin", 24, "eur") == [60000.0, 61000.0]


def test_precios_de_las_ultimas_horas_solo_de_esa_moneda(db):
    _insertar_con_fecha(db, "bitcoin", 60000.0, 5)
    database.save_prices(db, {"bitcoin": 68000.0}, "usd")

    assert database.get_prices_since(db, "bitcoin", 24, "eur") == [60000.0]


# --- ultimo resumen ---


def test_sin_resumen_de_entrada(db):
    assert database.ultimo_resumen(db) is None


def test_guardar_el_ultimo_resumen(db):
    from datetime import date

    database.guardar_resumen(db, date(2026, 9, 28))
    database.guardar_resumen(db, date(2026, 9, 29))

    assert database.ultimo_resumen(db) == date(2026, 9, 29)


def test_el_resumen_no_pisa_el_silencio(db):
    from datetime import date, datetime, timedelta, timezone

    database.silenciar_hasta(db, datetime.now(timezone.utc) + timedelta(hours=1))
    database.guardar_resumen(db, date(2026, 9, 29))

    assert database.silenciado_hasta(db) is not None


# --- movimiento brusco ---


def test_precios_desde_una_fecha(db):
    from datetime import datetime, timedelta, timezone

    _insertar_con_fecha(db, "bitcoin", 60000.0, 2)
    _insertar_con_fecha(db, "bitcoin", 61000.0, 0.5)

    desde = datetime.now(timezone.utc) - timedelta(hours=1)

    assert database.get_prices_desde(db, "bitcoin", desde, "eur") == [61000.0]


def test_ultimo_brusco_por_cripto(db):
    from datetime import datetime, timezone

    cuando = datetime(2026, 9, 29, 12, 0, tzinfo=timezone.utc)
    database.guardar_brusco(db, "bitcoin", cuando)

    assert database.ultimo_brusco(db, "bitcoin") == cuando
    assert database.ultimo_brusco(db, "ethereum") is None


# --- alertas de /alerta ---


def test_puntual_va_y_vuelve(db):
    creada = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur")

    assert database.get_puntuales(db, "eur") == [creada]
    assert creada.sube is True


def test_puntual_guarda_cuando_se_puso(db):
    creada = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur")

    assert creada.creada is not None
    assert database.get_puntuales(db, "eur")[0].creada == creada.creada


def test_puntuales_en_orden_de_creacion(db):
    a = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur")
    b = database.crear_puntual(db, "ethereum", 2000.0, False, "eur")

    assert database.get_puntuales(db, "eur") == [a, b]


def test_puntuales_de_otra_moneda_no_cuentan(db):
    database.crear_puntual(db, "bitcoin", 70000.0, True, "usd")

    assert database.get_puntuales(db, "eur") == []


def test_borrar_puntual(db):
    a = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur")
    b = database.crear_puntual(db, "bitcoin", 55000.0, False, "eur")

    assert database.borrar_puntual(db, a.id) is True
    assert database.get_puntuales(db, "eur") == [b]


def test_borrar_puntual_que_no_existe(db):
    assert database.borrar_puntual(db, 99) is False


def test_mover_puntual(db):
    from dataclasses import replace

    a = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur", nota="vieja")
    caduca = datetime(2026, 12, 31, 20, 0, tzinfo=timezone.utc)
    movida = replace(a, objetivo=60000.0, sube=False, nota="nueva", caduca=caduca)

    database.mover_puntual(db, movida)

    assert database.get_puntuales(db, "eur") == [movida]


def test_quitar_y_recuperar_deja_las_alertas_igual(db):
    caduca = datetime(2030, 1, 1, tzinfo=timezone.utc)
    database.crear_puntual(db, "bitcoin", 70000.0, True, "eur", caduca, "vender")
    stop = database.crear_puntual(db, "solana", 100.0, False, "eur", repite=True)
    database.pausar_puntual(db, stop.id, True)
    database.guardar_stop(db, stop.id, -15.0)
    de_dolares = database.crear_puntual(db, "bitcoin", 80000.0, True, "usd")
    antes = database.get_puntuales(db, "eur")

    assert database.quitar_puntuales(db, [stop.id, 1, 99]) == [1, stop.id]
    assert database.get_puntuales(db, "eur") == []
    assert database.stops(db) == {}  # y esto limpia los huérfanos
    assert database.get_puntuales(db, "usd") == [de_dolares]

    assert database.recuperar_puntuales(db, 1) == [1, stop.id]
    assert database.get_puntuales(db, "eur") == antes
    assert database.stops(db) == {stop.id: -15.0}


def test_solo_se_recuperan_las_del_ultimo_quitar(db):
    una = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur")
    otra = database.crear_puntual(db, "solana", 100.0, False, "eur")
    database.quitar_puntuales(db, [una.id])
    database.quitar_puntuales(db, [otra.id])

    assert database.recuperar_puntuales(db, una.id) == []
    assert database.recuperar_puntuales(db, otra.id) == [otra.id]
    assert database.recuperar_puntuales(db, otra.id) == []  # dos toques al botón


def test_quitar_ninguna_no_olvida_las_de_antes(db):
    a = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur")
    database.quitar_puntuales(db, [a.id])

    assert database.quitar_puntuales(db, [99]) == []
    assert database.recuperar_puntuales(db, a.id) == [a.id]


def test_una_base_vieja_gana_la_tabla_al_arrancar(tmp_path):
    # como el prices.db de antes de las alertas: sin la tabla nueva
    import sqlite3

    ruta = str(tmp_path / "vieja.db")
    conn = sqlite3.connect(ruta)
    conn.execute("CREATE TABLE ajustes (clave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
    conn.execute("INSERT INTO ajustes VALUES ('ultimo_resumen', '2026-09-30')")
    conn.commit()
    conn.close()

    database.init_db(ruta)

    assert database.get_puntuales(ruta, "eur") == []
    assert str(database.ultimo_resumen(ruta)) == "2026-09-30"


# --- cambios de la watchlist ---


def test_cambios_van_y_vuelven(db):
    database.guardar_cambio(db, "solana", "solana:%5.0")
    database.guardar_cambio(db, "bitcoin", None)

    assert database.get_cambios(db) == {"solana": "solana:%5.0", "bitcoin": None}


def test_cambio_se_pisa(db):
    database.guardar_cambio(db, "solana", "solana:%5.0")
    database.guardar_cambio(db, "solana", "solana:10.0")

    assert database.get_cambios(db) == {"solana": "solana:10.0"}


def test_cambios_sin_nada(db):
    assert database.get_cambios(db) == {}


def test_de_cero_se_devuelve_una_vez(db):
    database.guardar_cambio(db, "solana", "solana:%5.0")
    database.guardar_cambio(db, "bitcoin", None)

    assert database.tomar_de_cero(db) == {"solana", "bitcoin"}
    assert database.tomar_de_cero(db) == set()


def test_volver_a_cambiar_vuelve_a_empezar_de_cero(db):
    database.guardar_cambio(db, "solana", "solana:%5.0")
    database.tomar_de_cero(db)

    database.guardar_cambio(db, "solana", "solana:10.0")

    assert database.tomar_de_cero(db) == {"solana"}


# --- maximos y minimos ---


def test_rango(db):
    _insertar_con_fecha(db, "bitcoin", 60000.0, 20)
    _insertar_con_fecha(db, "bitcoin", 70000.0, 10)
    _insertar_con_fecha(db, "bitcoin", 55000.0, 5)
    _insertar_con_fecha(db, "bitcoin", 40000.0, 50)  # antes del tramo
    _insertar_con_fecha(db, "ethereum", 99999.0, 5)  # otra cripto
    ahora = datetime.now(timezone.utc)

    primero, techo, suelo = database.get_rango(
        db, "bitcoin", ahora - timedelta(hours=24), ahora, "eur"
    )

    assert (techo, suelo) == (70000.0, 55000.0)
    assert ahora - primero == pytest.approx(
        timedelta(hours=20), abs=timedelta(seconds=5)
    )


def test_rango_no_cuenta_el_de_ahora(db):
    _insertar_con_fecha(db, "bitcoin", 60000.0, 2)
    hasta = datetime.now(timezone.utc).replace(microsecond=0)
    database.save_prices(db, {"bitcoin": 99999.0}, "eur")

    rango = database.get_rango(db, "bitcoin", hasta - timedelta(days=1), hasta, "eur")

    assert rango[1] == 60000.0


def test_rango_sin_nada(db):
    ahora = datetime.now(timezone.utc)

    assert (
        database.get_rango(db, "bitcoin", ahora - timedelta(days=1), ahora, "eur")
        is None
    )


def test_ultimo_extremo(db):
    cuando = datetime(2026, 10, 3, 12, tzinfo=timezone.utc)
    database.guardar_extremo(db, "bitcoin", "alto", cuando)

    assert database.ultimo_extremo(db, "bitcoin", "alto") == cuando
    assert database.ultimo_extremo(db, "bitcoin", "bajo") is None
    assert database.ultimo_extremo(db, "ethereum", "alto") is None


# --- cambios de la cartera ---


def test_cambios_cartera_van_y_vuelven(db):
    database.guardar_posicion(db, "bitcoin", Posicion("bitcoin", 0.026, 1600))
    database.guardar_posicion(db, "solana", Posicion("solana", 5))
    database.guardar_posicion(db, "ethereum", None)

    assert database.get_cambios_cartera(db) == {
        "bitcoin": Posicion("bitcoin", 0.026, 1600),
        "solana": Posicion("solana", 5),
        "ethereum": None,
    }


def test_cambio_cartera_se_pisa(db):
    database.guardar_posicion(db, "bitcoin", Posicion("bitcoin", 0.026, 1600))
    database.guardar_posicion(db, "bitcoin", None)

    assert database.get_cambios_cartera(db) == {"bitcoin": None}


def test_cambios_cartera_sin_nada(db):
    assert database.get_cambios_cartera(db) == {}


# --- varias series a la vez ---


def test_series_de_varias_criptos(db):
    _insertar_con_fecha(db, "bitcoin", 60000.0, 2)
    _insertar_con_fecha(db, "ethereum", 2000.0, 2)
    _insertar_con_fecha(db, "solana", 150.0, 2)  # no la pedimos
    _insertar_con_fecha(db, "bitcoin", 50000.0, 30)  # fuera del tramo
    database.save_prices(db, {"bitcoin": 61000.0}, "eur")

    filas = database.get_series(db, ["bitcoin", "ethereum"], 24, "eur")

    assert [(c, p) for _, c, p in filas] == [
        ("bitcoin", 60000.0),
        ("ethereum", 2000.0),
        ("bitcoin", 61000.0),
    ]


def test_series_solo_de_esa_moneda(db):
    database.save_prices(db, {"bitcoin": 61000.0}, "usd")

    assert database.get_series(db, ["bitcoin"], 24, "eur") == []


def test_series_sin_criptos(db):
    assert database.get_series(db, [], 24, "eur") == []


# --- consultas del mes ---


def test_consultas_se_suman(db):
    assert database.sumar_consultas(db, "2026-10", 3) == 3
    assert database.sumar_consultas(db, "2026-10", 2) == 5
    assert database.get_consultas(db, "2026-10") == 5


def test_consultas_cada_mes_aparte(db):
    database.sumar_consultas(db, "2026-09", 9000)

    assert database.get_consultas(db, "2026-10") == 0


def test_ultimo_guardado_sin_nada(db):
    assert database.ultimo_guardado(db) is None


def test_ultimo_guardado(db):
    antes = datetime.now(timezone.utc).replace(microsecond=0)
    database.save_prices(db, {"bitcoin": 63000.0, "solana": 150.0}, "eur")

    cuando = database.ultimo_guardado(db)
    assert antes <= cuando <= datetime.now(timezone.utc)


def test_guardados_sin_nada(db):
    assert database.guardados(db) == (0, None)


def test_guardados(db):
    antes = datetime.now(timezone.utc).replace(microsecond=0)
    database.save_prices(db, {"bitcoin": 63000.0, "solana": 150.0}, "eur")

    cuantos, desde = database.guardados(db)
    assert cuantos == 2
    assert antes <= desde <= datetime.now(timezone.utc)


# --- caducidad de /alerta ---


def test_puntual_con_caducidad_va_y_vuelve(db):
    caduca = datetime(2026, 10, 15, 12, 0, tzinfo=timezone.utc)

    creada = database.crear_puntual(db, "bitcoin", 70000.0, True, "eur", caduca)

    assert database.get_puntuales(db, "eur") == [creada]
    assert database.get_puntuales(db, "eur")[0].caduca == caduca


def test_volumenes(db):
    database.save_prices(
        db, {"bitcoin": 63000.0, "solana": 150.0}, "eur", {"bitcoin": 3e10}
    )
    database.save_prices(db, {"bitcoin": 64000.0}, "eur")

    serie = database.get_volumenes(db, "bitcoin", 1, "eur")

    assert [v for _, v in serie] == [3e10]
    assert database.get_volumenes(db, "solana", 1, "eur") == []
    assert database.get_volumenes(db, "bitcoin", 1, "usd") == []


def test_dominancia(db):
    from crypto_tracker.indicadores.dominancia import Foto

    assert database.ultima_dominancia(db) is None
    ahora = datetime.now(timezone.utc).replace(microsecond=0)
    database.guardar_dominancia(db, Foto(ahora - timedelta(days=40), 50.0, 15.0, 5.0))
    database.guardar_dominancia(db, Foto(ahora, 58.0, None, None))

    assert database.ultima_dominancia(db) == ahora
    [foto] = database.get_dominancia(db, 24)
    assert foto == Foto(ahora, 58.0, None, None)


def test_volumen_avisado_va_y_vuelve(db):
    assert database.volumen_avisado(db, "bitcoin") is False

    database.guardar_volumen_avisado(db, "bitcoin", True)
    assert database.volumen_avisado(db, "bitcoin") is True
    assert database.volumen_avisado(db, "solana") is False

    database.guardar_volumen_avisado(db, "bitcoin", False)
    assert database.volumen_avisado(db, "bitcoin") is False


def test_base_de_datos_vieja_gana_el_volumen_sin_perder_precios(tmp_path):
    import sqlite3

    ruta = str(tmp_path / "vieja.db")
    conn = sqlite3.connect(ruta)
    conn.execute(
        "CREATE TABLE prices (id INTEGER PRIMARY KEY AUTOINCREMENT, coin_id TEXT "
        "NOT NULL, price REAL NOT NULL, currency TEXT NOT NULL, created_at TEXT "
        "NOT NULL)"
    )
    hace_una_hora = datetime.now(timezone.utc) - timedelta(hours=1)
    conn.execute(
        "INSERT INTO prices (coin_id, price, currency, created_at) "
        "VALUES ('bitcoin', 63000, 'eur', ?)",
        (hace_una_hora.isoformat(timespec="seconds"),),
    )
    conn.commit()
    conn.close()

    database.init_db(ruta)
    database.save_prices(ruta, {"bitcoin": 64000.0}, "eur", {"bitcoin": 3e10})

    assert [p for _, p in database.get_serie(ruta, "bitcoin", 2, "eur")] == [
        63000.0,
        64000.0,
    ]
    assert [v for _, v in database.get_volumenes(ruta, "bitcoin", 2, "eur")] == [3e10]


def test_base_de_datos_vieja_gana_la_columna_sin_perder_alertas(tmp_path):
    import sqlite3

    ruta = str(tmp_path / "vieja.db")
    conn = sqlite3.connect(ruta)
    conn.execute(
        "CREATE TABLE alertas_puntuales (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "coin_id TEXT NOT NULL, objetivo REAL NOT NULL, sube INTEGER NOT NULL, "
        "currency TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO alertas_puntuales (coin_id, objetivo, sube, currency, created_at) "
        "VALUES ('bitcoin', 70000, 1, 'eur', '2026-10-01T10:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    database.init_db(ruta)
    database.init_db(ruta)  # la segunda vez ya la tiene y no la vuelve a añadir

    antigua = database.get_puntuales(ruta, "eur")
    assert [(a.coin_id, a.caduca, a.nota) for a in antigua] == [("bitcoin", None, None)]
    assert antigua[0].condicion is None
    database.crear_puntual(
        ruta, "solana", 200.0, True, "eur", datetime.now(timezone.utc)
    )
    assert database.get_puntuales(ruta, "eur")[1].caduca is not None


def _vieja_sin_repite(ruta):
    """Una base de datos de antes de /alerta ... siempre, con una alerta puesta."""
    import sqlite3

    conn = sqlite3.connect(ruta)
    conn.execute(
        "CREATE TABLE alertas_puntuales (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "coin_id TEXT NOT NULL, objetivo REAL NOT NULL, sube INTEGER NOT NULL, "
        "currency TEXT NOT NULL, created_at TEXT NOT NULL, caduca_at TEXT, "
        "nota TEXT, condicion TEXT)"
    )
    conn.execute(
        "INSERT INTO alertas_puntuales (coin_id, objetivo, sube, currency, created_at) "
        "VALUES ('bitcoin', 70000, 1, 'eur', '2026-10-01T10:00:00+00:00')"
    )
    conn.commit()
    conn.close()


def test_sin_las_columnas_de_siempre_se_crean_solas_al_arrancar(tmp_path):
    import sqlite3

    ruta = str(tmp_path / "vieja.db")
    _vieja_sin_repite(ruta)

    database.init_db(ruta)
    database.init_db(ruta)  # la segunda vez ya las tiene y no peta

    conn = sqlite3.connect(ruta)
    columnas = {f[1] for f in conn.execute("PRAGMA table_info(alertas_puntuales)")}
    fila = conn.execute("SELECT repite, dormida FROM alertas_puntuales").fetchone()
    conn.close()
    assert {"repite", "dormida"} <= columnas
    # La de antes se queda a NULL: ni repite ni está dormida.
    assert fila == (None, None)
    antigua = database.get_puntuales(ruta, "eur")[0]
    assert (antigua.repite, antigua.dormida) == (False, False)


def test_dormir_y_despertar_una_de_siempre(db):
    a = database.crear_puntual(db, "bitcoin", 70000, True, "eur", repite=True)

    database.dormir_puntual(db, a.id, True)
    assert database.get_puntuales(db, "eur")[0].dormida is True

    database.dormir_puntual(db, a.id, False)
    leida = database.get_puntuales(db, "eur")[0]
    assert (leida.repite, leida.dormida) == (True, False)


def test_una_base_sin_pausada_la_gana_al_arrancar(tmp_path):
    import sqlite3

    ruta = str(tmp_path / "vieja.db")
    database.init_db(ruta)
    a = database.crear_puntual(ruta, "bitcoin", 70000, True, "eur", repite=True)
    database.dormir_puntual(ruta, a.id, True)
    conn = sqlite3.connect(ruta)
    conn.execute("ALTER TABLE alertas_puntuales DROP COLUMN pausada")
    conn.commit()
    conn.close()

    database.init_db(ruta)
    database.init_db(ruta)  # la segunda vez ya la tiene y no peta

    # Lo que había, igual, y avisando como antes.
    antigua = database.get_puntuales(ruta, "eur")[0]
    assert (antigua.id, antigua.objetivo, antigua.repite) == (a.id, 70000, True)
    assert (antigua.dormida, antigua.pausada) == (True, False)
    database.pausar_puntual(ruta, a.id, True)
    assert database.get_puntuales(ruta, "eur")[0].pausada is True
    database.pausar_puntual(ruta, a.id, False)
    assert database.get_puntuales(ruta, "eur")[0].pausada is False


def test_una_en_pausa_de_antes_sigue_en_pausa_al_ganar_la_hora(tmp_path):
    import sqlite3

    ruta = str(tmp_path / "vieja.db")
    database.init_db(ruta)
    a = database.crear_puntual(ruta, "bitcoin", 70000, True, "eur")
    database.pausar_puntual(ruta, a.id, True)
    conn = sqlite3.connect(ruta)
    conn.execute("ALTER TABLE alertas_puntuales DROP COLUMN pausada_hasta")
    conn.commit()
    conn.close()

    database.init_db(ruta)

    [antigua] = database.get_puntuales(ruta, "eur")
    assert (antigua.pausada, antigua.pausada_hasta) == (True, None)


def test_quitar_y_recuperar_conserva_la_hora_de_la_pausa(db):
    a = database.crear_puntual(db, "bitcoin", 70000, True, "eur")
    hasta = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=2)
    database.pausar_puntual(db, a.id, True, hasta)

    database.quitar_puntuales(db, [a.id])
    database.recuperar_puntuales(db, a.id)

    assert database.get_puntuales(db, "eur")[0].pausada_hasta == hasta


# --- movimientos ---


def test_apuntar_movimiento_guarda_la_posicion_y_el_movimiento(db):
    antes = Posicion("bitcoin", 0.016, 1000)
    ahora = Posicion("bitcoin", 0.026, 1600)

    numero = database.apuntar_movimiento(
        db, "bitcoin", "compra", 0.01, 600, antes, ahora
    )

    assert database.get_cambios_cartera(db) == {"bitcoin": ahora}
    [m] = database.get_movimientos(db)
    assert (m.id, m.tipo, m.cantidad, m.coste, m.antes) == (
        numero,
        "compra",
        0.01,
        600,
        antes,
    )


def test_movimientos_el_mas_reciente_primero(db):
    database.apuntar_movimiento(
        db, "bitcoin", "compra", 1, 10, None, Posicion("bitcoin", 1, 10)
    )
    database.apuntar_movimiento(
        db, "solana", "compra", 2, 20, None, Posicion("solana", 2, 20)
    )
    database.apuntar_movimiento(
        db, "ethereum", "compra", 3, 30, None, Posicion("ethereum", 3, 30)
    )

    assert [m.coin_id for m in database.get_movimientos(db, 2)] == [
        "ethereum",
        "solana",
    ]


def test_movimientos_sin_limite(db):
    btc = Posicion("bitcoin", 1, 10)
    for _ in range(12):
        database.apuntar_movimiento(db, "bitcoin", "compra", 1, 10, None, btc)

    assert len(database.get_movimientos(db)) == 10
    assert len(database.get_movimientos(db, None)) == 12


def test_ventas_todas_y_solo_ventas(db):
    btc = Posicion("bitcoin", 1, 100)
    database.apuntar_movimiento(db, "bitcoin", "compra", 1, 100, None, btc)
    for _ in range(12):
        database.apuntar_movimiento(db, "bitcoin", "venta", 0.01, 2, btc, btc)
    database.apuntar_movimiento(db, "bitcoin", "venta", 0.5, None, btc, btc)

    ventas = database.get_ventas(db)

    assert len(ventas) == 13  # sin el limite de 10 de /movimientos
    assert {v.tipo for v in ventas} == {"venta"}
    assert (ventas[0].coste, ventas[-1].coste) == (2, None)


def test_movimientos_de_una_cripto(db):
    for coin_id in ("bitcoin", "solana", "bitcoin"):
        database.apuntar_movimiento(
            db, coin_id, "compra", 1, 10, None, Posicion(coin_id, 1, 10)
        )

    assert [m.coin_id for m in database.get_movimientos(db, coin_id="bitcoin")] == [
        "bitcoin",
        "bitcoin",
    ]
    assert database.get_movimientos(db, coin_id="ethereum") == []


def test_deshacer_vuelve_a_como_estaba_y_lo_borra(db):
    antes = Posicion("bitcoin", 0.02, 1000)
    database.apuntar_movimiento(db, "bitcoin", "venta", 0.02, None, antes, None)

    hecho = database.deshacer_ultimo(db)

    assert hecho.tipo == "venta"
    assert database.get_cambios_cartera(db) == {"bitcoin": antes}
    assert database.get_movimientos(db) == []


def test_deshacer_varias_seguidas_vuelve_al_principio(db):
    uno = Posicion("solana", 5, 700)
    dos = Posicion("solana", 8, 1150)
    database.apuntar_movimiento(db, "solana", "compra", 5, 700, None, uno)
    database.apuntar_movimiento(db, "solana", "compra", 3, 450, uno, dos)

    database.deshacer_ultimo(db)
    assert database.get_cambios_cartera(db) == {"solana": uno}
    database.deshacer_ultimo(db)
    # Sin nada antes: queda como vendida, que para la cartera es no tenerla.
    assert database.get_cambios_cartera(db) == {"solana": None}
    assert database.deshacer_ultimo(db) is None


def test_recordatorios(tmp_path):
    from crypto_tracker.avisos.recordar import Recordatorio

    ruta = str(tmp_path / "r.db")
    database.init_db(ruta)
    database.guardar_recordatorio(ruta, Recordatorio("solana", 4, 20))
    database.guardar_recordatorio(ruta, Recordatorio("bitcoin", 0, 50))
    # Otro de la misma cambia el que había
    database.guardar_recordatorio(
        ruta, Recordatorio("bitcoin", 2, 75, date(2026, 11, 4))
    )

    assert database.get_recordatorios(ruta) == [
        Recordatorio("bitcoin", 2, 75, date(2026, 11, 4)),
        Recordatorio("solana", 4, 20),
    ]
    assert database.quitar_recordatorio(ruta, "solana")
    assert not database.quitar_recordatorio(ruta, "solana")
    assert [r.coin_id for r in database.get_recordatorios(ruta)] == ["bitcoin"]


def test_movimientos_viejos_ganan_la_nota_sin_perderse(tmp_path):
    import sqlite3

    ruta = str(tmp_path / "vieja.db")
    conn = sqlite3.connect(ruta)
    conn.execute(
        "CREATE TABLE movimientos (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "coin_id TEXT NOT NULL, tipo TEXT NOT NULL, cantidad REAL NOT NULL, "
        "coste REAL, antes_cantidad REAL, antes_invertido REAL, "
        "created_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO movimientos (coin_id, tipo, cantidad, coste, created_at) "
        "VALUES ('bitcoin', 'compra', 0.01, 600, '2026-10-01T10:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    database.init_db(ruta)
    database.init_db(ruta)

    [vieja] = database.get_movimientos(ruta)
    assert (vieja.coin_id, vieja.coste, vieja.nota) == ("bitcoin", 600, None)
    database.apuntar_movimiento(
        ruta,
        "bitcoin",
        "compra",
        0.01,
        650,
        None,
        Posicion("bitcoin", 0.01, 650),
        "por el halving",
    )
    assert database.get_movimientos(ruta)[0].nota == "por el halving"
    assert database.get_movimientos(ruta)[1].comision is None


def test_movimiento_con_comision(db):
    database.apuntar_movimiento(
        db,
        "bitcoin",
        "compra",
        0.01,
        601.5,
        None,
        Posicion("bitcoin", 0.01, 601.5),
        comision=1.5,
    )

    assert database.get_movimientos(db)[0].comision == 1.5


def test_estables_avisadas(db):
    assert database.estables_avisadas(db) == set()

    database.guardar_estable(db, "tether", True)
    database.guardar_estable(db, "dai", True)
    database.guardar_estable(db, "dai", False)

    assert database.estables_avisadas(db) == {"tether"}


def test_limite_de_compras(db):
    assert database.limite_compras(db) is None

    database.guardar_limite_compras(db, 300.5)
    assert database.limite_compras(db) == 300.5

    database.guardar_limite_compras(db, None)
    assert database.limite_compras(db) is None


def test_reparto_ideal(db):
    assert database.reparto_ideal(db) is None

    database.guardar_reparto_ideal(db, '{"reparto": {}}')
    assert database.reparto_ideal(db) == '{"reparto": {}}'

    database.guardar_reparto_ideal(db, None)
    assert database.reparto_ideal(db) is None


def test_meta_guardada(db):
    assert database.meta(db) is None

    database.guardar_meta(db, "10000.0|0")
    database.guardar_meta(db, "20000.0|1")
    assert database.meta(db) == "20000.0|1"

    database.guardar_meta(db, None)
    assert database.meta(db) is None


def test_un_reparto_nuevo_olvida_el_aviso_del_anterior(db):
    database.guardar_reparto_ideal(db, "uno")
    database.marcar_ideal_avisado(db, True)
    assert database.ideal_avisado(db)

    database.guardar_reparto_ideal(db, "otro")
    assert not database.ideal_avisado(db)

    database.marcar_ideal_avisado(db, True)
    database.marcar_ideal_avisado(db, False)
    assert not database.ideal_avisado(db)


def test_aviso_de_la_comision_de_red(db):
    assert database.aviso_comisionred(db) is None

    database.guardar_aviso_comisionred(db, 5)
    assert database.aviso_comisionred(db) == 5

    database.guardar_aviso_comisionred(db, None)
    assert database.aviso_comisionred(db) is None


def test_aviso_del_gas_con_decimales(db):
    assert database.aviso_gwei(db) is None

    database.guardar_aviso_gwei(db, 0.5)
    assert database.aviso_gwei(db) == 0.5

    database.guardar_aviso_gwei(db, None)
    assert database.aviso_gwei(db) is None


def test_votos_uno_por_aviso(db):
    from crypto_tracker.avisos.voto import Voto

    aviso = datetime(2026, 11, 22, 10, 30, tzinfo=timezone.utc)
    database.guardar_voto(db, Voto("bitcoin", aviso, True))
    # Pulsar el otro botón del mismo aviso lo cambia, no suma otro.
    database.guardar_voto(db, Voto("bitcoin", aviso, False))
    database.guardar_voto(db, Voto("usd-coin", aviso - timedelta(hours=1), True))

    assert database.get_votos(db) == [
        Voto("usd-coin", aviso - timedelta(hours=1), True),
        Voto("bitcoin", aviso, False),
    ]


def test_parejas_de_juntas(db):
    from crypto_tracker.avisos.juntas import Pareja

    database.guardar_juntas(db, Pareja("bitcoin", "ethereum"))
    database.guardar_juntas(db, Pareja("bitcoin", "usd-coin"))
    database.guardar_juntas(db, Pareja("bitcoin", "ethereum", avisada=True))

    assert database.get_juntas(db) == [
        Pareja("bitcoin", "ethereum", True),
        Pareja("bitcoin", "usd-coin", False),
    ]
    assert database.quitar_juntas(db, "bitcoin", "ethereum")
    assert not database.quitar_juntas(db, "bitcoin", "ethereum")
    assert database.get_juntas(db) == [Pareja("bitcoin", "usd-coin")]


def test_avisos_de_funding(db):
    from crypto_tracker.indicadores.funding import Vigilado

    mirado = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc)
    database.guardar_funding(db, Vigilado("BTCUSDT", "bitcoin"))
    database.guardar_funding(db, Vigilado("ETHUSDT", "ethereum", "alto", mirado))

    assert database.get_funding(db) == [
        Vigilado("BTCUSDT", "bitcoin", "", None),
        Vigilado("ETHUSDT", "ethereum", "alto", mirado),
    ]
    assert database.quitar_funding(db, "BTCUSDT")
    assert not database.quitar_funding(db, "BTCUSDT")
    assert [v.par for v in database.get_funding(db)] == ["ETHUSDT"]


def test_avisos_de_longshort(db):
    from crypto_tracker.indicadores.longshort import Vigilado

    mirado = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc)
    database.guardar_longshort(db, Vigilado("BTCUSDT", "bitcoin"))
    database.guardar_longshort(db, Vigilado("ETHUSDT", "ethereum", "alcista", mirado))
    # Que no se mezclen con los de /funding, que van en la misma tabla.
    from crypto_tracker.indicadores.funding import Vigilado as DeFunding

    database.guardar_funding(db, DeFunding("SOLUSDT", "solana"))

    assert database.get_longshort(db) == [
        Vigilado("BTCUSDT", "bitcoin", "", None),
        Vigilado("ETHUSDT", "ethereum", "alcista", mirado),
    ]
    assert database.quitar_longshort(db, "BTCUSDT")
    assert not database.quitar_longshort(db, "BTCUSDT")
    assert [v.par for v in database.get_longshort(db)] == ["ETHUSDT"]
    assert [v.par for v in database.get_funding(db)] == ["SOLUSDT"]


def test_encuesta_guardada(db):
    assert database.encuesta(db) is None

    database.guardar_encuesta(db, '{"poll_id": "1"}')
    assert database.encuesta(db) == '{"poll_id": "1"}'

    database.guardar_encuesta(db, None)
    assert database.encuesta(db) is None


def test_mensaje_en_vivo(db):
    assert database.envivo(db) is None

    database.guardar_envivo(db, 4711)
    assert database.envivo(db) == 4711

    database.guardar_envivo(db, None)
    assert database.envivo(db) is None


def test_alerta_con_condicion(db):
    from crypto_tracker.avisos.condicion import Condicion

    database.crear_puntual(
        db, "bitcoin", 60000, False, "eur", condicion=Condicion("miedo", True, 20)
    )

    [alerta] = database.get_puntuales(db, "eur")
    assert alerta.condicion == Condicion("miedo", True, 20)


# --- predicciones ---


def test_predicciones(db):
    from dataclasses import replace

    from crypto_tracker.curiosidades.prediccion import Prediccion

    ahora = datetime(2026, 11, 17, 10, 0, tzinfo=timezone.utc)
    domingo = datetime(2026, 11, 22, 19, 0, tzinfo=timezone.utc)
    p = Prediccion(None, "bitcoin", ahora, domingo, 64000, 70000)

    primera = database.guardar_prediccion(db, p, "eur")
    # Cambiarla antes del domingo quita la de antes.
    otra = database.guardar_prediccion(db, replace(p, predicho=68000), "eur")
    assert [x.predicho for x in database.get_predicciones(db, "eur")] == [68000]
    assert otra.id != primera.id

    database.cerrar_prediccion(db, otra.id, 66000)
    [cerrada] = database.get_predicciones(db, "eur")
    assert cerrada.real == 66000
    assert cerrada.cierre == domingo
    # La cerrada es marcador: no se quita.
    assert not database.quitar_prediccion(db, "bitcoin", "eur")
    assert database.get_predicciones(db, "usd") == []


def test_stops_guarda_el_porcentaje(db):
    a = database.crear_puntual(db, "ethereum", 2700.0, False, "eur")
    database.guardar_stop(db, a.id, -10.0)
    assert database.stops(db) == {a.id: -10.0}


def test_stops_no_se_mezclan_con_los_moviles(db):
    a = database.crear_puntual(db, "ethereum", 2700.0, False, "eur")
    b = database.crear_puntual(db, "bitcoin", 60000.0, False, "eur")
    database.guardar_stop(db, a.id, -10.0)
    database.guardar_movil(db, b.id, -5.0)
    assert database.stops(db) == {a.id: -10.0}
    assert database.moviles(db) == {b.id: -5.0}


def test_parejas_en_los_dos_sentidos(db):
    a = database.crear_puntual(db, "bitcoin", 60000.0, False, "eur")
    b = database.crear_puntual(db, "bitcoin", 80000.0, True, "eur")
    database.guardar_pareja(db, a.id, b.id)
    database.guardar_movil(db, a.id, -5.0)

    assert database.parejas(db) == {a.id: b.id, b.id: a.id}
    assert database.moviles(db) == {a.id: -5.0}


def test_parejas_al_borrar_una_se_va_su_fila(db):
    a = database.crear_puntual(db, "bitcoin", 60000.0, False, "eur")
    b = database.crear_puntual(db, "bitcoin", 80000.0, True, "eur")
    database.guardar_pareja(db, a.id, b.id)
    database.borrar_puntual(db, a.id)

    # La de b sigue apuntando a la borrada; los ids no se repiten, no molesta.
    assert database.parejas(db) == {b.id: a.id}


def test_stops_al_quitar_la_alerta_no_queda_nada(db):
    a = database.crear_puntual(db, "ethereum", 2700.0, False, "eur")
    database.guardar_stop(db, a.id, -10.0)
    database.borrar_puntual(db, a.id)
    assert database.stops(db) == {}


def test_movimiento_con_su_fecha_y_si_ya_esta(db):
    cuando = datetime(2024, 3, 1, 10, 15, 22, tzinfo=timezone.utc)
    assert database.ultimo_movimiento(db) is None
    assert not database.ya_apuntado(db, "bitcoin", "compra", 0.002, cuando)

    ahora = Posicion("bitcoin", 0.002, 100)
    database.apuntar_movimiento(
        db, "bitcoin", "compra", 0.002, 100, None, ahora, cuando=cuando
    )

    assert database.get_movimientos(db)[0].cuando == cuando
    assert database.ultimo_movimiento(db) == cuando
    assert database.ya_apuntado(db, "bitcoin", "compra", 0.002, cuando)
    assert not database.ya_apuntado(db, "bitcoin", "venta", 0.002, cuando)
    assert not database.ya_apuntado(db, "bitcoin", "compra", 0.003, cuando)


# --- invitados ---


def test_invitacion_de_un_solo_uso(db):
    from datetime import datetime, timedelta, timezone

    ahora = datetime(2026, 11, 21, 12, tzinfo=timezone.utc)
    database.guardar_invitacion(db, "ABCD2345", ahora + timedelta(hours=24))

    assert not database.canjear_invitacion(db, "ZZZZ2345", ahora)
    assert database.canjear_invitacion(db, "ABCD2345", ahora)
    assert not database.canjear_invitacion(db, "ABCD2345", ahora)  # ya gastado


def test_invitacion_caducada(db):
    from datetime import datetime, timedelta, timezone

    ahora = datetime(2026, 11, 21, 12, tzinfo=timezone.utc)
    database.guardar_invitacion(db, "ABCD2345", ahora + timedelta(hours=24))

    assert not database.canjear_invitacion(db, "ABCD2345", ahora + timedelta(days=2))


def test_invitados(db):
    from datetime import datetime, timezone

    from crypto_tracker.nucleo.usuarios import Invitado

    alta = datetime(2026, 11, 21, 12, tzinfo=timezone.utc)
    database.guardar_invitado(db, Invitado("555", "Ana", alta))
    database.guardar_invitado(db, Invitado("777", None, alta))

    assert database.es_invitado(db, "555")
    assert not database.es_invitado(db, "999")
    assert [i.chat_id for i in database.get_invitados(db)] == ["555", "777"]
    assert database.get_invitados(db)[0] == Invitado("555", "Ana", alta)

    assert database.quitar_invitado(db, "555")
    assert not database.quitar_invitado(db, "555")
    assert not database.es_invitado(db, "555")


# --- /tesis ---


def test_tesis_guardar_leer_y_quitar(db):
    from crypto_tracker.inversion.tesis import Tesis

    cuando = datetime(2026, 11, 1, tzinfo=timezone.utc)
    for n in (2, 10, 1):
        database.guardar_tesis(db, Tesis(n, "bitcoin", f"la {n}", 60000.0, cuando))

    assert [t.numero for t in database.get_tesis(db)] == [1, 2, 10]

    database.guardar_tesis(
        db, Tesis(2, "bitcoin", "la 2", 60000.0, cuando, final=70000.0, acerto=True)
    )
    assert database.get_tesis(db)[1].acerto is True

    assert database.quitar_tesis(db, 10)
    assert not database.quitar_tesis(db, 10)
    assert [t.numero for t in database.get_tesis(db)] == [1, 2]


def test_tesis_rota_no_tumba_las_demas(db):
    from crypto_tracker.inversion.tesis import Tesis

    cuando = datetime(2026, 11, 1, tzinfo=timezone.utc)
    database.guardar_tesis(db, Tesis(1, "bitcoin", "bien", 60000.0, cuando))
    with database._connect(db) as conn:
        conn.execute("INSERT INTO ajustes VALUES ('tesis:2', 'basura')")

    assert [t.texto for t in database.get_tesis(db)] == ["bien"]


def test_medias_por_hora_en_la_hora_de_aqui(db):
    import sqlite3

    hora = datetime.now().astimezone().replace(minute=0, second=0, microsecond=0)
    hora -= timedelta(hours=3)
    filas = [
        (hora + timedelta(minutes=5), 100.0, "eur"),
        (hora + timedelta(minutes=10), 110.0, "eur"),
        (hora + timedelta(minutes=65), 90.0, "eur"),
        (hora + timedelta(minutes=70), 1.0, "usd"),  # otra moneda: fuera
        (hora - timedelta(days=3), 50.0, "eur"),  # más viejo que el tramo
    ]
    conn = sqlite3.connect(db)
    for cuando, precio, moneda in filas:
        conn.execute(
            "INSERT INTO prices (coin_id, price, currency, created_at) "
            "VALUES ('bitcoin', ?, ?, ?)",
            (
                precio,
                moneda,
                cuando.astimezone(timezone.utc).isoformat(timespec="seconds"),
            ),
        )
    conn.commit()
    conn.close()

    medias = database.medias_por_hora(db, "bitcoin", 2, "eur")

    sin_zona = hora.replace(tzinfo=None)
    assert medias == [(sin_zona, 105.0), (sin_zona + timedelta(hours=1), 90.0)]


def test_cierres_diarios_se_queda_con_el_ultimo_de_cada_dia(db):
    import sqlite3

    ahora = datetime.now(timezone.utc).replace(microsecond=0)
    # Dos el mismo día a mediodía (hora de aquí) y uno el anterior.
    mediodia = ahora.astimezone().replace(hour=12, minute=0, second=0)
    filas = [
        (mediodia - timedelta(days=1), 90.0),
        (mediodia - timedelta(hours=2), 100.0),
        (mediodia, 105.0),
    ]
    conn = sqlite3.connect(db)
    for cuando, precio in filas:
        conn.execute(
            "INSERT INTO prices (coin_id, price, currency, created_at) "
            "VALUES ('bitcoin', ?, 'eur', ?)",
            (precio, cuando.astimezone(timezone.utc).isoformat(timespec="seconds")),
        )
    conn.commit()
    conn.close()

    cierres = database.cierres_diarios(db, ["bitcoin"], 5, "eur")

    hoy = mediodia.date()
    assert cierres == [
        (hoy - timedelta(days=1), "bitcoin", 90.0),
        (hoy, "bitcoin", 105.0),
    ]


def test_series_cada_seis_horas_se_queda_con_el_ultimo_de_cada_trozo(db):
    ahora = datetime.now(timezone.utc).replace(microsecond=0)
    ayer = (ahora - timedelta(days=1)).replace(hour=0, minute=0, second=0)
    with database._connect(db) as conn:
        conn.executemany(
            "INSERT INTO prices (coin_id, price, currency, created_at, volume) "
            "VALUES (?, ?, 'eur', ?, ?)",
            [
                (c, h, (ayer + timedelta(hours=h)).isoformat(), h + 1)
                for h in range(24)
                for c in ("bitcoin", "ethereum")
            ],
        )

    salen = database.get_series(db, ["bitcoin", "ethereum"], 72, "eur", 6)

    assert [p for _, c, p in salen if c == "bitcoin"] == [5, 11, 17, 23]
    assert [p for _, c, p in salen if c == "ethereum"] == [5, 11, 17, 23]
    assert salen[0][0] == ayer + timedelta(hours=5)
    volumen = database.get_volumenes(db, "bitcoin", 72, "eur", 6)
    assert [v for _, v in volumen] == [6, 12, 18, 24]
    assert len(database.get_series(db, ["bitcoin"], 72, "eur")) == 24


def test_las_saltadas_no_crecen_sin_fin(db, monkeypatch):
    monkeypatch.setattr(database, "MAX_SALTADAS", 3)
    ahora = datetime(2026, 12, 21, tzinfo=timezone.utc)
    for i in range(5):
        s = Saltada("bitcoin", 100.0 + i, True, 101.0, ahora, ahora, "nota")
        database.guardar_saltadas(db, [s], "eur")

    lista = database.get_saltadas(db, "eur")

    assert [s.objetivo for s in lista] == [104, 103, 102]
    assert lista[0].creada == ahora
    assert lista[0].nota == "nota"
    assert database.get_saltadas(db, "usd") == []


def test_la_huella_cambia_con_lo_tuyo_y_no_con_los_precios(db):
    antes = database.huella(db)

    database.save_prices(db, {"bitcoin": 63000.0}, "eur")
    con_precios = database.huella(db)
    alerta = database.crear_puntual(db, "bitcoin", 70000, True, "eur")
    con_alerta = database.huella(db)
    database.borrar_puntual(db, alerta.id)

    assert con_precios == antes
    assert con_alerta != antes
    assert database.huella(db) != con_alerta


def test_primer_dia_es_el_de_la_que_empezo_mas_tarde(db):
    for coin_id, cuando in (("bitcoin", "2026-01-10"), ("solana", "2026-03-05")):
        with database._connect(db) as conn:
            conn.execute(
                "INSERT INTO prices (coin_id, price, currency, created_at) "
                "VALUES (?, 1, 'eur', ?)",
                (coin_id, f"{cuando}T12:00:00+00:00"),
            )

    assert database.primer_dia(db, ["bitcoin"], "eur") == date(2026, 1, 10)
    assert database.primer_dia(db, ["bitcoin", "solana"], "eur") == date(2026, 3, 5)
    assert database.primer_dia(db, ["bitcoin", "dogecoin"], "eur") is None
    assert database.primer_dia(db, [], "eur") is None
