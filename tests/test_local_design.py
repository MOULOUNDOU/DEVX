from io import BytesIO
from zipfile import ZipFile

import pytest

from services.exports import bundle, markdown
from services.local_design import prepare
from services.project_service import (
    Settings,
    new_project,
    process,
    queue,
    update_feature,
)
from services.storage_service import export_project, restore_project


def test_local_generation_and_portable_delivery():
    p = new_project("Atelier", "Suivre les réparations")
    args = (
        "Suivre les dossiers",
        "Technicien\nClient",
        "Créer un dossier\nSuivre l’avancement",
        "Une référence par dossier",
        "dossiers",
        "reference, statut",
    )
    prepare(p, *args)
    assert p.need.ready and not p.need.confirmed and not p.sql
    with pytest.raises(ValueError):
        bundle(p)
    p = restore_project(export_project(p))
    queue(p, confirm=True)
    p = process(p, Settings(offline=True))
    assert p.progress == 100 and p.features[0].actor == "Technicien"
    assert p.database and 'CREATE TABLE "dossiers"' in p.sql
    with ZipFile(BytesIO(bundle(p))) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == 7
        assert b"Dossiers" in archive.read("04-mcd.dot")
        assert b"INTEGER" in archive.read("04-schema.dot")
        assert p.sql == archive.read("05-schema.sql").decode()
        assert (
            "Une référence par dossier"
            in archive.read("02-cahier-des-charges.md").decode()
        )
        assert "Je confirme le besoin" not in archive.read("01-analyse.md").decode()
    update_feature(p, p.features[0].model_copy(update={"priority": "Basse"}))
    with pytest.raises(ValueError):
        bundle(p)
    prepare(p, *args[:-1], "reference, statut, date")
    assert not p.need.confirmed and not p.features and p.stale


@pytest.mark.parametrize(
    "field", ["id", "ID", "nom, NOM", "titre) DROP", "", "titre anomalie"]
)
def test_bad_field_keeps_project_unchanged(field):
    p = new_project("Atelier", "Réparations")
    original = p.model_copy(deep=True)
    with pytest.raises(ValueError):
        prepare(
            p,
            "Gérer les dossiers",
            "Employé",
            "Créer un dossier",
            "",
            "dossiers",
            field,
        )
    assert p == original


def test_markdown_export_escapes_project_text():
    p = new_project("Un projet", "<img src=x> ![test](url)")
    text = markdown(p, "summary")
    assert "<img" not in text and "![" not in text
