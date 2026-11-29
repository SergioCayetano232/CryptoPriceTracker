"""Tests del aviso de cuando la cartera pasa de una cifra redonda."""

import pytest

from crypto_tracker.avisos.hito import hito, siguiente, toca


@pytest.mark.parametrize(
    "valor, sale",
    [
        (50, None),
        (100, 100),
        (199.99, 100),
        (480, 200),
        (1000, 1000),
        (7300, 5000),
        (10000, 10000),
        (19999, 10000),
        (2_400_000, 2_000_000),
    ],
)
def test_hito(valor, sale):
    assert hito(valor) == sale


@pytest.mark.parametrize(
    "h, sale", [(100, 200), (200, 500), (500, 1000), (5000, 10000), (10000, 20000)]
)
def test_siguiente(h, sale):
    assert siguiente(h) == sale


def test_la_primera_vez_solo_apunta():
    assert toca(7300, None) == (None, 5000)


def test_la_primera_vez_sin_llegar_a_nada_apunta_un_cero():
    assert toca(40, None) == (None, 0)
    assert toca(120, 0) == (100, 100)


def test_avisa_al_pasar_uno_nuevo():
    assert toca(10200, 5000) == (10000, 10000)


def test_si_salta_dos_de_golpe_avisa_del_mas_alto():
    assert toca(21000, 5000) == (20000, 20000)


def test_no_repite_si_baja_y_vuelve():
    assert toca(9000, 10000) == (None, None)
    assert toca(10500, 10000) == (None, None)
