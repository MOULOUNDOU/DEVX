"""Shared branding assets used by the DEVX interface."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Literal

LogoVariant = Literal["light", "dark", "mark"]

_LOGO_FILES: dict[LogoVariant, str] = {
    "light": "devx-logo.png",
    "dark": "devx-logo-dark.png",
    "mark": "devx-mark.png",
}


def devx_logo_path(variant: LogoVariant = "light") -> Path:
    """Return the filesystem path for the requested DEVX logo asset."""
    filename = _LOGO_FILES.get(variant, _LOGO_FILES["light"])
    return Path(__file__).with_name(filename)


@lru_cache(maxsize=4)
def devx_logo_data_uri(variant: LogoVariant = "light") -> str:
    """Return a bundled DEVX logo variant as a cached PNG data URI."""
    encoded_logo = b64encode(devx_logo_path(variant).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded_logo}"


def devx_logo_image(
    class_name: str,
    alt: str = "Logo DEVX",
    *,
    variant: LogoVariant = "light",
) -> str:
    """Build an accessible image tag for a bundled DEVX logo variant."""
    return (
        f'<img class="{escape(class_name, quote=True)}" '
        f'src="{devx_logo_data_uri(variant)}" alt="{escape(alt, quote=True)}" '
        'decoding="async">'
    )
