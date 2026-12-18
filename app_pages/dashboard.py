from html import escape

import streamlit as st

from components.auth import artwork
from components.icons import svg_icon
from components.layout import go, start_demo
from components.projects import project_card
from components.session import current, recent, user
from components.ui import html, stat_card

projects = recent()
active = current()
person = user()
title = f"Bonjour, {escape(person.first)}" if person.id else "Bienvenue sur DEVX"
description = (
    "Retrouvez vos projets, suivez les validations et reprenez la conception là où vous l’avez laissée."
    if projects
    else "Décrivez une application ou explorez la démo guidée pour créer vos cinq premiers livrables."
)
with st.container(border=True, key="hero"):
    left, right = st.columns([1.9, 1], vertical_alignment="center", gap="small")
    with left:
        html(
            '<div class="dx-welcome"><div class="dx-intro">Tableau de bord</div>'
            f'<h1 class="dx-hero-title">{title}</h1>'
            f'<div class="dx-hero-body">{description}</div></div>'
        )
        with st.container(horizontal=True, vertical_alignment="center", gap="xsmall"):
            if st.button(
                "Nouveau projet", type="primary", icon=":material/add:", key="create"
            ):
                go("new_project")
            if st.button("Lancer la démo", icon=":material/play_arrow:", key="demo"):
                start_demo()
        if active:
            if st.button(
                "Reprendre le projet actif",
                icon=":material/arrow_forward:",
                icon_position="right",
                type="tertiary",
            ):
                go("assistant")
        else:
            html(
                '<div class="devx-card-kicker">Démo de bibliothèque universitaire · Sans appel à une IA</div>'
            )
    with right:
        html('<div class="dx-dashboard-art">' + artwork() + "</div>")

with st.grid(columns=4, min_column_width=132, gap="small"):
    stat_card("Mes projets", str(len(projects)), icon="folder")
    stat_card(
        "En cours",
        str(sum(p.progress < 100 for p in projects)),
        icon="clock",
        tone="amber",
    )
    stat_card(
        "Dossiers complets",
        str(sum(p.progress == 100 for p in projects)),
        icon="check-circle",
        tone="green",
    )
    stat_card(
        "Livrables prêts", str(sum(p.progress // 20 for p in projects)), icon="layers"
    )

with st.container(
    horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
):
    st.header("Projets récents", anchor=False)
    if st.button(
        "Tous les projets",
        icon=":material/arrow_forward:",
        icon_position="right",
        type="tertiary",
        key="all_projects",
    ):
        go("projects")
if projects:
    with st.grid(columns=min(3, len(projects)), min_column_width=270):
        for project in projects[:3]:
            project_card(project)
else:
    with (
        st.container(border=True, key="panel_empty"),
        st.container(horizontal=True, vertical_alignment="center", gap="medium"),
    ):
        html(
            '<div class="devx-row-start"><i class="dx-feature-icon">'
            + svg_icon("folder", 23)
            + '</i><div><div class="devx-card-title">Aucun projet pour le moment</div>'
            '<div class="devx-card-copy">Votre premier projet apparaîtra ici. Vous pouvez aussi importer une sauvegarde DEVX.</div></div></div>'
        )
        if st.button("Importer un projet", icon=":material/upload:", key="import_home"):
            st.session_state.show_import = True
            go("projects")
if not person.id:
    st.caption(
        "Mode invité · Exportez vos projets avant d’actualiser ou de fermer cet onglet."
    )
