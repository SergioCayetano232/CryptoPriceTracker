from datetime import datetime, timedelta, timezone

import pytest

from crypto_tracker.nucleo import database, vivo

AHORA = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "minutos, intervalo, falla",
    [
        (5, 330, None),
        (29, 330, None),
        (31, 330, "Lleva 31 min sin guardar precios"),
        # Mirando cada hora, hora y media sin precios es lo normal
        (90, 3600, None),
        (181, 3600, "Lleva 181 min sin guardar precios"),
    ],
)
def test_problema(minutos, intervalo, falla):
    ultimo = AHORA - timedelta(minutes=minutos)
    assert vivo.problema(ultimo, AHORA, intervalo) == falla


def test_sin_precios_todavia():
    assert vivo.problema(None, AHORA, 330) == "Todavía no ha guardado ningún precio"


def test_lo_que_ve_docker(tmp_path, monkeypatch, capsys):
    ruta = str(tmp_path / "precios.db")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123")
    monkeypatch.setenv("WATCHLIST", "bitcoin:%5")
    monkeypatch.setenv("DATABASE_PATH", ruta)

    # Sin las tablas, que no reviente: solo que no va.
    assert vivo.main() == 1
    database.init_db(ruta)
    assert vivo.main() == 1
    database.save_prices(ruta, {"bitcoin": 60000.0}, "eur")
    capsys.readouterr()
    assert vivo.main() == 0
    assert capsys.readouterr().out == "Bien\n"
