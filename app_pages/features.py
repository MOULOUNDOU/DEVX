from html import escape

import streamlit as st
from pydantic import ValidationError

from components.layout import get_project, link, review, save
from components.needs import show_items
from components.ui import badge, html
from models.project import Feature, Priority
from services.project_service import update_feature

p = get_project("features")
if p.stale:
    st.warning(
        "Des fonctionnalités ont changé. Vérifiez le modèle de données pour actualiser le SQL."
    )
    link("data_model")
with st.container(horizontal=True, vertical_alignment="center"):
    search = (
        st.text_input(
            "Rechercher une fonctionnalité",
            type="search",
            icon=":material/search:",
            placeholder="Fonctionnalité ou acteur",
            live="300ms",
            key="feature_query",
            label_visibility="collapsed",
        )
        .strip()
        .casefold()
    )
    scope = st.segmented_control(
        "État de relecture",
        ["Toutes", "À relire", "Validées"],
        required=True,
        default="Toutes",
        key="feature_scope",
        label_visibility="collapsed",
        wrap=True,
    )
filtered = [
    f
    for f in p.features
    if search in (f.name + " " + f.actor + " " + f.description).casefold()
    and (scope == "Toutes" or f.validated == (scope == "Validées"))
]
if not filtered:
    st.info("Aucune fonctionnalité ne correspond à ces critères.")
for section, main in [("Principales", True), ("Secondaires", False)]:
    items = [f for f in filtered if (f.priority == "Haute") == main]
    if not items:
        continue
    st.header(f"{section} · {len(items)}", anchor=False)
    for f in items:
        with st.container(border=True, key="card_feature_" + f.id):
            html(
                f'<div class="devx-row"><span class="devx-card-title">{escape(f.id)} · {escape(f.name)}</span>'
                + badge(
                    "Validée" if f.validated else "À relire",
                    "green" if f.validated else "amber",
                )
                + "</div>"
                + '<div class="devx-card-copy">'
                + escape(f.description)
                + "</div>"
                + '<div class="devx-row-start">'
                + badge(f.actor)
                + badge("Priorité " + f.priority, "gray")
                + "</div>"
            )
            if f.objectives:
                show_items("Objectifs couverts", f.objectives)
            if f.rules:
                show_items("Règles associées", f.rules)
            with (
                st.expander("Modifier", icon=":material/edit:"),
                st.form(f"edit_{p.id}_{f.id}", border=False),
            ):
                name = st.text_input("Nom", f.name, max_chars=180)
                detail = st.text_area("Description", f.description, max_chars=2000)
                actor = st.selectbox(
                    "Acteur", p.need.actors, index=p.need.actors.index(f.actor)
                )
                priorities: list[Priority] = ["Haute", "Moyenne", "Basse"]
                priority = st.selectbox(
                    "Priorité", priorities, index=priorities.index(f.priority)
                )
                objectives = st.multiselect(
                    "Objectifs", p.need.objectives, default=f.objectives
                )
                rules = st.multiselect("Règles", p.need.rules, default=f.rules)
                st.caption(
                    "Les priorités hautes sont classées parmi les fonctionnalités principales. Une modification impose de revoir le modèle avant de régénérer le SQL."
                )
                if st.form_submit_button("Appliquer", type="primary"):
                    try:
                        update_feature(
                            p,
                            Feature(
                                id=f.id,
                                name=name,
                                description=detail,
                                actor=actor,
                                priority=priority,
                                rules=rules,
                                objectives=objectives,
                            ),
                        )
                        save(p)
                        st.rerun()
                    except ValidationError:
                        st.error(
                            "Vérifiez le nom et la description de la fonctionnalité."
                        )
                    except ValueError as exc:
                        st.error("La fonctionnalité reste inchangée.")
                        st.text(str(exc))
if len(filtered) == len(p.features):
    review(p, "features")
else:
    st.caption("Affichez toutes les fonctionnalités pour valider la liste complète.")
