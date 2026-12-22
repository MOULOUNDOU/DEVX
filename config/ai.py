"""Configuration de Grok. Les projets ne peuvent pas changer le serveur."""

RESPONSES_URL = "https://api.grok.com/v1/responses"
DEFAULT_MODEL = "grok-4.7"


def valid_key(key: str) -> bool:
    return (
        key.startswith("xai-")
        and len(key) > 4
        and key.isascii()
        and key.isprintable()
        and " " not in key
    )
