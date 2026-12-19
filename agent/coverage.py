"""Rapprocher les propositions IA du périmètre relu dans la conversation."""

from graphlib import CycleError, TopologicalSorter

from models.database_schema import Database
from models.project import Feature, Need


def check_plan(need: Need) -> None:
    if not need.entities:
        if need.ready:
            raise ValueError(
                "Précisez les tables et leurs champs ou demandez quelles données conserver."
            )
        return
    names = {e.name for e in need.entities}
    if len({name.lower() for name in names}) != len(need.entities):
        raise ValueError("Deux tables ont le même nom.")
    for entity in need.entities:
        if entity.name.lower().startswith("sqlite_") or len(
            {f.lower() for f in entity.fields}
        ) != len(entity.fields):
            raise ValueError(f"Nom réservé ou champs en double dans {entity.name}.")
        if len(set(entity.parents)) != len(entity.parents):
            raise ValueError(f"Table parente en double dans {entity.name}.")
        if len(entity.parents) > len(entity.fields):
            raise ValueError(f"Il manque des champs de référence dans {entity.name}.")
        if not set(entity.parents) <= names:
            raise ValueError(f"Table parente inconnue dans {entity.name}.")
    try:
        TopologicalSorter({e.name: e.parents for e in need.entities}).prepare()
    except CycleError:
        raise ValueError("Corrigez les dépendances circulaires entre tables.") from None


def check_actions(need: Need, features: list[Feature]) -> None:
    for attr, label in (("objectives", "objectifs"), ("rules", "règles")):
        missing = set(getattr(need, attr)) - {
            item for feature in features for item in getattr(feature, attr)
        }
        if missing:
            raise ValueError(
                f"Associez ces {label} aux fonctionnalités — "
                + ", ".join(sorted(missing))
            )
    if any(not feature.objectives for feature in features):
        raise ValueError(
            "Chaque fonctionnalité doit reprendre au moins un objectif exact."
        )


def check_tables(need: Need, db: Database) -> None:
    check_plan(need)
    tables = {t.name: t for t in db.tables}
    if len(tables) != len(db.tables) or set(tables) != {e.name for e in need.entities}:
        raise ValueError(
            "Tables attendues — " + ", ".join(e.name for e in need.entities)
        )
    for entity in need.entities:
        columns = tables[entity.name].columns
        actual = {c.name for c in columns}
        expected = set(entity.fields)
        if len(actual) != len(columns) or expected != actual:
            raise ValueError(
                f"Champs attendus dans {entity.name} — " + ", ".join(entity.fields)
            )
        parents = {c.references.split(".")[0] for c in columns if c.references}
        if parents != set(entity.parents):
            raise ValueError(
                f"Tables parentes attendues pour {entity.name} — "
                + (", ".join(entity.parents) or "aucune")
            )
