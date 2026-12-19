import streamlit as st

from components.layout import EXAMPLES, go, link, start_demo
from components.session import begin, settings
from components.ui import section_title

section_title(
    "Nouveau projet",
    "Commencez par décrire votre idée. Vous pourrez l’affiner avant de générer vos livrables.",
)
config = settings()
example = st.session_state.pop("example", None)
if example:
    st.session_state["idea"] = EXAMPLES[example]
    st.session_state["project_title"] = example

form, help_panel = st.columns([1.8, 1], gap="medium")
with form, st.container(border=True, key="panel_start"):
    st.header("Informations générales", anchor=False)
    with st.form("creation", border=False):
        name = st.text_input(
            "Nom du projet (facultatif)",
            placeholder="Ex. Bibliothèque du campus",
            key="project_title",
            max_chars=90,
        )
        idea = st.text_area(
            "Votre idée",
            placeholder="Je souhaite créer une application pour…",
            key="idea",
            max_chars=6000,
            height=135,
        )
        with st.expander("Préciser le problème et le contexte"):
            problem = st.text_area("Problème à résoudre (facultatif)", max_chars=2000)
            context = st.text_area("Contexte (facultatif)", max_chars=2000)
        if config.connected:
            st.caption(
                f"Ouvrir l’assistant transmet votre idée et vos précisions via {config.label}. "
                "Choisissez le mode local pour les garder sur ce poste."
            )
        else:
            st.caption(
                "Mode local · Complétez une fiche de conception. Pour une bibliothèque, le scénario guidé s’ouvrira automatiquement."
            )
        submit = st.form_submit_button(
            "Ouvrir l’assistant",
            icon=":material/arrow_forward:",
            icon_position="right",
            type="primary",
            key="create_project",
        )
        local = config.connected and st.form_submit_button(
            "Continuer sans IA", key="create_local", icon=":material/computer:"
        )
        if submit or local:
            try:
                begin(name, idea, problem=problem, context=context, local=local)
                go("assistant")
            except ValueError:
                st.error(
                    "Décrivez votre idée en quelques mots et respectez les longueurs des champs."
                )

with help_panel, st.container(border=True, key="panel_inspiration"):
    if not config.offline:
        if not config.connected:
            st.info(
                f"{config.label} attend une clé. Ce projet démarrera en mode local."
            )
        link("settings", "Configurer OpenRouter ou OpenAI")
    st.header("Partir d’un exemple", anchor=False)
    st.caption("Sélectionnez un sujet pour remplir les deux premiers champs.")
    for i, name in enumerate(EXAMPLES):
        if st.button(
            name,
            key=f"example_{i}",
            icon=":material/arrow_outward:",
            width="stretch",
            wrap=True,
        ):
            st.session_state.example = name
            st.rerun()
    st.caption("Ou découvrez les cinq étapes de la démo sans IA.")
    if st.button(
        "Lancer la démo",
        key="start_example",
        icon=":material/play_arrow:",
        width="stretch",
    ):
        start_demo()
