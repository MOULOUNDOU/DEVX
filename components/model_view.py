"""Lecture des entités et des relations du projet actif."""

from pathlib import Path

import streamlit as st

from models.database_schema import Database
from tools.database import associations
from tools.model_diagrams import model_dot


def model_view(db: Database, *, conceptual: bool, stale: bool) -> None:
    view = "mcd" if conceptual else "schema"
    title = "Modèle conceptuel de données" if conceptual else "Schéma relationnel"
    links = associations(db)
    st.html(Path(__file__).with_name("model_view.css"))
    with st.container(key="dx_model", border=True, gap="small"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            with st.container(gap="xsmall"):
                st.header(title, anchor=False)
                st.caption(
                    "L’identifiant est souligné. Les associations figurent en vert."
                    if conceptual
                    else "PK · Clé primaire　 FK · Clé étrangère　 UK · Unicité"
                )
            if len(db.tables) > 1:
                focus = st.selectbox(
                    "Centrer sur une entité" if conceptual else "Centrer sur une table",
                    ["", *(t.name for t in db.tables)],
                    format_func=lambda name: name or "Vue d’ensemble",
                    key=f"focus_{view}",
                    width=205,
                    label_visibility="collapsed",
                )
            else:
                focus = ""
            actual = len(db.tables) > 1 and st.toggle(
                "Taille réelle",
                key=f"actual_size_{view}",
                help="Faites défiler le diagramme pour lire les grands modèles.",
            )
            dot = model_dot(db, conceptual=conceptual, focus=focus)
            st.download_button(
                "Exporter le MCD" if conceptual else "Exporter le schéma",
                dot,
                file_name=f"{view}.dot",
                mime="text/vnd.graphviz",
                icon=":material/download:",
                key=f"download_{view}",
                help="Source Graphviz (.dot) de la vue affichée",
                disabled=stale,
                on_click="ignore",
            )
        if focus:
            links = [a for a in links if focus in (a.source, a.target)]
        size = "single" if not links and (focus or len(db.tables) == 1) else view
        if actual:
            size = "actual"
        with st.container(key=f"model_canvas_{size}"):
            st.graphviz_chart(
                dot,
                width="stretch",
                alt=f"{title} · {focus or 'Vue d’ensemble'}. "
                + (
                    "Les relations sont détaillées sous le diagramme."
                    if links
                    else "Aucune relation."
                ),
            )
        if links:
            st.caption(
                "0,1 · Au plus une fois　　 1,1 · Exactement une fois　　 0,N · Zéro à plusieurs fois"
                if conceptual
                else "Chaque flèche relie une clé étrangère à la colonne qu’elle référence."
            )
        else:
            st.caption(
                "Aucune association dans cette vue. Ajoutez une référence dans Modifier pour relier deux tables."
            )

    if conceptual:
        st.caption(
            "Ce MCD est déduit des tables et des contraintes. Vérifiez les rôles et les cardinalités avec vos règles métier."
        )
    if links:
        with st.expander(
            f"Relations et cardinalités ({len(links)})", icon=":material/account_tree:"
        ):
            st.dataframe(
                [
                    {
                        "Entité source": a.source,
                        "Participation source": a.source_card,
                        "Association": a.role,
                        "Participation cible": a.target_card,
                        "Entité cible": a.target,
                    }
                    if conceptual
                    else {
                        "Clé étrangère": f"{a.source}.{a.field}",
                        "Référence": f"{a.target}.{a.target_field}",
                        "Cibles par ligne": a.source_card,
                        "Lignes par cible": a.target_card,
                    }
                    for a in links
                ],
                hide_index=True,
                alt="Participation minimale et maximale des entités pour chaque association de la vue.",
            )
