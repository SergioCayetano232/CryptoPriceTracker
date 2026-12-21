"""Envia mensajes por Telegram usando la API HTTP del bot."""

import html
import json
import logging
import threading
import time
from contextlib import contextmanager

import requests

logger = logging.getLogger(__name__)

API_URL = "https://api.telegram.org/bot{token}/sendMessage"
UPDATES_URL = "https://api.telegram.org/bot{token}/getUpdates"
COMMANDS_URL = "https://api.telegram.org/bot{token}/setMyCommands"
PHOTO_URL = "https://api.telegram.org/bot{token}/sendPhoto"
DOCUMENT_URL = "https://api.telegram.org/bot{token}/sendDocument"
ANSWER_URL = "https://api.telegram.org/bot{token}/answerCallbackQuery"
INLINE_URL = "https://api.telegram.org/bot{token}/answerInlineQuery"
GETFILE_URL = "https://api.telegram.org/bot{token}/getFile"
FILE_URL = "https://api.telegram.org/file/bot{token}/{ruta}"
# Lo de /envivo: editar, fijar y quitar un mensaje ya mandado.
METODO_URL = "https://api.telegram.org/bot{token}/{metodo}"

# El pie de una foto admite mucho menos que un mensaje.
MAX_CAPTION = 1024

TIMEOUT = 15
# Subir una copia de varios MB con una conexión normalita tarda más que un texto.
TIMEOUT_ARCHIVO = 120

# Telegram corta los mensajes mas largos que esto.
MAX_LENGTH = 4096
# Lo que pase de aquí se parte en varios, pero sin inundar el chat: a partir
# del quinto se corta como antes.
MAX_TROZOS = 5

# Como en CoinGecko: tres intentos esperando 2s y luego 4s. Un corte corto de
# red ya no nos hace perder el aviso.
INTENTOS = 3
ESPERA_INICIAL = 2
# Si con un 429 nos piden esperar más que esto, lo dejo: el bucle no puede
# quedarse parado minutos por un mensaje.
ESPERA_MAXIMA = 30


# Lo que contesta al momento no necesita el "escribiendo…", y así no gasta nada.
ESPERA_ESCRIBIENDO = 0.5
# Telegram lo quita solo a los 5 s: con algo más lento hay que repetirlo.
REPITE_ESCRIBIENDO = 4


class TelegramError(Exception):
    """No se pudo enviar el mensaje."""


def send_message(
    token: str,
    chat_id: str,
    text: str,
    sin_sonido: bool = False,
    botones: list[list[tuple[str, str]]] | None = None,
) -> bool:
    """Manda un mensaje al chat. Devuelve True si se envio.

    botones son filas de (texto, datos); los datos vuelven al pulsarlo.

    No lanza excepcion: un fallo de Telegram no deberia tumbar el
    programa, asi que reintenta los pasajeros y si no, devuelve False.
    """
    if not text.strip():
        logger.warning("Mensaje vacio, no se envia nada")
        return False

    trozos = _partir(text, MAX_LENGTH, MAX_TROZOS)
    for i, trozo in enumerate(trozos):
        payload = {
            "chat_id": chat_id,
            "text": trozo,
            "parse_mode": "HTML",
            # Sin previsualizaciones de enlaces, ensucian el aviso.
            "disable_web_page_preview": True,
            # Llega igual, pero sin sonar ni vibrar.
            "disable_notification": sin_sonido,
        }
        # Los botones al final, debajo de lo último que lees.
        if botones and i == len(trozos) - 1:
            payload["reply_markup"] = _teclado(botones)
        if not _mandar(token, chat_id, payload):
            return False
    return True


def _mandar(token: str, chat_id: str, payload: dict) -> bool:
    """Un mensaje con sus reintentos."""
    espera = ESPERA_INICIAL
    for intento in range(1, INTENTOS + 1):
        ok, reintentar, pide = _enviar(token, payload)
        if ok:
            logger.debug("Mensaje enviado al chat %s", chat_id)
            return True
        # Lo que pida Telegram con un 429 manda sobre nuestra espera.
        espera = max(espera, pide)
        if not reintentar or intento == INTENTOS or espera > ESPERA_MAXIMA:
            return False
        logger.warning("Reintento %d de %d en %ds", intento, INTENTOS - 1, espera)
        time.sleep(espera)
        espera *= 2

    return False


def _enviar(token: str, payload: dict) -> tuple[bool, bool, int]:
    """Un intento suelto: (enviado, merece reintentar, segundos que pide esperar)."""
    try:
        response = requests.post(
            API_URL.format(token=token), json=payload, timeout=TIMEOUT
        )
        data = response.json()
    except requests.Timeout:
        # Puede que sí llegara y salga repetido, pero mejor dos que ninguno.
        logger.error("Telegram tardo mas de %ds en responder", TIMEOUT)
        return False, True, 0
    except requests.ConnectionError:
        logger.error("Sin conexion con Telegram")
        return False, True, 0
    except requests.RequestException as e:
        logger.error("Fallo el envio a Telegram: %s", e)
        return False, True, 0
    except ValueError:
        # Suele ser una página de error de un proxy o de Telegram caído.
        logger.error("Telegram devolvio algo que no es JSON")
        return False, True, 0

    # Telegram siempre contesta JSON con un campo "ok", incluso en los errores.
    if data.get("ok"):
        return True, False, 0

    status = response.status_code
    logger.error("Telegram rechazo el mensaje: %s", _explain(status, data))
    if status == 429:
        parametros = data.get("parameters")
        pide = parametros.get("retry_after", 0) if isinstance(parametros, dict) else 0
        return False, True, pide if isinstance(pide, int) else 0
    # Un token o chat mal puesto no se arregla insistiendo; un 5xx a veces sí.
    return False, status >= 500, 0


def _teclado(botones: list[list[tuple[str, str]]]) -> dict:
    return {"inline_keyboard": [[_boton(*b) for b in fila] for fila in botones]}


def _boton(texto: str, datos: str) -> dict:
    # Una dirección https se abre como web dentro de Telegram (una Mini App).
    if datos.startswith("https://"):
        return {"text": texto, "web_app": {"url": datos}}
    return {"text": texto, "callback_data": datos}


def _partir(text: str, limite: int, max_trozos: int) -> list[str]:
    """Reparte un texto largo en mensajes que quepan, cortando por saltos de línea."""
    trozos = []
    resto = text
    while len(resto) > limite and len(trozos) < max_trozos - 1:
        corte = resto.rfind("\n", 0, limite)
        if corte <= 0:
            corte = limite
        trozos.append(resto[:corte])
        resto = resto[corte:].lstrip("\n")
    trozos.append(_recortar(resto, limite))
    return [t for t in trozos if t.strip()]


def _recortar(text: str, limite: int) -> str:
    """Deja el texto por debajo del limite de Telegram sin partir etiquetas."""
    if len(text) <= limite:
        return text

    aviso = "\n[...cortado]"
    # Cortando en un salto de linea nunca queda un <b> a medias: nuestros
    # mensajes abren y cierran cada etiqueta en la misma linea.
    corte = text.rfind("\n", 0, limite - len(aviso))
    if corte <= 0:
        # Una sola linea enorme: mejor que llegue algo que un rechazo seguro.
        corte = limite - len(aviso)
    return text[:corte] + aviso


def _explain(status: int, data: dict) -> str:
    """Traduce los errores tipicos de Telegram a algo accionable."""
    descripcion = data.get("description", "sin detalle")

    if status == 401:
        return f"{descripcion}. Revisa TELEGRAM_BOT_TOKEN."
    if status == 400 and "chat not found" in descripcion.lower():
        return (
            f"{descripcion}. Revisa TELEGRAM_CHAT_ID y escribe /start "
            "a tu bot al menos una vez."
        )
    if status == 403:
        return f"{descripcion}. Has bloqueado al bot o nunca le escribiste."
    if status == 429:
        return f"{descripcion}. Demasiados mensajes seguidos."
    if status == 409:
        return f"{descripcion}. Hay otro programa leyendo los mensajes de este bot."
    return f"HTTP {status}: {descripcion}"


def send_photo(
    token: str,
    chat_id: str,
    png: bytes,
    caption: str = "",
    sin_sonido: bool = False,
    botones: list[list[tuple[str, str]]] | None = None,
) -> bool:
    """Manda una imagen con su pie. Como send_message, no lanza excepciones."""
    return _mandar_archivo(
        PHOTO_URL.format(token=token),
        chat_id,
        {"photo": ("grafica.png", png, "image/png")},
        caption,
        sin_sonido,
        "la imagen",
        botones,
    )


def send_document(
    token: str,
    chat_id: str,
    contenido: bytes,
    nombre: str,
    caption: str = "",
    sin_sonido: bool = False,
) -> bool:
    """Manda un archivo adjunto, como el CSV de /exportar o la copia de /backup."""
    tipos = {"zip": "application/zip", "pdf": "application/pdf"}
    tipo = tipos.get(nombre.rsplit(".", 1)[-1], "text/csv")
    return _mandar_archivo(
        DOCUMENT_URL.format(token=token),
        chat_id,
        {"document": (nombre, contenido, tipo)},
        caption,
        sin_sonido,
        "el archivo",
        timeout=TIMEOUT_ARCHIVO,
    )


def descargar(token: str, file_id: str) -> bytes | None:
    """Lo que te han mandado al chat, como el CSV de /importar. None si falla."""
    # Primero hay que pedir dónde está; el file_id solo no vale para bajarlo.
    try:
        data = requests.get(
            GETFILE_URL.format(token=token),
            params={"file_id": file_id},
            timeout=TIMEOUT,
        ).json()
        ruta = data["result"]["file_path"] if data.get("ok") else None
        if not ruta:
            logger.error("Telegram no da el archivo: %s", data.get("description"))
            return None
        response = requests.get(
            FILE_URL.format(token=token, ruta=ruta), timeout=TIMEOUT_ARCHIVO
        )
    except (requests.RequestException, ValueError, KeyError, TypeError) as e:
        logger.error("No se pudo bajar el archivo: %s", e)
        return None
    if response.status_code != 200:
        logger.error("No se pudo bajar el archivo: HTTP %s", response.status_code)
        return None
    return response.content


def _mandar_archivo(
    url: str,
    chat_id: str,
    files: dict,
    caption: str,
    sin_sonido: bool,
    que: str,
    botones: list[list[tuple[str, str]]] | None = None,
    timeout: int = TIMEOUT,
) -> bool:
    caption = _recortar(caption, MAX_CAPTION)
    datos = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}
    if sin_sonido:
        datos["disable_notification"] = "true"
    if botones:
        # Con archivo va como formulario, y ahi el teclado tiene que ir en texto.
        datos["reply_markup"] = json.dumps(_teclado(botones))
    return _subir(url, datos, files, que, timeout)


def _subir(
    url: str, datos: dict, files: dict, que: str, timeout: int = TIMEOUT
) -> bool:
    try:
        response = requests.post(url, data=datos, files=files, timeout=timeout)
        data = response.json()
    except requests.RequestException as e:
        logger.error("Fallo el envio de %s a Telegram: %s", que, e)
        return False
    except ValueError:
        logger.error("Telegram devolvio algo que no es JSON")
        return False

    if not data.get("ok"):
        logger.error(
            "Telegram rechazo %s: %s", que, _explain(response.status_code, data)
        )
        return False
    return True


def _llamar(token: str, metodo: str, payload: dict) -> tuple[dict | None, str]:
    """(lo que devuelve Telegram, el error). Un solo intento, sin reintentos."""
    try:
        response = requests.post(
            METODO_URL.format(token=token, metodo=metodo),
            json=payload,
            timeout=TIMEOUT,
        )
        data = response.json()
    except (requests.RequestException, ValueError):
        return None, ""
    if not isinstance(data, dict) or not data.get("ok"):
        return None, _explain(response.status_code, data or {})
    return data, ""


@contextmanager
def escribiendo(token: str, chat_id: str):
    """Enseña "escribiendo…" arriba del chat mientras dura lo de dentro."""
    listo = threading.Event()

    def avisar() -> None:
        espera = ESPERA_ESCRIBIENDO
        while not listo.wait(espera):
            # Si falla da igual: es un adorno y la respuesta llega igual.
            _llamar(token, "sendChatAction", {"chat_id": chat_id, "action": "typing"})
            espera = REPITE_ESCRIBIENDO

    threading.Thread(target=avisar, daemon=True).start()
    try:
        yield
    finally:
        listo.set()


def enviar_con_id(token: str, chat_id: str, text: str) -> int | None:
    """Manda un mensaje sin sonido y devuelve su id, para editarlo luego."""
    payload = {
        "chat_id": chat_id,
        "text": _recortar(text, MAX_LENGTH),
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
        "disable_notification": True,
    }
    data, error = _llamar(token, "sendMessage", payload)
    if data is None:
        logger.error("No se pudo mandar el mensaje fijo: %s", error or "sin conexion")
        return None
    resultado = data.get("result")
    numero = resultado.get("message_id") if isinstance(resultado, dict) else None
    return numero if isinstance(numero, int) else None


def editar_mensaje(
    token: str,
    chat_id: str,
    message_id: int,
    text: str,
    botones: list[list[tuple[str, str]]] | None = None,
) -> str | None:
    """Cambia el texto de uno ya mandado. None si quedó; si no, el error.

    El error vacío es que Telegram ni contestó.
    """
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": _recortar(text, MAX_LENGTH),
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    # Al editar, los botones que no mandes desaparecen.
    if botones:
        payload["reply_markup"] = _teclado(botones)
    data, error = _llamar(token, "editMessageText", payload)
    # Si el texto no ha cambiado Telegram lo da por error, y no lo es.
    if data is not None or "message is not modified" in error:
        return None
    return error


def editar_foto(
    token: str,
    chat_id: str,
    message_id: int,
    png: bytes,
    caption: str = "",
    botones: list[list[tuple[str, str]]] | None = None,
) -> bool:
    """Cambia la imagen y el pie de una ya mandada."""
    media = {
        "type": "photo",
        "media": "attach://photo",
        "caption": _recortar(caption, MAX_CAPTION),
        "parse_mode": "HTML",
    }
    datos = {
        "chat_id": chat_id,
        "message_id": message_id,
        "media": json.dumps(media),
    }
    if botones:
        datos["reply_markup"] = json.dumps(_teclado(botones))
    return _subir(
        METODO_URL.format(token=token, metodo="editMessageMedia"),
        datos,
        {"photo": ("grafica.png", png, "image/png")},
        "la imagen",
    )


def enviar_encuesta(
    token: str,
    chat_id: str,
    pregunta: str,
    opciones: list[str],
    cierre: int,
    sin_sonido: bool = False,
) -> str | None:
    """Manda una encuesta que se cierra sola en `cierre` (segundos Unix).

    Devuelve su id, con el que luego llegan los votos. None si no salió.
    """
    payload = {
        "chat_id": chat_id,
        "question": pregunta,
        "options": [{"text": o} for o in opciones],
        # Anónima no nos diría quién ha votado, y no llegaría el voto.
        "is_anonymous": False,
        "close_date": cierre,
        "disable_notification": sin_sonido,
    }
    data, error = _llamar(token, "sendPoll", payload)
    if data is None:
        logger.error("No se pudo mandar la encuesta: %s", error or "sin conexion")
        return None
    resultado = data.get("result")
    encuesta = resultado.get("poll") if isinstance(resultado, dict) else None
    numero = encuesta.get("id") if isinstance(encuesta, dict) else None
    return str(numero) if numero else None


def fijar(token: str, chat_id: str, message_id: int) -> bool:
    """Lo ancla arriba del chat, sin avisar a nadie."""
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "disable_notification": True,
    }
    return _llamar(token, "pinChatMessage", payload)[0] is not None


def desfijar(token: str, chat_id: str, message_id: int) -> bool:
    payload = {"chat_id": chat_id, "message_id": message_id}
    return _llamar(token, "unpinChatMessage", payload)[0] is not None


def borrar_mensaje(token: str, chat_id: str, message_id: int) -> bool:
    """Telegram solo deja borrar los de menos de dos días."""
    payload = {"chat_id": chat_id, "message_id": message_id}
    return _llamar(token, "deleteMessage", payload)[0] is not None


def get_updates(token: str, offset: int | None, espera: int) -> list[dict]:
    """Recoge los mensajes nuevos. Si no hay, espera hasta `espera` segundos.

    Pedir con offset le dice a Telegram que los anteriores ya los tenemos.
    """
    params = {
        "timeout": espera,
        # poll_answer: los votos de /encuesta. Si no se pide, no llegan.
        "allowed_updates": (
            '["message", "edited_message", "callback_query", "inline_query", '
            '"poll_answer"]'
        ),
    }
    if offset is not None:
        params["offset"] = offset

    try:
        response = requests.get(
            UPDATES_URL.format(token=token), params=params, timeout=TIMEOUT + espera
        )
        data = response.json()
    except requests.RequestException as e:
        raise TelegramError(f"No se pudieron leer los mensajes: {e}") from e
    except ValueError as e:
        raise TelegramError("Telegram devolvio algo que no es JSON") from e

    if not data.get("ok"):
        raise TelegramError(_explain(response.status_code, data))

    return data.get("result", [])


def answer_callback(token: str, callback_id: str, texto: str = "") -> bool:
    """Le dice a Telegram que el boton ya se atendio, si no se queda cargando.

    El texto sale un momento encima del chat."""
    payload = {"callback_query_id": callback_id}
    if texto:
        payload["text"] = texto
    try:
        response = requests.post(
            ANSWER_URL.format(token=token),
            json=payload,
            timeout=TIMEOUT,
        )
        return bool(response.json().get("ok"))
    except (requests.RequestException, ValueError):
        return False


def answer_inline(token: str, query_id: str, tarjetas: list, cache: int) -> bool:
    """Las opciones que salen encima del teclado al escribir @tubot btc."""
    resultados = [
        {
            "type": "article",
            "id": t.coin_id,
            "title": t.titulo,
            "description": t.descripcion,
            "input_message_content": {"message_text": t.texto, "parse_mode": "HTML"},
        }
        for t in tarjetas
    ]
    # is_personal: lo que ve otro no tiene que salir de tu caché.
    payload = {
        "inline_query_id": query_id,
        "results": resultados,
        "cache_time": cache,
        "is_personal": True,
    }
    try:
        response = requests.post(
            INLINE_URL.format(token=token), json=payload, timeout=TIMEOUT
        )
        return bool(response.json().get("ok"))
    except (requests.RequestException, ValueError):
        return False


def nombre_bot(token: str) -> str | None:
    """El @ del bot, sin la arroba. None si Telegram no contesta."""
    data, _ = _llamar(token, "getMe", {})
    return ((data or {}).get("result") or {}).get("username")


def set_commands(token: str, comandos: dict[str, str]) -> bool:
    """Rellena el menu que sale al escribir "/" en el chat."""
    payload = {
        "commands": [
            {"command": nombre, "description": texto}
            for nombre, texto in comandos.items()
        ]
    }
    try:
        response = requests.post(
            COMMANDS_URL.format(token=token), json=payload, timeout=TIMEOUT
        )
        return bool(response.json().get("ok"))
    except (requests.RequestException, ValueError):
        return False


def escape(text: str) -> str:
    """Escapa el texto para que Telegram no lo confunda con etiquetas HTML."""
    return html.escape(str(text), quote=False)
