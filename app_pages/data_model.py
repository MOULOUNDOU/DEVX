"""Consultation et édition du schéma partagé avec le générateur SQL."""

import json
from typing import Any, get_args

import streamlit as st

from components.layout import get_project, review, save
from models.database_schema import Column, Database, SQLType
from models.project import Project
from services.project_service import update_model
from tools.database import diagram, relations, validate_database


def _apply(project: Project, raw: str) -> None:
    try:
        update_model(project, raw)
    except ValueError as exc:
        st.error("Le modèle reste inchangé. Corrigez les points suivants.")
        st.text(str(exc))
        return
    save(project)
    st.session_state["model_saved"] = project.id
    st.rerun()


def _edit_table(project: Project, db: Database, revision: str) -> None:
    tables = {table.name: table for table in db.tables}
    choice = st.selectbox(
        "Table à modifier",
        [*tables, "+ Nouvelle table"],
        key="edit_table_" + project.id,
    )
    original = tables.get(choice)
    data = db.model_dump()
    entry: dict[str, Any]
    if original:
        entry = next(t for t in data["tables"] if t["name"] == choice)
    else:
        entry = {
            "name": "",
            "description": "",
            "feature_ids": [],
            "columns": [
                Column(name="id", type="INTEGER", primary_key=True).model_dump()
            ],
        }
        data["tables"].append(entry)

    targets = [
        f"{t.name}.{c.name}"
        for t in db.tables
        if t.name != choice
        for c in t.columns
        if c.primary_key or c.unique
    ]
    features = {feature.id: feature.name for feature in project.features}
    key = f"{revision}_{choice}"
    with st.form("table_" + key, border=False):
        entry["name"] = st.text_input(
            "Nom de la table",
            str(entry["name"]),
            max_chars=63,
            key="name_" + key,
            help="Commencez par une lettre. Utilisez des lettres sans accent, des chiffres et des tirets bas.",
        ).strip()
        entry["description"] = st.text_input(
            "Rôle de la table", entry["description"], max_chars=1000, key="desc_" + key
        )
        entry["feature_ids"] = st.multiselect(
            "Fonctionnalités couvertes",
            list(features),
            default=[item for item in entry["feature_ids"] if item in features],
            format_func=lambda item: f"{item} · {features[item]}",
            key="features_" + key,
        )
        st.caption(
            "Ajoutez une ligne pour créer un champ. Cochez une seule clé primaire. "
            "Pour une clé étrangère, choisissez une référence de même type."
        )
        config = st.column_config
        rows: list[dict[str, Any]] = entry["columns"]
        for column in rows:
            column["references"] = column["references"] or "—"
        columns = st.data_editor(
            rows,
            hide_index=True,
            num_rows="dynamic",
            key="columns_" + key,
            alt="Colonnes, types, contraintes et références de la table à modifier.",
            column_config={
                "name": config.TextColumn(
                    "Champ", required=True, max_chars=63, pinned=True
                ),
                "type": config.SelectboxColumn(
                    "Type",
                    options=list(get_args(SQLType)),
                    required=True,
                    default="TEXT",
                ),
                "primary_key": config.CheckboxColumn("Clé primaire", default=False),
                "nullable": config.CheckboxColumn("NULL admis", default=False),
                "unique": config.CheckboxColumn("Unique", default=False),
                "references": config.SelectboxColumn(
                    "Référence", options=["—", *targets], default="—"
                ),
            },
        )
        if st.form_submit_button(
            "Enregistrer et régénérer le SQL",
            type="primary",
            icon=":material/save:",
            key="save_table",
        ):
            for column in columns:
                if column.get("references") in (None, "", "—"):
                    column["references"] = None
            entry["columns"] = columns
            # Répercuter un renommage sur toutes les références qui visent cette table.
            if original and entry["name"] != choice:
                for t in data["tables"]:
                    for c in t["columns"]:
                        ref = c.get("references")
                        if ref and ref.startswith(choice + "."):
                            c["references"] = entry["name"] + ref[len(choice) :]
            _apply(project, json.dumps(data, ensure_ascii=False))


project = get_project("data_model")
db = project.database
assert db is not None
raw = db.model_dump_json(indent=2)
revision = f"{project.id}_{project.updated_at.timestamp()}"
issues = validate_database(db, project.features)
if st.session_state.pop("model_saved", None) == project.id:
    st.success("Modèle vérifié et script SQL régénéré.")

if project.stale:
    st.warning(
        "Les fonctionnalités ont changé. Vérifiez que les tables répondent encore au besoin. "
        "Le script SQL redeviendra disponible après validation du modèle."
    )
    if st.button(
        "Revalider ce modèle et régénérer le SQL",
        key="recheck_model",
        icon=":material/fact_check:",
        type="primary",
        disabled=bool(issues),
    ):
        _apply(project, raw)
if issues:
    st.error("Le modèle nécessite des corrections dans l’éditeur.")
    for issue in issues:
        st.text(issue)

links = [] if issues else relations(db)
with st.container(
    horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
):
    counts = [
        (len(db.tables), "table"),
        (sum(len(t.columns) for t in db.tables), "champ"),
        (sum(bool(c.references) for t in db.tables for c in t.columns), "relation"),
    ]
    with st.container(horizontal=True, gap="xsmall"):
        st.badge("SQLite 3", icon=":material/database:")
        for n, label in counts:
            st.badge(f"{n} {label}{'s' if n > 1 else ''}", color="gray")
    st.download_button(
        "Télécharger le modèle",
        raw,
        file_name="modele.json",
        mime="application/json",
        icon=":material/download:",
        key="download_model",
        on_click="ignore",
        disabled=bool(issues) or project.stale,
    )

graph, fields, edit = st.tabs(
    ["Diagramme", "Tables", "Modifier"], key="model_views", on_change="rerun"
)
if graph.open and not issues:
    with graph:
        left, right = st.columns([1.55, 1], gap="medium")
        with left, st.container(border=True, key="dx_model"):
            st.header("Diagramme entité-relation", anchor=False)
            st.caption("PK · Clé primaire　 FK · Clé étrangère　 UK · Unicité")
            st.mermaid_chart(
                diagram(db),
                alt=f"{len(db.tables)} tables reliées par {len(links)} clés étrangères. "
                "Le détail des relations figure dans la liste des cardinalités.",
            )
        with right, st.container(border=True, key="dx_model_links"):
            st.header("Relations et cardinalités", anchor=False)
            if not links:
                st.caption("Aucune clé étrangère dans ce modèle.")
            for relation in links:
                name, _, counts = relation.partition(" (")
                st.markdown(f"`{name}`")
                st.caption(counts.rstrip(")"))
            if links:
                st.divider()
                st.caption(
                    "1..1 signifie exactement une ligne, 0..1 au plus une et 0..N zéro ou plusieurs."
                )

if fields.open:
    with fields, st.container(border=True, key="dx_model_tables"):
        for table in db.tables:
            st.markdown(f"**`{table.name}`**")
            if table.description:
                st.text(table.description)
            st.caption("Fonctionnalités associées · " + ", ".join(table.feature_ids))
            st.dataframe(
                [
                    {
                        "Champ": c.name,
                        "Type": c.type,
                        "Clé": " · ".join(
                            key
                            for key, yes in (
                                ("PK", c.primary_key),
                                ("FK", c.references),
                            )
                            if yes
                        )
                        or "—",
                        "Contraintes": ("NULL admis" if c.nullable else "NOT NULL")
                        + (" · UNIQUE" if c.unique else ""),
                        "Référence": c.references or "—",
                    }
                    for c in table.columns
                ],
                hide_index=True,
                alt=f"Types, contraintes et clés des {len(table.columns)} champs de {table.name}.",
            )

if edit.open:
    with edit, st.container(border=True, key="dx_model_edit"):
        mode = st.segmented_control(
            "Éditeur",
            ["Par table", "JSON complet"],
            required=True,
            default="Par table",
            key="model_editor",
        )
        if mode == "Par table":
            _edit_table(project, db, revision)
        else:
            st.caption(
                "Pour supprimer une table ou renommer une clé référencée, "
                "mettez à jour toutes les références en une seule fois."
            )
            with st.form("json_" + revision, border=False):
                source = st.text_area(
                    "Modèle complet au format JSON",
                    raw,
                    height=400,
                    max_chars=256000,
                    key="source_" + revision,
                )
                if st.form_submit_button(
                    "Valider le JSON et régénérer le SQL",
                    type="primary",
                    icon=":material/check:",
                    key="save_model_json",
                ):
                    _apply(project, source)

if not issues:
    review(project, "data_model")
