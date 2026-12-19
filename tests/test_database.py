"""Vérifier le schéma et son DDL, exclusivement dans une base SQLite en mémoire."""

import sqlite3
from contextlib import closing

import pytest
from pydantic import ValidationError

from models.database_schema import Column, Database, Table
from models.project import Feature, Need
from tools.database import (
    associations,
    creer_schema_bd,
    diagram,
    relations,
    validate_database,
)
from tools.model_diagrams import model_dot
from tools.sql_generator import generer_sql


@pytest.fixture
def db() -> Database:
    # Ordre volontairement contraire aux dépendances.
    return Database(
        tables=[
            Table(
                name="emprunts",
                feature_ids=["F02"],
                columns=[
                    Column(name="id", type="INTEGER", primary_key=True),
                    Column(
                        name="exemplaire_id",
                        type="INTEGER",
                        references="exemplaires.id",
                    ),
                    Column(name="retour", type="TEXT", nullable=True),
                ],
            ),
            Table(
                name="exemplaires",
                feature_ids=["F01", "F02"],
                columns=[
                    Column(name="id", type="INTEGER", primary_key=True),
                    Column(name="livre_id", type="INTEGER", references="livres.id"),
                    Column(name="code", type="TEXT", unique=True),
                ],
            ),
            Table(
                name="livres",
                feature_ids=["F01"],
                columns=[
                    Column(name="id", type="INTEGER", primary_key=True),
                    Column(name="titre", type="TEXT"),
                ],
            ),
        ]
    )


def test_confirmation_et_couverture_des_fonctionnalites(db: Database):
    need = Need(
        problem="Suivi des prêts", actors=["Agent"], objectives=["Tracer les prêts"]
    )
    features = [
        Feature(id=key, name=name, description=name, actor="Agent", priority="Haute")
        for key, name in (("F01", "Gérer les livres"), ("F02", "Enregistrer les prêts"))
    ]
    with pytest.raises(ValueError, match="Confirmez"):
        creer_schema_bd(need, features, db)
    need.confirmed = True
    result = creer_schema_bd(need, features, db)
    assert [table.name for table in result.tables] == [
        "livres",
        "exemplaires",
        "emprunts",
    ]
    assert generer_sql(result) == generer_sql(db)
    db.tables[0].feature_ids = ["F03"]
    db.tables[1].feature_ids = ["F01"]
    errors = validate_database(db, features)
    assert any("F02" in error for error in errors)
    assert any("F03" in error for error in errors)
    with pytest.raises(ValueError, match="F02"):
        creer_schema_bd(need, features, db)


@pytest.mark.parametrize(
    "field, value",
    [
        ("name", "titre; DROP TABLE livres"),
        ("type", "TEXT DEFAULT 0"),
        ("references", "livres.id, autre"),
        ("unique", "false"),
        ("sql", "SELECT 1"),
    ],
)
def test_champs_non_autorises(db: Database, field, value):
    data = db.model_dump()
    data["tables"][0]["columns"][1][field] = value
    with pytest.raises(ValidationError):
        Database.model_validate(data)


def test_validation_apres_edition_en_memoire(db: Database):
    db.tables[1].name = "sqlite_invalide"
    db.tables[2].name = "Emprunts"
    db.tables[0].columns[1].name = "ID"
    db.tables[0].columns[0].nullable = True
    db.tables[1].columns[1].primary_key = True
    db.tables[2].columns[0].primary_key = False
    errors = validate_database(db)
    assert sum("exactement une clé primaire" in error for error in errors) == 2
    assert sum("en double" in error for error in errors) == 2
    assert any("NULL" in error for error in errors)
    assert any("réservé" in error for error in errors)
    with pytest.raises(ValueError):
        generer_sql(db)
    db.tables[2].name = 'x"); DROP TABLE emprunts; --'
    with pytest.raises(ValueError, match="nom"):
        generer_sql(db)
    with pytest.raises(ValueError):
        diagram(db)
    with pytest.raises(ValueError):
        model_dot(db, conceptual=True)


@pytest.mark.parametrize(
    "reference, error",
    [
        ("fantome.id", "Table référencée inexistante"),
        ("exemplaires.inconnu", "Colonne référencée inexistante"),
        ("livres.titre", "primaire ou unique"),
        ("exemplaires.code", "Types incompatibles"),
        ("emprunts.id", "circulaire"),
    ],
)
def test_cle_etrangere_invalide(db: Database, reference, error):
    db.tables[0].columns[1].references = reference
    with pytest.raises(ValueError, match=error):
        generer_sql(db)


def test_cycle_indirect(db: Database):
    db.tables[2].columns.append(
        Column(name="pret", type="INTEGER", references="emprunts.id")
    )
    with pytest.raises(ValueError, match="circulaire"):
        generer_sql(db)


def test_diagramme_et_cardinalites(db: Database):
    assert '"livres" ||..o{ "exemplaires"' in diagram(db)
    assert len(relations(db)) == 2
    assert any("0..N" in line and "livres.id" in line for line in relations(db))
    db.tables[0].columns[1] = Column(
        name="fk",
        type="TEXT",
        references="exemplaires.code",
        nullable=True,
        unique=True,
    )
    assert '"exemplaires" |o..o| "emprunts"' in diagram(db)
    assert "TEXT `fk` FK, UK" in diagram(db)
    assert any(
        "0..1 cible" in line and "0..1 ligne par" in line for line in relations(db)
    )


def test_mcd_distingue_les_roles_et_les_participations(db: Database):
    db.tables[0].columns.append(
        Column(
            name="remplacement_id",
            type="INTEGER",
            nullable=True,
            unique=True,
            references="exemplaires.id",
        )
    )
    links = {a.field: a for a in associations(db)}
    required = links["exemplaire_id"]
    optional = links["remplacement_id"]
    assert (required.source_card, required.target_card) == ("1,1", "0,N")
    assert (optional.source_card, optional.target_card) == ("0,1", "0,1")
    mcd = model_dot(db, conceptual=True, focus="emprunts")
    assert "A pour exemplaire" in mcd and "A pour remplacement" in mcd
    assert "t_livres" not in mcd and "t_exemplaires" in mcd
    assert "exemplaire_id" not in mcd and "INTEGER" not in mcd
    assert mcd.count("<U>id</U>") == 2 and mcd.count('label="0,1"') == 2
    schema = model_dot(db, conceptual=False)
    assert "t_exemplaires:ref_id:e -> t_emprunts:key_remplacement_id:w" in schema
    assert "FK UK" in schema and "<B></B>" not in schema


def test_mcd_identifiant_partage_et_entite_isolee(db: Database):
    db.tables[0].columns[0].references = "livres.id"
    db.tables[0].columns.pop(1)
    db.tables[1].columns.pop(1)
    (link,) = associations(db)
    assert (link.source_card, link.target_card) == ("1,1", "0,1")
    mcd = model_dot(db, conceptual=True)
    assert mcd.count("<U>id</U>") == 3
    assert "Dépend de" in mcd
    isolated = model_dot(db, conceptual=True, focus="exemplaires")
    assert "t_exemplaires" in isolated and " -> " not in isolated


def test_sql_reproductible_en_memoire(db: Database):
    db.tables[0].description = 'DROP TABLE "livres";'
    db.tables[0].columns[2].name = "returning"  # Mot-clé SQLite.
    script = generer_sql(db)
    assert script.count("CREATE TABLE") == len(db.tables)
    assert "DROP" not in script
    assert script == generer_sql(Database(tables=list(reversed(db.tables))))
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(script)
        assert connection.execute("PRAGMA foreign_keys").fetchone() == (1,)
        for table in db.tables:
            columns = connection.execute(
                'SELECT name, type, "notnull", pk FROM pragma_table_info(?)',
                (table.name,),
            ).fetchall()
            assert columns == [
                (c.name, c.type, not c.nullable, c.primary_key) for c in table.columns
            ]
            refs = connection.execute(
                'SELECT "from", "table", "to" FROM pragma_foreign_key_list(?)',
                (table.name,),
            ).fetchall()
            assert set(refs) == {
                (c.name, *c.references.split("."))
                for c in table.columns
                if c.references
            }
        connection.execute("INSERT INTO livres VALUES (1, 'Mathématiques')")
        connection.execute("INSERT INTO exemplaires VALUES (2, 1, 'E01')")
        connection.execute("INSERT INTO emprunts VALUES (3, 2, NULL)")
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            connection.execute("INSERT INTO exemplaires VALUES (4, 1, 'E01')")
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            connection.execute("INSERT INTO emprunts VALUES (5, 42, NULL)")
