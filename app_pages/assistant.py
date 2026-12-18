"""Conversation d'un seul projet. Chaque demande a un état d'attente explicite."""

import re
from html import escape

import streamlit as st

from components.branding import devx_logo_image, devx_logo_path
from components.layout import (
    EXAMPLES,
    current,
    go,
    link,
    progress,
    safe_label,
    save,
    start_demo,
)
from components.local_design import local_brief
from components.needs import summary
from components.session import begin, user
from components.session import settings as app_settings
from components.ui import html, notice
from services.project_service import process, queue

settings = app_settings()
p = current()

if not p:
    with st.container(border=True, key="hero"):
        html(
            '<div class="dx-intro">Assistant IA · DEVX</div>'
            '<h1 class="dx-hero-title">Transformez votre idée en un projet logiciel structuré.</h1>'
            '<div class="dx-hero-body">Choisissez un exemple ou décrivez votre idée en quelques mots.</div>'
        )
        with st.grid(columns=2, min_column_width=230):
            for i, name in enumerate(EXAMPLES):
                if st.button(
                    name,
                    key=f"ex_{i}",
                    icon=":material/arrow_outward:",
                    width="stretch",
                ):
                    if i == 0 and not settings.connected:
                        start_demo()
                    st.session_state.example = name
                    go("new_project")
        if not settings.connected:
            notice(
                "La bibliothèque propose une démo guidée. Les autres exemples préremplissent une fiche de conception locale, sans IA.",
                "info",
            )
        else:
            st.caption(
                "Les informations envoyées seront traitées par OpenAI. Évitez toute donnée sensible."
            )
        prompt = st.chat_input("Décrivez votre idée…", max_chars=6000, key="idea_chat")
        if prompt and prompt.strip():
            begin("", prompt)
            st.rerun()
    st.stop()

assert p is not None
manual = p.local_plan is not None or (
    not p.demo and not settings.connected and not p.need.confirmed and not p.pending
)
offline_view = not settings.connected and not p.demo and not manual
heading, action = st.columns([2, 1], vertical_alignment="center")
with heading:
    phase = (
        "Relecture"
        if p.sql
        else "Révision"
        if p.stale
        else "Confirmation"
        if p.need.ready
        else "Clarification"
    )
    html(
        '<div class="dx-assistant">'
        + devx_logo_image("mark", "DEVX", variant="mark")
        + "<div><h1>"
        + escape(p.name)
        + '</h1><div class="devx-card-copy">Assistant de conception · '
        + phase
        + "</div></div></div>"
    )
with action:
    if st.button(
        "Nouvelle conversation",
        icon=":material/add:",
        key="new_conversation",
        width="stretch",
        wrap=True,
    ):
        st.session_state.active = None
        st.rerun()

dialogue, side = st.columns([2.3, 1], gap="medium")
with dialogue, st.container(border=True, key="conversation"):
    with st.container(
        height="content"
        if manual and len(p.messages) < 4
        else (225 if len(p.messages) <= 2 else 345),
        autoscroll=not manual or len(p.messages) >= 4,
        border=False,
        key="thread_" + p.id,
    ):
        for message in p.messages:
            with st.chat_message(
                message.role,
                avatar=str(devx_logo_path("mark"))
                if message.role == "assistant"
                else None,
            ):
                if message.role == "user":
                    st.text(message.content)
                else:
                    # Désactiver les ressources embarquées, liens et diagrammes non contrôlés.
                    plain = message.content.replace("[", "&#91;").replace("<", "&lt;")
                    plain = re.sub(
                        r"(?im)^([ \t]*[`~]{3,})\s*mermaid", r"\1text", plain
                    )
                    st.markdown(plain)
        if p.pending and not p.failure:
            with st.chat_message("assistant", avatar=str(devx_logo_path("mark"))):
                stream = st.empty()
                chunks = []

                def delta(text: str):
                    chunks.append(text)
                    stream.text("".join(chunks))

                with st.spinner(
                    "Génération et vérification…"
                    if p.pending == "confirm"
                    else "Analyse du besoin…"
                ):
                    save(process(p, settings, delta))
            st.rerun()
    if manual and not p.pending:
        local_brief(p)
    if p.failure:
        st.error(p.failure)
        with st.container(horizontal=True):
            if st.button("Réessayer", key="retry", icon=":material/refresh:"):
                p.failure = ""
                st.rerun()
            if st.button("Annuler la demande", key="cancel"):
                p.pending = p.failure = ""
                save(p)
                st.rerun()
            if not settings.connected and st.button("Lancer la démo", key="rescue"):
                start_demo()
    elif p.need.ready and not p.need.confirmed:
        with st.expander("Résumé à confirmer", expanded=True):
            summary(p)
        if st.button(
            "Confirmer et générer",
            key="confirm",
            type="primary",
            icon=":material/check_circle:",
            width="stretch",
        ):
            queue(p, confirm=True)
            save(p)
            st.rerun()
    elif p.suggestions and not p.need.confirmed and not manual:
        html('<div class="dx-section">Réponses proposées</div>')
        for i, option in enumerate(p.suggestions[:4]):
            if st.button(
                safe_label(option),
                width="stretch",
                key=f"choice_{p.id}_{len(p.messages)}_{i}",
            ):
                queue(p, option)
                save(p)
                st.rerun()
    elif p.sql and st.button(
        "Consulter les livrables",
        type="primary",
        key="show_outputs",
        icon=":material/arrow_forward:",
        icon_position="right",
    ):
        go("summary")
    if p.messages and p.messages[-1].role == "assistant":
        with st.expander("Copier la dernière réponse", icon=":material/content_copy:"):
            st.code(p.messages[-1].content, language=None, wrap_lines=True)
    if offline_view:
        st.caption(
            "Ce projet utilise le mode IA. Les livrables restent consultables hors connexion."
        )
        link("help", "Activer le mode IA")
    elif not manual:
        if settings.connected and not p.demo:
            st.caption("La conversation et le contexte utile sont transmis à OpenAI.")
        prompt = st.chat_input(
            "Votre réponse ou une correction…",
            key="reply_" + p.id,
            max_chars=6000,
            disabled=bool(p.pending),
            submit_mode="disable",
        )
        if prompt:
            try:
                queue(p, prompt)
                save(p)
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    st.caption(
        "Relisez les résultats avant utilisation. "
        + (
            "Modifications enregistrées sur ce poste."
            if user().id
            else "Exportez votre projet avant de quitter cet onglet."
        )
    )
with side:
    with st.expander("Progression du projet", expanded=True, key="progress_panel"):
        progress(p)
    link("projects", "Gérer mes projets")
