"""Tests de /importar con el historial de transacciones de Coinbase."""

from datetime import datetime, timezone

import pytest

from crypto_tracker.inversion.importar import ImportarError, leer, leer_coinbase

# El de ahora: unas líneas suyas antes de la tabla y las cifras con el símbolo.
PREAMBULO = (
    '"You can use this transaction report to inform your likely tax '
    'obligations."\n'
    ",,,,,,,,,,\n"
    "Transactions\n"
    "User,Fulano,abc-123\n"
)
CABECERA = (
    "ID,Timestamp,Transaction Type,Asset,Quantity Transacted,Price Currency,"
    "Price at Transaction,Subtotal,Total (inclusive of fees and/or spread),"
    "Fees and/or Spread,Notes\n"
)
# El de antes: sin preámbulo, sin ID y con Spot Price.
CABECERA_VIEJA = (
    "Timestamp,Transaction Type,Asset,Quantity Transacted,Spot Price Currency,"
    "Spot Price at Transaction,Subtotal,Total (inclusive of fees and/or spread),"
    "Fees and/or Spread,Notes\n"
)


def _fila(tipo, activo, cantidad, moneda, subtotal, comision, total="", cuando=None):
    cuando = cuando or "2024-03-01 10:15:22 UTC"
    return (
        f'X1,{cuando},{tipo},{activo},{cantidad},{moneda},"€50,000.00",'
        f'"{subtotal}","{total}","{comision}",nota'
    )


def _csv(*filas):
    return PREAMBULO + CABECERA + "".join(f"{f}\n" for f in filas)


def test_compra_con_comision():
    texto = _csv(_fila("Buy", "BTC", "0.002", "EUR", "€100.00", "€1.99", "€101.99"))

    lectura = leer_coinbase(texto, "eur")
    (op,) = lectura.operaciones

    assert op.cuando == datetime(2024, 3, 1, 10, 15, 22, tzinfo=timezone.utc)
    assert op.coin_id == "bitcoin"
    assert op.tipo == "compra"
    assert op.cantidad == 0.002
    assert op.coste == pytest.approx(101.99)
    assert op.comision == pytest.approx(1.99)
    assert op.origen == lectura.origen == "Coinbase"


def test_venta_en_negativo_resta_la_comision():
    # En las ventas pone la cantidad y el dinero en negativo.
    texto = _csv(_fila("Sell", "ETH", "-0.5", "EUR", "-€1,500.00", "€15.00"))

    (op,) = leer_coinbase(texto, "eur").operaciones

    assert op.tipo == "venta"
    assert op.cantidad == 0.5
    assert op.coste == pytest.approx(1485.0)


def test_advanced_trade_cuenta_como_compra_y_venta():
    texto = _csv(
        _fila("Advanced Trade Buy", "SOL", "2", "EUR", "€300.00", "€1.20"),
        _fila("Advanced Trade Sell", "SOL", "-1", "EUR", "€160.00", "€0.64"),
    )

    tipos = [o.tipo for o in leer_coinbase(texto, "eur").operaciones]

    assert tipos == ["compra", "venta"]


def test_salta_lo_que_no_es_comprar_ni_vender():
    texto = _csv(
        _fila("Buy", "BTC", "0.001", "EUR", "€50.00", "€0.99"),
        _fila("Convert", "ETH", "-0.1", "EUR", "€300.00", "€3.00"),
        _fila("Send", "BTC", "-0.001", "EUR", "€50.00", "€0.00"),
        _fila("Receive", "BTC", "0.001", "EUR", "€50.00", "€0.00"),
        _fila("Staking Income", "ETH", "0.0001", "EUR", "€0.30", "€0.00"),
        _fila("Learning Reward", "GRT", "1", "EUR", "€0.20", "€0.00"),
        _fila("Deposit", "EUR", "100", "EUR", "€100.00", "€0.00"),
        _fila("Algo Nuevo", "BTC", "1", "EUR", "€1.00", "€0.00"),
    )

    lectura = leer_coinbase(texto, "eur")

    assert len(lectura.operaciones) == 1
    assert lectura.saltadas == {
        "cambios de una cripto a otra": 1,
        "envíos a otro monedero": 1,
        "lo que te llegó de otro monedero": 1,
        "recompensas, que van con /recompensa": 2,
        "ingresos de dinero": 1,
        "filas que no entiendo": 1,
    }


def test_salta_otra_moneda_y_las_que_no_conoce():
    texto = _csv(
        _fila("Buy", "BTC", "0.001", "USD", "$50.00", "$0.99"),
        _fila("Buy", "NOEXISTE", "5", "EUR", "€5.00", "€0.10"),
    )

    lectura = leer_coinbase(texto, "eur")

    assert lectura.operaciones == []
    assert lectura.saltadas == {"en USD, no en EUR": 1, "no sé qué es NOEXISTE": 1}


def test_en_dolares_vale_usd():
    texto = _csv(_fila("Buy", "BTC", "0.001", "USD", "$50.00", "$0.99"))

    (op,) = leer_coinbase(texto, "usd").operaciones

    assert op.coste == pytest.approx(50.99)


def test_formato_viejo_con_spot_price_y_fecha_iso():
    texto = CABECERA_VIEJA + (
        "2021-03-01T10:00:00Z,Buy,BTC,0.001,EUR,40000.00,40.00,41.99,1.99,nota\n"
    )

    (op,) = leer_coinbase(texto, "eur").operaciones

    assert op.cuando == datetime(2021, 3, 1, 10, 0, tzinfo=timezone.utc)
    assert op.coste == pytest.approx(41.99)


def test_una_fila_rota_no_rompe_el_resto():
    texto = _csv(
        _fila("Buy", "BTC", "", "EUR", "€2", "€0"),
        _fila("Buy", "BTC", "0.001", "EUR", "€1", "€0", cuando="ayer"),
        _fila("Buy", "BTC", "0.003", "EUR", "€3", "€0"),
    )

    lectura = leer_coinbase(texto, "eur")

    assert [o.cantidad for o in lectura.operaciones] == [0.003]
    assert lectura.saltadas == {"filas que no entiendo": 2}


def test_ordena_por_fecha():
    texto = _csv(
        _fila("Buy", "BTC", "0.002", "EUR", "€2", "€0", cuando="2024-05-01 09:00:00"),
        _fila("Buy", "BTC", "0.001", "EUR", "€1", "€0", cuando="2024-01-01 09:00:00"),
    )

    cantidades = [o.cantidad for o in leer_coinbase(texto, "eur").operaciones]

    assert cantidades == [0.001, 0.002]


def test_leer_lo_reconoce_solo():
    texto = "﻿" + _csv(_fila("Buy", "BTC", "0.001", "EUR", "€50", "€1"))

    assert leer(texto, "eur").origen == "Coinbase"


def test_otro_archivo_no_es_de_coinbase():
    with pytest.raises(ImportarError, match="Coinbase"):
        leer("a,b,c\n1,2,3\n", "eur")
    with pytest.raises(ImportarError, match="Informes"):
        leer_coinbase("a,b,c\n1,2,3\n", "eur")
