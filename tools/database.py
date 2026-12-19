"""Validation, ordre des dépendances et représentation du modèle relationnel."""

from __future__ import annotations

import re
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from typing import TYPE_CHECKING

from pydantic import ValidationError

from agent.coverage import check_tables
from models.database_schema import Column, Database, Table

if TYPE_CHECKING:
    from models.project import Feature, Need


def _structure_errors(exc: ValidationError) -> list[str]:
    hints = {
        "name": "Utilisez un nom de 1 à 63 caractères commençant par une lettre, sans accent ni espace.",
        "type": "Choisissez INTEGER, TEXT, REAL, BLOB ou NUMERIC.",
        "references": "Utilisez la forme table.colonne pour chaque clé étrangère.",
        "tables": "Prévoyez de 1 à 32 tables.",
        "columns": "Prévoyez de 1 à 64 colonnes par table.",
        "feature_ids": "Indiquez les identifiants des fonctionnalités couvertes.",
    }
    errors = []
    for issue in exc.errors(include_input=False, include_url=False):
        path = ".".join(map(str, issue["loc"]))
        hint = hints.get(path.split(".")[-1], "Corrigez le format du champ.")
        errors.append(f"{path or 'Modèle'} — {hint}")
    return errors


def _check(
    database: Database, features: list[Feature] | None = None
) -> tuple[list[Table], list[str]]:
    """Valider aussi les modifications en mémoire avant tout export."""
    try:
        database = Database.model_validate(database)
    except ValidationError as exc:
        return [], _structure_errors(exc)

    errors = []
    tables = {table.name: table for table in database.tables}
    if len({name.lower() for name in tables}) != len(database.tables):
        errors.append("Nom de table en double. SQLite ignore les différences de casse.")

    covered = set()
    for table in database.tables:
        if table.name.lower().startswith("sqlite_"):
            errors.append(f"Renommez {table.name}. Le préfixe sqlite_ est réservé.")
        if len(set(table.feature_ids)) != len(table.feature_ids):
            errors.append(
                f"{table.name} contient un identifiant de fonctionnalité en double."
            )
        covered.update(table.feature_ids)
        if len({column.name.lower() for column in table.columns}) != len(table.columns):
            errors.append(f"{table.name} contient un nom de colonne en double.")
        keys = [col for col in table.columns if col.primary_key]
        if len(keys) != 1:
            errors.append(
                f"{table.name} doit avoir exactement une clé primaire simple."
            )
        elif keys[0].nullable:
            errors.append(
                f"La clé primaire {table.name}.{keys[0].name} ne peut pas accepter NULL."
            )

    if features is not None:
        expected = {feature.id for feature in features}
        if len(expected) != len(features):
            errors.append("Deux fonctionnalités portent le même identifiant.")
        for key in sorted(expected - covered):
            errors.append(f"Aucune table ne couvre la fonctionnalité {key}.")
        for key in sorted(covered - expected):
            errors.append(f"Le modèle mentionne la fonctionnalité inconnue {key}.")

    dependencies: dict[str, list[str]] = {}
    for name, table in sorted(tables.items()):
        parents = set()
        for column in table.columns:
            if not column.references:
                continue
            parent, field = column.references.split(".")
            link = f"{name}.{column.name} → {column.references}"
            if parent not in tables:
                errors.append(f"Table référencée inexistante pour {link}.")
                continue
            parents.add(parent)
            target = next((c for c in tables[parent].columns if c.name == field), None)
            if target is None:
                errors.append(f"Colonne référencée inexistante pour {link}.")
            elif not (target.primary_key or target.unique):
                errors.append(f"La cible de {link} doit être primaire ou unique.")
            elif column.type != target.type:
                errors.append(
                    f"Types incompatibles pour {link} ({column.type} et {target.type})."
                )
        dependencies[name] = sorted(parents)

    try:
        ordered = [
            tables[name] for name in TopologicalSorter(dependencies).static_order()
        ]
    except CycleError as exc:
        cycle = " → ".join(exc.args[1])
        errors.append(
            f"Référence circulaire détectée ({cycle}). Révisez les clés étrangères."
        )
        return [], errors
    return ordered, errors


def validate_database(
    database: Database, features: list[Feature] | None = None
) -> list[str]:
    """Retourner les erreurs structurelles et, si possible, de couverture fonctionnelle."""
    return _check(database, features)[1]


def ordered_tables(
    database: Database, features: list[Feature] | None = None
) -> list[Table]:
    """Refuser les modèles incohérents et placer les tables référencées avant les autres."""
    tables, errors = _check(database, features)
    if errors:
        raise ValueError("\n".join(errors))
    return tables


def creer_schema_bd(
    need: Need, features: list[Feature], database: Database
) -> Database:
    """Transformer la proposition structurée en modèle ordonné, relié aux fonctionnalités."""
    if not need.confirmed or not need.ready:
        raise ValueError(
            "Confirmez le besoin avant de construire le modèle de données."
        )
    if not features:
        raise ValueError(
            "Définissez au moins une fonctionnalité avant de concevoir les tables."
        )
    model = Database(tables=ordered_tables(database, features))
    if need.entities:
        check_tables(need, model)
    return model


@dataclass(frozen=True)
class Association:
    source: str
    field: str
    target: str
    target_field: str
    # Participation de chaque entité, du côté où elle apparaît dans le MCD.
    source_card: str
    target_card: str

    @property
    def role(self) -> str:
        name = re.sub(r"^id_|_id$", "", self.field, flags=re.IGNORECASE)
        if not name or name.lower() == "id":
            return "Dépend de"
        return "A pour " + conceptual_label(name)


def conceptual_label(name: str) -> str:
    """Restituer les accents de termes courants sans renommer les champs SQL."""
    words = {
        "categorie": "catégorie",
        "categories": "catégories",
        "libelle": "libellé",
        "prevue": "prévue",
        "prevu": "prévu",
        "reference": "référence",
        "numero": "numéro",
        "telephone": "téléphone",
        "quantite": "quantité",
        "etudiant": "étudiant",
        "etudiants": "étudiants",
    }
    return " ".join(words.get(word, word) for word in name.split("_"))


def associations(database: Database) -> list[Association]:
    """Conserver un rôle distinct par référence, même entre deux mêmes entités."""
    links = []
    for table in ordered_tables(database):
        for col in table.columns:
            if col.references:
                parent, field = col.references.split(".")
                links.append(
                    Association(
                        table.name,
                        col.name,
                        parent,
                        field,
                        "0,1" if col.nullable else "1,1",
                        "0,1" if col.primary_key or col.unique else "0,N",
                    )
                )
    return links


def relations(database: Database) -> list[str]:
    """Décrire les deux cardinalités en partant de chaque clé étrangère."""
    links = []
    for link in associations(database):
        parent_count = link.source_card.replace(",", "..")
        child_count = link.target_card.replace(",", "..")
        rows = "ligne" if child_count == "0..1" else "lignes"
        links.append(
            f"{link.source}.{link.field} → {link.target}.{link.target_field} "
            f"({parent_count} cible par ligne, {child_count} {rows} par cible)"
        )
    return links


def _attribute(col: Column) -> str:
    keys = []
    if col.primary_key:
        keys.append("PK")
    if col.references:
        keys.append("FK")
    if col.unique:
        keys.append("UK")
    # Ces trois noms sont aussi des mots réservés de la grammaire Mermaid.
    name = f"`{col.name}`" if col.name.upper() in {"PK", "FK", "UK"} else col.name
    return f"{col.type} {name} {', '.join(keys)}".rstrip()


def diagram(database: Database) -> str:
    """Construire le diagramme Mermaid uniquement avec les identifiants et types vérifiés."""
    lines = ["erDiagram"]
    edges = []
    for table in ordered_tables(database):
        lines.append(f'    "{table.name}" {{')
        for col in table.columns:
            lines.append(f"        {_attribute(col)}")
            if col.references:
                parent = col.references.split(".")[0]
                left = "|o" if col.nullable else "||"
                right = "o|" if col.primary_key or col.unique else "o{"
                line = "--" if col.primary_key else ".."
                edges.append(
                    f'    "{parent}" {left}{line}{right} "{table.name}" : "{col.name}"'
                )
        lines.append("    }")
    return "\n".join(lines + edges)
