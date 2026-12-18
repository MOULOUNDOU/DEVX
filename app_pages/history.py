from html import escape

import streamlit as st

from components.layout import go, safe_label
from components.session import recent
from components.ui import badge, html, section_title

section_title(
    "Historique", "Recherchez un message ou reprenez la conversation d’un projet."
)
projects = {p.id: p for p in recent()}
if not projects:
    with st.container(border=True, key="panel_no_history"):
        st.header("Pas encore d’échanges", icon=":material/forum:", anchor=False)
        st.caption("Les messages de chaque projet s’afficheront ici.")
        if st.button("Ouvrir l’assistant", type="primary", key="open_chat"):
            go("assistant")
else:
    with st.container(horizontal=True, vertical_alignment="bottom"):
        selected = st.selectbox(
            "Projet",
            ["", *projects],
            key="history_project",
            format_func=lambda i: (
                safe_label(projects[i].name) if i else "Tous les projets"
            ),
        )
        query = (
            st.text_input(
                "Rechercher dans les messages",
                type="search",
                icon=":material/search:",
                placeholder="Mot ou expression",
                key="history_query",
                live="300ms",
            )
            .strip()
            .casefold()
        )
    entries = sorted(
        [
            (msg.created_at, p.id, i, msg)
            for p in projects.values()
            if not selected or p.id == selected
            for i, msg in enumerate(p.messages)
            if query in msg.content.casefold()
        ],
        reverse=True,
    )
    if not entries:
        st.info("Aucun message ne correspond à votre recherche.")
    page = (
        st.pagination((len(entries) + 9) // 10, key="history_page")
        if len(entries) > 10
        else 1
    )
    for dt, pid, index, msg in entries[10 * (page - 1) : 10 * page]:
        p = projects[pid]
        who = "Vous" if msg.role == "user" else ("DEVX · Démo" if p.demo else "DEVX")
        with st.container(border=True, key=f"panel_event_{pid}_{index}", gap="xsmall"):
            with st.container(horizontal=True, vertical_alignment="center"):
                html(
                    f'<div class="devx-row-start">{badge(who, "gray" if msg.role == "user" else "blue")}'
                    f'<strong>{escape(p.name)}</strong><span class="devx-card-kicker">{dt:%d/%m/%Y à %H:%M} UTC</span></div>'
                )
                if st.button(
                    "Reprendre",
                    type="tertiary",
                    key=f"resume_{pid}_{index}",
                    icon=":material/chat_bubble:",
                ):
                    st.session_state.active = pid
                    go("assistant")
            html(
                f'<div class="dx-content">{escape(msg.content[:320].replace("**", ""))}{"…" if len(msg.content) > 320 else ""}</div>'
            )
            if len(msg.content) > 320:
                with st.expander("Lire le message entier"):
                    st.text(msg.content)
