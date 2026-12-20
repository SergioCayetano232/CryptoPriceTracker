"""Lo que vale para todas las pruebas."""

import pytest

from crypto_tracker.nucleo import telegram


@pytest.fixture(autouse=True)
def sin_escribiendo(monkeypatch):
    """Una prueba que tarde medio segundo le preguntaría a Telegram de verdad."""
    monkeypatch.setattr(telegram, "ESPERA_ESCRIBIENDO", 3600)
