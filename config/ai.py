"""Fournisseurs autorisés. Les projets ne contiennent ni clé ni URL de serveur."""

from typing import Literal

Provider = Literal["openrouter", "openai"]
FREE_MODEL = "openrouter/free"
LABELS: dict[Provider, str] = {"openrouter": "OpenRouter gratuit", "openai": "OpenAI"}
ENDPOINTS: dict[Provider, str] = {
    "openrouter": "https://openrouter.ai/api/v1",
    "openai": "https://api.openai.com/v1",
}
KEY_NAMES: dict[Provider, str] = {
    "openrouter": "OPENROUTER_API_KEY",
    "openai": "AI_API_KEY",
}
