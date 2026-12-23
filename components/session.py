"""Cycle de vie d'un espace DEVX, partagé par les pages et leurs dialogues."""

import sqlite3

import streamlit as st
from pydantic import ValidationError

from models.database_schema import Database
from models.project import Project
from services import workspace_service as store
from services.account_service import Account, ConflictError, save_profile
from services.local_design import start_dialogue
from services.project_service import Settings, new_project
from services.storage_service import export_project


def user() -> Account:
    return st.session_state.account


def settings() -> Settings:
    # Un invité ne peut jamais utiliser la clé du poste.
    if not user().id:
        return Settings(offline=True)
    return Settings.load()


def begin(
    name: str,
    idea: str,
    *,
    problem="",
    context="",
    guided: bool | None = None,
    local: bool = False,
) -> None:
    offline = not settings().connected
    demo = (
        offline and ("bibliothèque" in idea.lower() or "bibliotheque" in idea.lower())
        if guided is None
        else guided
    )
    project = new_project(name, idea, problem=problem, context=context, demo=demo)
    if (local or offline) and not demo:
        start_dialogue(project)
    save(project)


def open_session(account: Account) -> None:
    projects, revisions, seen = store.load_projects(account)
    active = (
        max(projects, key=lambda i: projects[i].updated_at)
        if projects and account.resume
        else None
    )
    st.session_state.update(
        account=account,
        projects=projects,
        revisions=revisions,
        seen=seen,
        active=active,
    )


def update_account(account: Account) -> None:
    st.session_state.account = save_profile(account) if account.id else account


def sign_out(target: str = "login") -> None:
    destination = st.session_state["_devx_pages"][target]
    st.session_state.clear()
    st.switch_page(destination)


def current() -> Project | None:
    projects = st.session_state.projects
    active = st.session_state.active
    project = projects.get(active)
    if project is None:
        return None
    # Streamlit recharge les classes Python après une modification du code,
    # mais garde en session les instances des anciennes classes. Revalider
    # leurs données sans sauvegarde, changement de révision ou nouvel appel IA.
    if not isinstance(project, Project) or (
        project.database is not None and not isinstance(project.database, Database)
    ):
        try:
            project = Project.model_validate(project.model_dump())
        except ValidationError:
            st.error(
                "Cette session contient un projet incompatible avec la nouvelle version. "
                "Téléchargez votre copie avant de rouvrir le projet."
            )
            st.download_button(
                "Télécharger ma copie",
                export_project(project),
                file_name="copie.devx.json",
                mime="application/json",
                on_click="ignore",
            )
            st.stop()
        projects[active] = project
    return project


def recent() -> list[Project]:
    return sorted(
        st.session_state.projects.values(), key=lambda p: p.updated_at, reverse=True
    )


def mark_read(*ids: str) -> None:
    revisions = {pid: st.session_state.revisions.get(pid, 0) for pid in ids}
    store.mark_seen(user(), revisions)
    st.session_state.seen.update(ids)


def _conflict(project: Project) -> None:
    st.error(
        "Ce projet a changé dans un autre onglet. Téléchargez votre copie avant de recharger votre espace."
    )
    st.download_button(
        "Garder ma copie",
        export_project(project),
        file_name="copie.devx.json",
        mime="application/json",
        on_click="ignore",
    )
    if st.button("Recharger mes projets"):
        st.session_state.pop("conflict", None)
        open_session(user())
        st.rerun()
    st.stop()


def save(project: Project, *, activate: bool = True) -> None:
    revisions = st.session_state.revisions
    try:
        revisions[project.id] = store.store_project(
            user(), project, revisions.get(project.id, 0)
        )
    except ConflictError:
        st.session_state["conflict"] = project
        st.rerun()
    except (sqlite3.Error, OSError):
        st.error(
            "Enregistrement local impossible. Téléchargez une copie et vérifiez l’accès au disque."
        )
        st.download_button(
            "Garder ma copie", export_project(project), file_name="copie.devx.json"
        )
        st.stop()
    st.session_state.projects[project.id] = project
    st.session_state.seen.discard(project.id)
    if activate:
        st.session_state.active = project.id


def remove_project(project: Project) -> None:
    try:
        store.delete_project(
            user(), project.id, st.session_state.revisions.get(project.id, 0)
        )
    except ConflictError:
        st.session_state["conflict"] = project
        st.rerun()
    st.session_state.projects.pop(project.id, None)
    st.session_state.revisions.pop(project.id, None)
    st.session_state.seen.discard(project.id)
    if st.session_state.active == project.id:
        st.session_state.active = None


def check_conflict() -> None:
    if "conflict" in st.session_state:
        _conflict(st.session_state.conflict)
