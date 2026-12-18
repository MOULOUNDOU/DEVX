"""Le seul script téléchargeable est celui qui correspond au modèle actif."""

import re
import unicodedata

import streamlit as st

from components.icons import svg_icon
from components.layout import get_project, link, review
from components.session import user
from components.ui import badge, html
from services.exports import bundle
from tools.database import relations
from tools.validator import verifier_resultats


def _check_row(label: str, value: int) -> None:
    html(
        '<div class="devx-row"><div class="devx-row-start devx-card-copy">'
        f"{svg_icon('check-circle', 16)}<span>{label}</span></div>"
        f"{badge(str(value), 'green')}</div>"
    )


project = get_project("sql")
report = verifier_resultats(project)
db = project.database
if project.stale or not db or report.errors or report.missing:
    st.warning(
        "Le modèle doit être vérifié avant de pouvoir consulter ou télécharger son script."
    )
    for issue in report.errors + report.missing:
        st.text(issue)
    link("data_model", "Vérifier le modèle")
    link("assistant", "Retour à la conversation")
    st.stop()
assert db is not None

ascii_name = (
    unicodedata.normalize("NFKD", project.name).encode("ascii", "ignore").decode()
)
slug = re.sub("[^a-z0-9]+", "_", ascii_name.lower()).strip("_")
filename = f"schema_{slug or 'devx'}.sql"
links = relations(db)
left, right = st.columns([1.9, 1], gap="medium")
with left, st.container(border=True, key="dx_sql"):
    with st.container(
        horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
    ):
        st.badge("SQLite 3", icon=":material/database:")
        st.download_button(
            "Télécharger le script .sql",
            project.sql,
            file_name=filename,
            mime="text/sql",
            type="primary",
            icon=":material/download:",
            key="download_sql",
            on_click="ignore",
        )
    st.caption(filename)
    st.code(
        project.sql,
        language="sql",
        line_numbers=user().line_numbers,
        wrap_lines=True,
        height=520,
    )
    st.caption(
        "Utilisez l’icône de copie du bloc de code. DEVX n’exécute aucune instruction SQL."
    )

with right, st.container(border=True, key="dx_checks"):
    st.header("Vérification de cohérence", anchor=False)
    st.badge("Script conforme au modèle", icon=":material/check_circle:", color="green")
    _check_row("Tables", len(db.tables))
    _check_row(
        "Clés primaires", sum(c.primary_key for t in db.tables for c in t.columns)
    )
    _check_row("Clés étrangères", len(links))
    _check_row("Fonctionnalités couvertes", len(project.features))
    if report.warnings or report.assumptions:
        st.markdown("**Points à vérifier**")
        for warning in report.warnings:
            st.caption(warning)
        for assumption in report.assumptions:
            st.text(f"Hypothèse · {assumption}")
    link("data_model", "Modifier le modèle")
    st.download_button(
        "Dossier complet (.zip)",
        bundle(project),
        file_name=f"{slug or 'devx'}-livrables.zip",
        mime="application/zip",
        icon=":material/folder_zip:",
        key="download_bundle",
        on_click="ignore",
        width="stretch",
    )

with st.expander("Rôle des tables et relations", icon=":material/schema:"):
    st.caption("Les tables citées par une clé étrangère sont créées en premier.")
    for table in db.tables:
        st.markdown(f"**`{table.name}`**")
        if table.description:
            st.text(table.description)
        st.caption("Fonctionnalités associées · " + ", ".join(table.feature_ids))
        for relation in links:
            if relation.startswith(table.name + "."):
                st.text(relation)
review(project, "sql")
