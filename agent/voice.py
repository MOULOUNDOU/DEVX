"""Transcription des messages vocaux, sans stockage du fichier audio."""

import logging
import wave
from io import BytesIO

import httpx

from config.ai import TRANSCRIPTIONS_URL, WHISPER_MODEL, valid_key

MAX_AUDIO_MB = 25
UNAVAILABLE = "Transcription indisponible. Réessayez ou écrivez votre message."
NO_SPEECH = "Aucune parole détectée. Vérifiez le micro et recommencez."
TOO_LARGE = "Le vocal dépasse 25 Mo. Enregistrez un message plus court."
logger = logging.getLogger(__name__)


class VoiceError(Exception):
    """Erreur présentable sans exposer la clé, le contenu ou la réponse brute."""


def transcribe(audio: bytes, *, api_key: str) -> str:
    if not valid_key(api_key):
        raise VoiceError(UNAVAILABLE)
    if len(audio) > MAX_AUDIO_MB * 1_000_000:
        raise VoiceError(TOO_LARGE)
    try:
        with wave.open(BytesIO(audio), "rb") as wav:
            if not wav.getnframes() or not any(wav.readframes(wav.getnframes())):
                raise VoiceError(NO_SPEECH)
    except (wave.Error, EOFError):
        raise VoiceError("Vocal illisible. Recommencez l’enregistrement.") from None

    try:
        response = httpx.post(
            TRANSCRIPTIONS_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            data={"model": WHISPER_MODEL, "response_format": "json"},
            files={"file": ("message.wav", audio, "audio/wav")},
            timeout=45,
            follow_redirects=False,
        )
        response.raise_for_status()
        result = response.json()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        logger.warning("Transcription Groq refusée · HTTP %s", status)
        if status == 429:
            raise VoiceError(
                "Limite de transcription atteinte. Réessayez plus tard."
            ) from None
        if status == 413:
            raise VoiceError(TOO_LARGE) from None
        raise VoiceError(UNAVAILABLE) from None
    except (httpx.RequestError, ValueError) as exc:
        logger.warning("Transcription Groq impossible · %s", type(exc).__name__)
        raise VoiceError(UNAVAILABLE) from None

    text = result.get("text") if isinstance(result, dict) else None
    if not isinstance(text, str):
        raise VoiceError(UNAVAILABLE)
    if not text.strip():
        raise VoiceError(NO_SPEECH)
    return text.strip()
