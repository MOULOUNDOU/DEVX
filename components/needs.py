"""Consultation et révision du besoin de référence."""

from html import escape

import streamlit as st

from components.session import save
from components.ui import html
from models.project import Need, Project, now
from services.exports import FIELDS
from tools.requirements import analyser_besoin


def show_items(title: str, items: list[str]):
    body = "".join("<li>" + escape(v) + "</li>" for v in items)
    html(
        '<div class="dx-content"><strong>'
        + escape(title)
        + "</strong>"
        + (
            "<ul>" + body + "</ul>"
            if body
            else '<div class="devx-card-copy">Aucun élément précisé.</div>'
        )
        + "</div>"
    )


def summary(p: Project):
    if p.need.entities:
        show_items(
            "Tables, champs et liens proposés", [e.label() for e in p.need.entities]
        )
    for attr, name in FIELDS.items():
        val = getattr(p.need, attr)
        if val:
            show_items(name, val if isinstance(val, list) else [val])


def edit_need(p: Project):
    if p.local_plan or p.local_step:
        st.caption(
            "Modifiez la fiche de conception dans l’assistant pour revoir le besoin."
        )
        return
    if p.demo:
        st.caption(
            "Pour réviser la démo, indiquez une autre durée ou un autre quota dans la conversation."
        )
        return
    if p.need.entities:
        st.caption(
            "Pour modifier les tables, les champs ou leurs relations, précisez votre correction dans la conversation."
        )
    with st.expander("Modifier le besoin", icon=":material/edit:"):
        st.caption(
            "Un élément par ligne. Chaque modification retire les livrables dépendants et demande une nouvelle confirmation. Sauvegardez votre projet avant de modifier."
        )
        with st.form("revise_" + p.id):
            changes: dict[str, object] = {"entities": p.need.entities}
            for attr, name in FIELDS.items():
                v = getattr(p.need, attr)
                raw = st.text_area(
                    name, value=v if attr == "problem" else "\n".join(v), height=90
                )
                changes[attr] = (
                    raw.strip()
                    if attr == "problem"
                    else [item.strip() for item in raw.splitlines() if item.strip()]
                )
            if st.form_submit_button("Enregistrer et revoir le résumé", type="primary"):
                try:
                    need = analyser_besoin(
                        p.description, p.messages, Need.model_validate(changes)
                    )
                    p.revise(need)
                    p.suggestions = []
                    p.pending = p.failure = ""
                    p.updated_at = now()
                    save(p)
                    st.rerun()
                except ValueError:
                    st.error("Vérifiez les valeurs et la longueur des champs.")
