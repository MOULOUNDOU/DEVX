"""Small HTML helpers used to keep screens visually consistent."""

from html import escape

import streamlit as st

from components.icons import svg_icon


def html(markup: str) -> None:
    st.html(markup)


def card(
    title: str | None = None,
    body: str | None = None,
    *,
    content: str = "",
    klass: str = "",
) -> None:
    title_html = f'<div class="devx-card-title">{escape(title)}</div>' if title else ""
    body_html = f'<div class="devx-card-copy">{escape(body)}</div>' if body else ""
    html(
        f'<section class="devx-card {escape(klass)}">{title_html}{body_html}{content}</section>'
    )


def section_title(
    title: str, description: str | None = None, kicker: str | None = None
) -> None:
    kicker_html = f'<div class="devx-eyebrow">{escape(kicker)}</div>' if kicker else ""
    desc_html = (
        f'<div class="devx-subtitle">{escape(description)}</div>' if description else ""
    )
    html(
        f'<div class="devx-page-heading">{kicker_html}<h1>{escape(title)}</h1>{desc_html}</div>'
    )


def badge(label: str, tone: str = "blue") -> str:
    tones = {"blue", "green", "amber", "red", "gray"}
    selected = tone if tone in tones else "gray"
    return f'<span class="devx-badge devx-badge-{selected}">{escape(label)}</span>'


def stat_card(
    label: str,
    value: str,
    note: str = "",
    *,
    icon: str = "folder",
    tone: str = "blue",
    compact: bool = False,
) -> None:
    note_html = f'<div class="devx-stat-note">{escape(note)}</div>' if note else ""
    size = "20px" if compact else "36px"
    html(
        '<div class="devx-card devx-stat-card">'
        f'<div class="devx-row"><div class="devx-stat-label">{escape(label)}</div>'
        f'<span class="devx-stat-indicator is-{escape(tone)}">{svg_icon(icon, 18)}</span></div>'
        f'<div class="devx-stat-value" style="font-size:{size}">{escape(value)}</div>{note_html}</div>'
    )


def progress_bar(value: int, label: str = "Progression") -> None:
    safe_value = max(0, min(100, int(value)))
    html(
        f'<div class="devx-row"><span class="devx-card-kicker">{escape(label)}</span>'
        f'<span class="devx-card-kicker">{safe_value}%</span></div>'
        f'<div class="devx-project-progress-wide" aria-label="{safe_value}% {escape(label)}">'
        f'<span style="width:{safe_value}%"></span></div>'
    )


def divider_label(text: str) -> None:
    html(f'<div class="devx-nav-label" style="margin:18px 0 8px">{escape(text)}</div>')


def notice(message: str, tone: str = "info") -> None:
    klass = "devx-note" if tone == "warning" else "devx-info"
    icon_name = "alert" if tone == "warning" else "shield-check"
    html(
        f'<div class="{klass}">{svg_icon(icon_name, 18)}<span>{escape(message)}</span></div>'
    )
