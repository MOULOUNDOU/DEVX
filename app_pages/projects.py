import streamlit as st

from components.layout import go
from components.projects import project_card
from components.session import recent, save, user
from components.ui import section_title
from services.storage_service import restore_project

items = recent()
section_title(
    "Mes projets",
    "Vos modifications sont enregistrées sur ce poste. Exportez une copie pour transférer un projet."
    if user().id
    else "Mode invité · Exportez vos projets avant d’actualiser ou de fermer cet onglet.",
)
if st.session_state.pop("show_import", False):
    st.session_state.import_panel = True
with st.container(horizontal=True, vertical_alignment="center"):
    if st.button(
        "Nouveau projet",
        type="primary",
        icon=":material/add:",
        key="create_from_projects",
    ):
        go("new_project")
    if st.button("Importer un projet", icon=":material/upload:", key="upload_project"):
        st.session_state.import_panel = not st.session_state.get("import_panel", False)

if st.session_state.get("import_panel", False):
    with st.container(border=True, key="panel_import"):
        st.header("Reprendre une sauvegarde", anchor=False)
        st.caption(
            "Le fichier .devx.json contient la conversation en clair. L’import crée une copie indépendante à relire, sans appel à l’IA."
        )
        backup = st.file_uploader(
            "Sauvegarde DEVX", type="json", max_upload_size=5, key="backup_file"
        )
        if backup is not None and st.button(
            "Importer la sauvegarde", type="primary", key="import_backup"
        ):
            try:
                restored = restore_project(backup.getvalue())
                existing = {p.name.casefold() for p in items}
                base = restored.name
                number = 1
                while restored.name.casefold() in existing:
                    suffix = " (copie)" if number == 1 else f" (copie {number})"
                    restored.name = base[: 90 - len(suffix)] + suffix
                    number += 1
                save(restored)
                st.session_state.import_panel = False
                go("assistant")
            except ValueError as exc:
                st.error(str(exc))

if items:
    with st.container(horizontal=True, vertical_alignment="center"):
        query = (
            st.text_input(
                "Rechercher un projet",
                type="search",
                placeholder="Rechercher par nom ou description",
                key="project_search",
                live="300ms",
                icon=":material/search:",
                label_visibility="collapsed",
            )
            .strip()
            .casefold()
        )
        scope = st.segmented_control(
            "État du projet",
            ["Tous", "En cours", "Complets"],
            required=True,
            default="Tous",
            key="project_scope",
            label_visibility="collapsed",
        )
    items = [
        p
        for p in items
        if query in (p.name + " " + p.description).casefold()
        and (scope == "Tous" or (p.progress == 100) == (scope == "Complets"))
    ]
    if not items:
        st.info("Aucun projet ne correspond à ces critères.")
    with st.grid(columns=2, min_column_width=330):
        for p in items:
            project_card(p, manage=True)
elif not st.session_state.get("import_panel"):
    with st.container(border=True, key="panel_projects_empty"):
        st.header("Votre premier projet", icon=":material/folder_open:", anchor=False)
        st.write(
            "Créez un projet à partir d’une idée ou importez un fichier .devx.json."
        )
        if st.button("Découvrir l’assistant", icon=":material/auto_awesome:"):
            go("assistant")
