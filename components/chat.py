"""Espace de discussion DEVX, historique et saisie des messages."""

import re
from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st

from agent.voice import MAX_AUDIO_MB, VoiceError, transcribe
from components.branding import devx_logo_path
from components.chat_copy import copy_reply
from components.layout import go, link, progress, safe_label
from components.session import recent, user
from components.ui import html
from models.project import Message, Project
from services.project_service import Settings
from services.storage_service import export_project


def _transcript(p: Project) -> str:
    parts = [p.name]
    for m in p.messages:
        who = "Vous" if m.role == "user" else "DEVX"
        parts.append(f"{who} · {m.created_at.astimezone():%d/%m/%Y %H:%M}\n{m.content}")
    return "\n\n".join(parts) + "\n"


@st.dialog("Conversations")
def conversations():
    search = (
        st.text_input(
            "Rechercher une conversation",
            placeholder="Nom du projet ou extrait d’un message",
            icon=":material/search:",
            key="chat_search",
            live="250ms",
        )
        .strip()
        .casefold()
    )
    available = [
        item
        for item in recent()
        if search in item.name.casefold()
        or any(search in m.content.casefold() for m in item.messages)
    ]
    if not available:
        st.caption(
            "Aucun résultat pour cette recherche."
            if search
            else "Votre première discussion apparaîtra ici."
        )
    with st.container(gap="xxsmall"):
        for item in available[:12]:
            active = item.id == st.session_state.active
            if st.button(
                safe_label(item.name),
                icon=":material/check:" if active else ":material/chat_bubble_outline:",
                key="chat_open_" + item.id,
                type="tertiary",
                width="stretch",
                wrap=False,
                help=f"{len(item.messages)} messages · {item.updated_at.astimezone():%d/%m/%Y à %H:%M}",
            ):
                st.session_state.active = item.id
                st.rerun()
    link("history", "Voir tout l’historique")


def conversation_header(p: Project | None) -> None:
    st.html(Path(__file__).with_name("chat.css"))
    tag = "h1" if p else "strong"
    title = escape(p.name) if p else "Assistant DEVX"
    with st.container(
        key="chat_header",
        horizontal=True,
        vertical_alignment="center",
        gap="xsmall",
        wrap=False,
    ):
        html(
            '<div class="talk-title">'
            f'<div><{tag} title="{title}">{title}</{tag}></div></div>'
        )
        if st.button(
            "",
            icon=":material/search:",
            type="tertiary",
            key="chat_history",
            help="Rechercher une conversation",
        ):
            conversations()
        if p:
            if st.button(
                "",
                icon=":material/edit_square:",
                type="tertiary",
                key="new_conversation",
                help="Nouvelle conversation",
            ):
                st.session_state.active = None
                st.rerun()
            with st.popover(
                f"Livrables {p.progress // 20}/5",
                icon=":material/folder_open:",
                key="chat_outputs",
            ):
                progress(p)
                st.download_button(
                    "Télécharger la conversation",
                    _transcript(p),
                    file_name=f"conversation-{p.id[:8]}.txt",
                    mime="text/plain",
                    icon=":material/download:",
                    key="download_chat",
                    width="stretch",
                    on_click="ignore",
                )
                st.download_button(
                    "Sauvegarder le projet",
                    export_project(p),
                    file_name=f"projet-{p.id[:8]}.devx.json",
                    mime="application/json",
                    icon=":material/save_alt:",
                    key="backup_chat",
                    width="stretch",
                    on_click="ignore",
                )
                link("projects", "Gérer mes projets")
        with st.container(width="content", key="chat_identity"):
            if st.button(user().initials, help="Mon profil", key="top_profile"):
                go("profile")


def introduction() -> None:
    """Ruban vectoriel décoratif, sans ressource externe."""
    strands = "".join(
        f'<path d="M 4 {42 + i / 3} C 32 {42 - i}, 33 {-19 + i * 3}, 76 {39 + i / 2} '
        f'S 121 {103 - i * 4}, 156 {37 - i / 3}"/>'
        for i in range(24)
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 84" fill="none">'
        '<defs><linearGradient id="devx-wave">'
        '<stop stop-color="#18b9bb"/><stop offset=".48" stop-color="#1264da"/>'
        '<stop offset="1" stop-color="#7254de"/></linearGradient></defs>'
        '<g stroke="url(#devx-wave)" stroke-width="1.35" stroke-linecap="round">'
        + strands
        + "</g></svg>"
    )
    data = b64encode(svg.encode()).decode("ascii")
    html(
        f'<div class="talk-intro"><img alt="" src="data:image/svg+xml;base64,{data}">'
        "<h1>Que souhaitez‑vous créer ?</h1>"
        "<p>De votre idée au script SQL, construisons votre application étape par étape.</p>"
        "</div>"
    )


def safe_markdown(text: str) -> str:
    """Conserver les listes, tableaux et blocs de code sans charger de contenu distant."""
    plain = text.replace("[", "&#91;").replace("<", "&lt;")
    plain = re.sub(r"(?im)^([ \t]*[\x60~]{3,})[ \t]*mermaid", r"\1text", plain)
    return re.sub(r"(?m)^#{1,2}(?= )", "###", plain)


def message(m: Message, p: Project, index: int, *, reuse: bool) -> None:
    clock = m.created_at.astimezone()
    mid = f"{p.id}_{index}"
    if m.role == "user":
        with st.container(key="chat_sent_" + mid, gap=None):
            html(
                f'<div class="talk-sent" role="group" aria-label="Votre message" '
                f'title="Vous · {clock:%d/%m/%Y à %H:%M}">{escape(m.content)}</div>'
            )
            if reuse and st.button(
                "Réutiliser",
                icon=":material/edit:",
                type="tertiary",
                key="reuse_" + mid,
                help="Reprendre ce texte dans la zone de saisie sans modifier l’historique",
            ):
                st.session_state["reply_" + p.id] = m.content
        return

    with (
        st.container(key="chat_received_" + mid, gap=None),
        st.chat_message("assistant", avatar=str(devx_logo_path("mark"))),
    ):
        html(
            '<div class="talk-author">DEVX'
            f'<time datetime="{clock.isoformat()}" title="{clock:%d/%m/%Y}">{clock:%H:%M}</time></div>'
        )
        st.markdown(safe_markdown(m.content), anchors=False)
        copy_reply(m.content, key="copy_reply_" + mid)


def composer(
    *,
    key: str,
    placeholder: str,
    mode: str = "",
    disabled: bool = False,
    welcome: bool = False,
    voice: Settings | None = None,
) -> str | None:
    can_record = voice is not None and voice.connected
    error_key = "voice_error_" + key
    if failure := st.session_state.pop(error_key, None):
        draft, reason = failure
        st.session_state[key] = draft
        st.error(reason)
    with st.container(key="chat_box", gap=None):
        submission = st.chat_input(
            placeholder,
            max_chars=6000,
            accept_audio=can_record,
            max_upload_size=MAX_AUDIO_MB,
            key=key,
            disabled=disabled,
            submit_mode="disable",
        )
        with st.container(
            key="chat_tools",
            horizontal=True,
            gap="xsmall",
            vertical_alignment="center",
            wrap=False,
        ):
            if welcome:
                has_context = bool(
                    st.session_state.get("chat_notes")
                    or st.session_state.get("chat_name")
                )
                with st.popover(
                    "Contexte",
                    icon=":material/check_circle:" if has_context else ":material/add:",
                    key="chat_context",
                    type="tertiary",
                ):
                    st.text_input(
                        "Nom du projet (facultatif)", key="chat_name", max_chars=90
                    )
                    st.text_area(
                        "Précisions à joindre à l’idée",
                        key="chat_notes",
                        max_chars=2000,
                        placeholder="Équipe, contraintes, environnement…",
                    )
                    st.caption("Ces détails seront ajoutés à votre prochain projet.")
            if mode:
                html(f'<div class="talk-meta">{escape(mode)}</div>')
    if disabled or submission is None:
        return None
    if isinstance(submission, str):
        return submission
    if submission.audio is None:
        return submission.text
    if not voice or not voice.connected:
        return None
    try:
        with st.spinner("Transcription du vocal…"):
            transcript = transcribe(submission.audio.getvalue(), api_key=voice.key)
        prompt = "\n".join(filter(None, (submission.text.strip(), transcript)))
        if len(prompt) > 6000:
            raise VoiceError(
                "Le message dépasse 6 000 caractères. Raccourcissez le vocal ou le texte."
            )
        return prompt
    except VoiceError as exc:
        # Restaurer le texte au prochain rendu, sans renvoyer le vocal.
        st.session_state[error_key] = (submission.text, str(exc))
        st.rerun()


def note(*, remote: bool) -> None:
    tip = (
        "Un service externe transcrit vos vocaux et traite vos messages et le contexte du projet. Évitez les données sensibles."
        if remote
        else "Téléchargez votre projet avant de quitter le mode invité."
        if not user().id
        else ""
    )
    if tip:
        html('<div class="talk-foot">' + tip + "</div>")
