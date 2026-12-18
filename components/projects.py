"""Cartes de projet et actions de session."""

from html import escape

import streamlit as st

from components.layout import go, save, tone
from components.session import remove_project
from components.ui import badge, html, progress_bar
from models.project import Project, now
from services.storage_service import export_project


@st.dialog("Supprimer ce projet ?")
def remove(p: Project):
    st.text(p.name)
    st.write(
        "Cette action efface la conversation et les livrables du projet. Les sauvegardes téléchargées restent sur votre appareil."
    )
    if st.button("Supprimer définitivement", type="primary", key="delete_yes"):
        remove_project(p)
        st.rerun()
    if st.button("Annuler"):
        st.rerun()


@st.dialog("Renommer le projet")
def rename(p: Project):
    with st.form("rename"):
        name = st.text_input("Nom du projet", p.name, max_chars=90)
        if st.form_submit_button("Enregistrer", type="primary"):
            if not name.strip() or len(name) > 90:
                st.error("Renseignez un nom de 1 à 90 caractères.")
            else:
                p.name = name.strip()
                p.updated_at = now()
                save(p, activate=False)
                st.rerun()


def project_card(p: Project, *, manage: bool = False):
    with st.container(border=True, key="card_" + p.id, height="stretch"):
        desc = p.description if len(p.description) <= 132 else p.description[:130] + "…"
        html(
            f'<div class="devx-row"><div class="devx-card-title">{escape(p.name)}</div>'
            f'{badge(p.status, tone(p.status))}</div><div class="devx-card-kicker">'
            f"{'Démo guidée' if p.demo else 'Projet'} · {p.updated_at:%d/%m/%Y à %H:%M} UTC</div>"
            f'<div class="devx-card-copy">{escape(desc)}</div>'
        )
        st.space("stretch")
        progress_bar(p.progress, f"{p.progress // 20} sur 5 livrables")
        with st.container(horizontal=True, vertical_alignment="center", gap="xxsmall"):
            if st.button(
                "Ouvrir",
                type="primary",
                key="open_" + p.id,
                icon=":material/arrow_forward:",
                icon_position="right",
            ):
                st.session_state.active = p.id
                go("assistant")
            if manage:
                st.download_button(
                    "Exporter",
                    export_project(p),
                    file_name=f"projet-{p.id[:8]}.devx.json",
                    mime="application/json",
                    key="save_" + p.id,
                    icon=":material/download:",
                    on_click="ignore",
                )
                if st.button(
                    "", icon=":material/edit:", key="rename_" + p.id, help="Renommer"
                ):
                    rename(p)
                if st.button(
                    "", icon=":material/delete:", key="del_" + p.id, help="Supprimer"
                ):
                    remove(p)
