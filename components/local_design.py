"""Saisie du besoin hors ligne et aperçu du modèle initial."""

import streamlit as st

from components.session import save
from models.project import Project
from services.local_design import prepare

EXAMPLES = {
    "Gestion de stock": (
        "Suivre les quantités disponibles",
        "Magasinier",
        "Ajouter un article\nMettre à jour le stock",
        "articles",
        "reference, nom, quantite",
    ),
    "Gestion des étudiants": (
        "Centraliser les inscriptions",
        "Responsable de scolarité",
        "Inscrire un étudiant\nConsulter une inscription",
        "etudiants",
        "matricule, nom, prenom, filiere",
    ),
    "Gestion de rendez-vous": (
        "Organiser les créneaux disponibles",
        "Secrétaire",
        "Planifier un rendez-vous\nAnnuler un rendez-vous",
        "rendez_vous",
        "contact, date_prevue, statut",
    ),
}


def suggested_answer(p: Project) -> str:
    example = EXAMPLES.get(p.name)
    if not example:
        return ""
    problem, actors, goals, table, fields = example
    return {
        "problem": problem,
        "actors": actors,
        "objectives": goals,
        "table": f"{table}, {fields}",
    }.get(p.local_step, "")


def local_brief(p: Project):
    default = EXAMPLES.get(p.name, ("", "", "", "", ""))
    plan, need = p.local_plan, p.need
    source = (p.id, p.local_step)
    if st.session_state.get("_brief_source") != source:
        for key in ("problem", "actors", "goals", "rules", "table", "fields"):
            st.session_state.pop("local_" + key, None)
        st.session_state["_brief_source"] = source
    with st.expander(
        "Modifier la fiche" if plan else "Remplir toute la fiche",
        expanded=not (plan or p.local_step),
        icon=":material/edit_note:",
        key="chat_form_" + (p.local_step or "plan"),
    ):
        st.caption(
            "Sans IA, DEVX utilise vos réponses pour préparer une première version modifiable. Saisissez un acteur et une opération par ligne."
        )
        if need.entities:
            st.warning(
                "La fiche locale remplacera le plan proposé par l’IA par une première table. "
                "Vous pourrez ajouter d’autres tables et leurs relations dans le modèle de données."
            )
        with st.form("local_" + p.id, border=False):
            problem = st.text_input(
                "Problème à résoudre",
                need.problem or p.problem or default[0],
                max_chars=2000,
                key="local_problem",
            )
            a, b = st.columns(2)
            actors = a.text_area(
                "Acteurs",
                "\n".join(need.actors) or default[1],
                height=90,
                placeholder="Gestionnaire",
                key="local_actors",
            )
            goals = b.text_area(
                "Opérations attendues",
                "\n".join(need.objectives) or default[2],
                height=90,
                placeholder="Enregistrer une demande",
                key="local_goals",
            )
            rules = st.text_area(
                "Règles de gestion (facultatif)",
                "\n".join(need.rules),
                height=75,
                key="local_rules",
            )
            st.caption(
                "Première table · Noms sans espaces ni accents. Le champ id est ajouté automatiquement."
            )
            table = st.text_input(
                "Nom de la table",
                plan.table if plan else default[3],
                placeholder="demandes",
                max_chars=63,
                key="local_table",
            )
            fields = st.text_input(
                "Champs séparés par des virgules",
                ", ".join(plan.fields) if plan else default[4],
                placeholder="titre, description, statut",
                key="local_fields",
                max_chars=1600,
            )
            if need.confirmed:
                st.warning(
                    "Une modification de cette fiche retire les livrables précédents, y compris les tables ajoutées. Exportez le projet avant de continuer."
                )
            if st.form_submit_button(
                "Vérifier le résumé", type="primary", key="local_save"
            ):
                try:
                    prepare(p, problem, actors, goals, rules, table, fields)
                    save(p)
                    st.rerun()
                except ValueError:
                    st.error(
                        "Vérifiez le problème, les acteurs et les opérations (180 caractères par ligne). Donnez une table et des champs distincts, sans id, de 1 à 63 caractères."
                    )
