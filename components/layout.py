"""Navigation native et contexte de session commun aux pages actives."""

import re
from html import escape

import streamlit as st

from components.branding import devx_logo_image
from components.icons import svg_icon
from components.session import current, recent, save, settings, sign_out, user
from components.ui import badge, html, progress_bar, section_title
from models.project import Project
from services.exports import DOCUMENTS, markdown
from services.project_service import new_project

PUBLIC = {
    "login": ("login", "Connexion", "connexion", "login"),
    "register": ("register", "Inscription", "inscription", "person_add"),
    "recovery": ("recovery", "Mot de passe oublié", "recuperation", "key"),
}

PAGES = {
    "dashboard": ("dashboard", "Tableau de bord", "tableau-de-bord", "dashboard"),
    "new_project": ("new_project", "Nouveau projet", "nouveau-projet", "add"),
    "assistant": ("assistant", "Assistant IA", "assistant-ia", "auto_awesome"),
    "projects": ("projects", "Mes projets", "mes-projets", "folder_open"),
    "history": ("history", "Historique", "historique", "history"),
    "summary": ("summary", "Analyse du besoin", "analyse-du-besoin", "article"),
    "requirements": (
        "requirements",
        "Cahier des charges",
        "cahier-des-charges",
        "description",
    ),
    "features": ("features", "Fonctionnalités", "fonctionnalites", "checklist"),
    "data_model": ("data_model", "Modèle de données", "modele-de-donnees", "schema"),
    "sql": ("sql_generator", "Générateur SQL", "generateur-sql", "code"),
    "notifications": (
        "notifications",
        "Notifications",
        "notifications",
        "notifications",
    ),
    "profile": ("profile", "Mon profil", "profil", "person"),
    "settings": ("settings", "Paramètres", "parametres", "settings"),
    "help": ("help", "Aide et assistance", "aide", "help"),
}
OUTPUTS = ("summary", "requirements", "features", "data_model", "sql")
EXAMPLES = {
    "Bibliothèque universitaire": "Je souhaite créer une application de gestion de bibliothèque universitaire.",
    "Gestion des étudiants": "Je souhaite créer une application de gestion des étudiants.",
    "Gestion de stock": "Je souhaite créer une application de gestion de stock.",
    "Gestion de rendez-vous": "Je souhaite créer une application de gestion de rendez-vous.",
}


def go(key: str):
    st.switch_page(st.session_state["_devx_pages"][key])


def link(key: str, label: str | None = None):
    _, name, _, icon = PAGES[key]
    st.page_link(
        st.session_state["_devx_pages"][key],
        label=label or name,
        icon=f":material/{icon}:",
        width="stretch",
    )


def start_demo():
    from agent.demo import IDEA

    save(new_project("Bibliothèque universitaire", IDEA, demo=True))
    go("assistant")


def tone(status):
    return {
        "À confirmer": "amber",
        "À corriger": "red",
        "Généré": "green",
        "Validé": "green",
        "À commencer": "gray",
    }.get(status, "blue")


def safe_label(value: str) -> str:
    return re.sub(r"[\[\]<>*_!`#~:$\\]", "", value).strip() or "Projet"


def avatar() -> str:
    person = user()
    if person.avatar:
        return f'<img class="dx-avatar" alt="" src="data:image/png;base64,{escape(person.avatar)}">'
    return f'<span class="dx-avatar">{escape(person.initials)}</span>'


@st.dialog("Quitter le mode invité ?")
def leave_guest(target: str):
    st.write(
        "Vos projets invités seront effacés de cet onglet. Téléchargez-les depuis Mes projets pour les reprendre avec un compte."
    )
    if st.button("Quitter le mode invité", type="primary", key="quit_guest"):
        sign_out(target)
    if st.button("Rester dans mon espace"):
        st.rerun()


def exit_workspace(target: str = "login"):
    if not user().id and recent():
        leave_guest(target)
    else:
        sign_out(target)


def render_shell(current_page: str):
    project = current()
    person = user()
    unread = len(set(st.session_state.projects) - st.session_state.seen)
    with st.sidebar, st.container(key="devx_sidebar", gap="xxsmall"):
        html(
            '<div class="devx-brand">'
            + devx_logo_image("devx-brand-logo", variant="dark")
            + "</div>"
        )
        if st.button(
            "Nouveau projet", key="nav_create", icon=":material/add:", width="stretch"
        ):
            go("new_project")
        for label, keys in (
            ("Espace de travail", ("dashboard", "projects", "assistant", "history")),
            ("Livrables", OUTPUTS),
            ("Compte", ("notifications", "profile", "settings", "help")),
        ):
            html(f'<div class="nav-label">{label}</div>')
            for key in keys:
                suffix = "_active" if key == current_page else ""
                title = PAGES[key][1]
                if key == "notifications" and unread and person.notify:
                    title += f" ({unread})"
                with st.container(key=f"devx_nav_{key}{suffix}"):
                    link(key, title)
        if st.button(
            "Se déconnecter" if person.id else "Quitter le mode invité",
            key="logout",
            type="tertiary",
            icon=":material/logout:",
            width="stretch",
        ):
            exit_workspace()
        html('<div class="nav-foot">MindCraft · Groupe ISI Dakar</div>')
    from components.auth import recovery_notice

    if current_page == "assistant":
        from components.chat import conversation_header

        conversation_header(project)
        recovery_notice()
        return
    context = project.name if project else "Espace de conception"
    if project and project.demo:
        mode = "Démo guidée · Sans IA connectée"
    elif settings().connected and not (
        project and (project.local_plan or project.local_step)
    ):
        mode = "OpenAI configuré"
    else:
        mode = "Mode local"
    with st.container(
        key="topbar",
        horizontal=True,
        vertical_alignment="center",
        wrap=False,
        gap="small",
    ):
        html(
            f'<div class="dx-context">{svg_icon("folder", 18)}<span>{escape(context)}</span></div>'
        )
        with st.container(width="content", key="top_mode"):
            html(badge(mode, "green" if mode == "OpenAI configuré" else "blue"))
        if st.button(
            str(unread) if unread and person.notify else "",
            icon=":material/notifications:",
            help="Notifications",
            key="top_notifications",
            type="tertiary",
        ):
            go("notifications")
        with st.container(
            width="content",
            key="top_identity",
            horizontal=True,
            gap="xxsmall",
            vertical_alignment="center",
            wrap=False,
        ):
            html(avatar())
            if st.button(
                safe_label(person.first[:16]),
                icon=":material/expand_more:",
                icon_position="right",
                type="tertiary",
                key="top_profile",
                help="Mon profil",
            ):
                go("profile")
    recovery_notice()


def get_project(page: str) -> Project:
    project = current()
    if project is None:
        section_title(PAGES[page][1], "Ouvrez un projet pour consulter son contenu.")
        with st.container(key="panel_no_project", border=True):
            html(
                '<div class="devx-row-start">'
                + svg_icon("folder", 22)
                + "<strong>Aucun projet ouvert</strong></div>"
            )
            st.caption(
                "Sélectionnez un projet existant ou lancez une démonstration de bibliothèque pour découvrir les cinq livrables."
            )
            with st.container(horizontal=True):
                if st.button(
                    "Mes projets",
                    key="select_project",
                    type="primary",
                    icon=":material/folder_open:",
                ):
                    go("projects")
                if st.button(
                    "Lancer la démo", key="demo_empty", icon=":material/play_arrow:"
                ):
                    start_demo()
        st.stop()
    assert project is not None
    status = project.statuses[page]
    step = OUTPUTS.index(page) + 1
    with st.container(
        horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
    ):
        html(
            f'<div class="devx-page-heading"><div class="dx-intro">Livrable {step} sur 5</div>'
            f'<h1>{PAGES[page][1]}</h1><div class="devx-subtitle">{escape(project.name)} &nbsp;'
            f"{badge(status, tone(status))}</div></div>"
        )
        if page in DOCUMENTS and status in ("Généré", "Validé"):
            st.download_button(
                "Télécharger en Markdown",
                markdown(project, page),
                file_name=DOCUMENTS[page][0],
                mime="text/markdown",
                icon=":material/download:",
                key="download_" + page,
                on_click="ignore",
            )
    if page != "summary" and not getattr(
        project, {"data_model": "database"}.get(page, page)
    ):
        if project.stale and project.database:
            st.warning(
                "Le modèle doit être revu après la modification des fonctionnalités."
            )
            link("data_model")
        else:
            st.info("Confirmez le besoin dans l’assistant pour générer ce livrable.")
        link("assistant", "Reprendre la conversation")
        st.stop()
    return project


def progress(project: Project):
    with st.container(border=False, key="deliverables", gap="xsmall"):
        html(
            '<div class="devx-row"><strong>Livrables</strong>'
            + badge(f"{project.progress // 20} / 5")
            + "</div>"
        )
        progress_bar(project.progress, "Disponibles")
        for key, state in project.statuses.items():
            label = PAGES[key][1] if key != "sql" else "Script SQL"
            with st.container(key="step_" + key):
                link(key, label)
                html('<div class="step-state">' + badge(state, tone(state)) + "</div>")
        if (
            project.need.questions
            or project.need.contradictions
            or project.need.assumptions
        ):
            for label, items in [
                ("À préciser", project.need.questions),
                ("À corriger", project.need.contradictions),
                ("Hypothèses", project.need.assumptions),
            ]:
                if items:
                    with st.expander(f"{label} ({len(items)})"):
                        for item in items:
                            st.text(item)
        if project.trace:
            with st.expander("Outils appelés"):
                st.code("\n".join(project.trace[-12:]), language=None, wrap_lines=True)


def review(project: Project, page: str):
    from models.project import now

    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        if project.statuses[page] == "Généré" and st.button(
            "Valider après relecture",
            icon=":material/check_circle:",
            type="primary",
            key="review_" + page,
        ):
            project.reviewed.append(page)
            if page == "features":
                for f in project.features:
                    f.validated = True
            project.updated_at = now()
            save(project)
            st.rerun()
        index = OUTPUTS.index(page) + 1
        if index < len(OUTPUTS) and project.need.confirmed:
            next_page = OUTPUTS[index]
            if st.button(
                PAGES[next_page][1],
                icon=":material/arrow_forward:",
                icon_position="right",
                key="next_" + page,
            ):
                go(next_page)
        if st.button(
            "Retour à la conversation",
            type="tertiary",
            icon=":material/chat_bubble:",
            key="return_" + page,
        ):
            go("assistant")
