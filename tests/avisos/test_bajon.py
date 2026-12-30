"""Tests del aviso de caída de la cartera desde su récord."""

from datetime import datetime, timedelta, timezone

from crypto_tracker.avisos.alerts import formatear_bajon
from crypto_tracker.avisos.bajon import escalon, toca, vuelta
from crypto_tracker.inversion.record import Record

RECORD = datetime(2026, 10, 1, 12, tzinfo=timezone.utc)
DESDE = datetime(2026, 8, 1, tzinfo=timezone.utc)


def _r(ahora, maximo=1000.0, cuando=RECORD):
    return Record(maximo, cuando, ahora, DESDE)


def test_escalon():
    assert escalon(_r(1000), 20) == 0
    assert escalon(_r(850), 20) == 0
    assert escalon(_r(800), 20) == 1
    assert escalon(_r(550), 20) == 2
    # justo el 40%, que con decimales sale 1,9999...
    assert escalon(_r(600), 20) == 2


def test_escalon_en_record():
    assert escalon(_r(1200), 20) == 0


def test_toca_la_primera_vez():
    assert toca(_r(790), 20, None) == 1


def test_no_repite_el_mismo_escalon():
    assert toca(_r(750), 20, (RECORD, 1)) is None


def test_avisa_si_cae_otro_escalon():
    assert toca(_r(590), 20, (RECORD, 1)) == 2


def test_si_se_recupera_no_avisa():
    assert toca(_r(900), 20, (RECORD, 1)) is None


def test_record_nuevo_empieza_de_cero():
    nuevo = RECORD + timedelta(days=10)
    assert toca(_r(1100, maximo=1400, cuando=nuevo), 20, (RECORD, 2)) == 1


def test_sin_caida_suficiente():
    assert toca(_r(810), 20, None) is None


def test_formatear():
    texto = formatear_bajon(_r(750), 1, 20, "eur")

    assert "📉 <b>Tu cartera ha caído un 25,0% desde su récord</b>" in texto
    assert "€1.000,00" in texto
    assert "<b>€750,00</b>" in texto
    assert "€250,00" in texto
    assert "Ya pasa del 20%. El siguiente aviso, al 40%" in texto


def test_formatear_segundo_escalon():
    texto = formatear_bajon(_r(590), 2, 20, "eur")

    assert "Ya pasa del 40%. El siguiente aviso, al 60%" in texto


def _serie(*valores):
    """Un valor al día; el tercero cae el día del RECORD."""
    inicio = RECORD - timedelta(days=2)
    return [(inicio + timedelta(days=i), float(v)) for i, v in enumerate(valores)]


def test_vuelve_al_record():
    v = vuelta(_serie(800, 900, 1000, 750, 700, 900, 1010), 20, (RECORD, 1))

    assert (v.ahora, v.maximo, v.cuando) == (1010, 1000, RECORD)
    assert round(v.hondo) == -30
    assert v.cuando_valle == RECORD + timedelta(days=2)


def test_si_no_avise_de_la_caida_tampoco_de_la_vuelta():
    serie = _serie(800, 900, 1000, 700, 1010)

    assert vuelta(serie, 20, None) is None
    # Con el escalón a cero ya avisé de que había vuelto.
    assert vuelta(serie, 20, (RECORD, 0)) is None


def test_aun_no_ha_vuelto():
    assert vuelta(_serie(800, 900, 1000, 700, 999), 20, (RECORD, 1)) is None


def test_si_el_record_ya_se_ha_borrado_no_se_sabe():
    assert vuelta(_serie(800, 900, 1000, 700, 750)[3:], 20, (RECORD, 1)) is None


def test_con_otras_criptos_puede_no_haber_caida():
    assert vuelta(_serie(800, 900, 1000, 950, 1010), 20, (RECORD, 1)) is None
