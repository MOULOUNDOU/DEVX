"""Navigation et bulles de la conversation DEVX."""

import re
from html import escape
from pathlib import Path

import streamlit as st

from components.branding import devx_logo_image, devx_logo_path
from components.chat_copy import copy_reply
from components.layout import go, link, progress, safe_label
from components.session import recent, settings, user
from components.ui import html
from models.project import Message, Project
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
    local = p and (p.local_step or p.local_plan)
    mode = (
        "Démo guidée"
        if p and p.demo
        else "OpenAI"
        if settings().connected and not local
        else "Mode local"
    )
    tag = "h1" if p else "strong"
    title = escape(p.name) if p else "Assistant DEVX"
    subtitle = ("Assistant DEVX · " if p else "") + mode
    with st.container(
        key="chat_header",
        horizontal=True,
        vertical_alignment="center",
        gap="xsmall",
        wrap=False,
    ):
        html(
            '<div class="talk-title">'
            + devx_logo_image("talk-mark", "", variant="mark")
            + f'<div><{tag} title="{title}">{title}</{tag}><small>{subtitle}</small></div></div>'
        )
        if st.button(
            "",
            icon=":material/history:",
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
    mode: str,
    disabled: bool = False,
    welcome: bool = False,
) -> str | None:
    with st.container(key="chat_box", gap=None):
        text = st.chat_input(
            placeholder,
            max_chars=6000,
            key=key,
            disabled=disabled,
            submit_mode="disable",
            height=86 if welcome else 68,
        )
        with st.container(
            key="chat_tools",
            horizontal=True,
            gap="xsmall",
            vertical_alignment="center",
            wrap=False,
        ):
            if welcome:
                with st.popover(
                    "Contexte",
                    icon=":material/add:",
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
            html(
                '<div class="talk-meta"><span>'
                + escape(mode)
                + '</span><span class="talk-keys">Maj + Entrée pour aller à la ligne</span></div>'
            )
    return text


def note(*, remote: bool) -> None:
    tip = (
        "Les messages et le contexte sont envoyés à OpenAI. Évitez les données sensibles."
        if remote
        else "Vos projets sont enregistrés sur ce poste."
        if user().id
        else "Mode invité · Sauvegardez le projet avant de quitter la page."
    )
    html('<div class="talk-foot">' + tip + "</div>")
