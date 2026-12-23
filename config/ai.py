"""Configuration de Groq. Les projets ne peuvent pas changer le serveur."""

RESPONSES_URL = "https://api.groq.com/openai/v1/responses"
TRANSCRIPTIONS_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
WHISPER_MODEL = "whisper-large-v3-turbo"
DEFAULT_MODEL = "openai/gpt-oss-20b"


def valid_key(key: str) -> bool:
    return (
        key.startswith("gsk_")
        and len(key) > 4
        and key.isascii()
        and key.isprintable()
        and " " not in key
    )
