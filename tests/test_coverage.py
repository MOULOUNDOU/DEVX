"""Cohérence du périmètre confirmé, des corrections et des exports."""

import json
from io import BytesIO
from zipfile import ZipFile

import pytest

from agent.coverage import check_plan
from agent.tool_registry import ANALYZE, CHECK, LIST, MODEL, SPECIFY, SQL, execute
from models.database_schema import Column, Database, Table
from models.project import Entity, Feature, Need, Project
from services.exports import bundle
from services.project_service import update_feature, update_model
from services.storage_service import export_project, restore_project
from tools.sql_generator import generer_sql


def brief():
    return Need(
        problem="Les livres sont difficiles à retrouver.",
        actors=["Libraire"],
        objectives=["Référencer un livre"],
        rules=["Un seul auteur par livre"],
        entities=[
            Entity(name="auteurs", fields=["id", "nom"], parents=[]),
            Entity(
                name="livres", fields=["id", "titre", "auteur_id"], parents=["auteurs"]
            ),
        ],
    )


@pytest.mark.parametrize(
    "fault", ["reserved", "duplicate", "fields", "parent", "cycle", "repeated"]
)
def test_invalid_plan_never_replaces_analysis(fault):
    p = Project(name="Test", description="Suivi des livres")
    n = brief()
    author, book = n.entities
    if fault == "reserved":
        book.name = "SQLite_books"
    elif fault == "duplicate":
        book.name = "AUTEURS"
    elif fault == "fields":
        book.fields.append("TITRE")
    elif fault == "parent":
        book.parents = ["inconnu"]
    elif fault == "cycle":
        author.parents = ["livres"]
    else:
        book.parents *= 2
    args = {"need": n.model_dump(exclude={"confirmed"}), "suggestions": []}
    with pytest.raises(ValueError):
        execute(p, ANALYZE, json.dumps(args), confirm=False, done=set())
    assert not p.need.entities and not p.trace


def test_incomplete_analysis_may_ask_about_missing_tables():
    check_plan(Need(questions=["Quelles données faut-il garder ?"]))


@pytest.fixture
def project():
    n = brief()
    n.confirmed = True
    p = Project(name="Test", description="Suivi des livres", need=n)
    f = Feature(
        id="F01",
        name="Ajout",
        description="Ajouter un livre",
        priority="Haute",
        actor=n.actors[0],
        objectives=n.objectives,
        rules=n.rules,
    )
    pk = Column(name="id", type="INTEGER", primary_key=True)
    db = Database(
        tables=[
            Table(
                name="auteurs",
                feature_ids=[f.id],
                columns=[pk, Column(name="nom", type="TEXT")],
            ),
            Table(
                name="livres",
                feature_ids=[f.id],
                columns=[
                    pk,
                    Column(name="titre", type="TEXT"),
                    Column(name="auteur_id", type="INTEGER", references="auteurs.id"),
                ],
            ),
        ]
    )
    done = set()
    for name, args in [
        (SPECIFY, {}),
        (LIST, {"features": [f.model_dump(exclude={"validated"})]}),
        (MODEL, db.model_dump()),
        (SQL, {}),
        (CHECK, {}),
    ]:
        execute(p, name, json.dumps(args), confirm=True, done=done)
    return p


def test_portable_documents(project):
    p = restore_project(export_project(project))
    with ZipFile(BytesIO(bundle(p))) as archive:
        for file in ("01-analyse.md", "02-cahier-des-charges.md"):
            text = archive.read(file).decode()
            assert "Données et relations" in text and "→ auteurs" in text
        assert (
            "Objectif · Référencer un livre"
            in archive.read("03-fonctionnalites.md").decode()
        )


@pytest.mark.parametrize(
    "changes", [{"objectives": []}, {"objectives": ["Autre"]}, {"rules": []}]
)
def test_feature_cannot_orphan_a_commitment(project, changes):
    before = project.model_copy(deep=True)
    with pytest.raises(ValueError):
        update_feature(project, project.features[0].model_copy(update=changes))
    assert project == before


@pytest.mark.parametrize("change", ["table", "field", "relation"])
def test_reject_drift_even_with_matching_sql(project, change):
    db = project.database.model_copy(deep=True)
    book = db.tables[1]
    if change == "table":
        book.name = "editions"
    elif change == "field":
        book.columns[1].name = "libelle"
    else:
        book.columns[2].references = None
    before = project.model_copy(deep=True)
    with pytest.raises(ValueError):
        update_model(project, db.model_dump_json())
    assert project == before
    project.database = db
    project.sql = generer_sql(db)
    with pytest.raises(ValueError):
        restore_project(export_project(project))
    with pytest.raises(ValueError):
        bundle(project)
