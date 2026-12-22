"""Tests applicatifs du parcours complet, des révisions et des frontières de session."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from agent.demo import IDEA
from components.layout import PAGES
from models.project import Need
from services.project_service import (
    Settings,
    new_project,
    process,
    queue,
    update_feature,
)
from services.storage_service import export_project, restore_project
from tools.features import generer_fonctionnalites
from tools.requirements import analyser_besoin, generer_cahier_charges
from tools.sql_generator import generer_sql
from tools.validator import verifier_resultats

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def guided():
    p = process(new_project("École", IDEA, demo=True), Settings())
    for _ in range(5):
        queue(p, p.suggestions[0])
        p = process(p, Settings())
    assert p.need.ready and not p.need.confirmed
    assert "À confirmer" in p.statuses.values() and not p.sql
    queue(p, confirm=True)
    return process(p, Settings())


def test_round_trip_and_revision():
    first = guided()
    copy = restore_project(export_project(first))
    assert first.id != copy.id
    assert first.messages == copy.messages and not copy.trace
    assert copy.database and copy.sql == generer_sql(copy.database)
    assert len(copy.requirements) == 11 and copy.progress == 100
    queue(copy, "5 livres pendant 21 jours")
    revised = process(copy, Settings())
    assert (
        revised.stale
        and not revised.sql
        and not revised.requirements
        and not revised.database
    )
    assert "À corriger" in revised.statuses.values()
    assert first.progress == 100 and "14 jours" in str(first.need.rules)
    queue(revised, confirm=True)
    result = process(revised, Settings())
    assert result.progress == 100 and not result.report.errors
    assert "14 jours" not in str(result.requirements) and "21 jours" in str(
        result.requirements
    )
    assert len(result.messages) == len(first.messages) + 4
    assert process(result, Settings()) is result


@pytest.mark.parametrize(
    "change",
    [
        {"sql": "DROP TABLE test;"},
        {"features": []},
        {"requirements": {}},
        {"suggestions": [""]},
        {"suggestions": ["a" * 8000]},
        {"database": None},
        {"api_key": "inconnu"},
    ],
)
def test_invalid_backup(change):
    data = guided().model_dump(mode="json")
    data.update(change)
    with pytest.raises(ValueError, match="non valide"):
        restore_project(json.dumps(data).encode())


def test_contradiction_and_missing_fields():
    p = new_project("", "Une application")
    need = analyser_besoin(p.description, p.messages, Need())
    assert len(need.questions) == 3 and not need.ready
    with pytest.raises(ValueError):
        generer_cahier_charges(need)
    p.revise(
        analyser_besoin(
            p.description,
            p.messages,
            Need(assumptions=["Quota de 3"], rules=["Quota de 3"]),
        )
    )
    assert not p.need.ready and p.need.contradictions
    restored = restore_project(export_project(p))
    assert restored.need.contradictions and not restored.pending
    with pytest.raises(ValueError):
        queue(restored, confirm=True)


def test_modified_demo_state():
    p = guided()
    p.demo_state["days"] = "9999"
    with pytest.raises(ValueError, match="non valide"):
        restore_project(export_project(p))


def test_no_key_or_duplicate():
    p = new_project("Stock", "Je veux suivre les entrées.")
    result = process(p, Settings())
    assert "indisponible" in result.failure and result.pending
    assert len(process(result, Settings()).messages) == 1
    with pytest.raises(ValueError):
        queue(p, "Un autre message")


def test_inconsistent_feature_or_document():
    p = guided()
    for changes in ({"actor": "Intrus"}, {"rules": ["Emprunts illimités"]}):
        f = p.features[0].model_copy(update=changes)
        with pytest.raises(ValueError):
            update_feature(p, f)
    with pytest.raises(ValueError):
        generer_fonctionnalites(p.need, [p.features[0], p.features[0]])
    p.requirements["Règles de gestion"] = ["Quota remplacé"]
    assert verifier_resultats(p).contradictions


def test_isolated_projects_and_recovery_during_discussion():
    p = process(new_project("Fac", IDEA, demo=True), Settings())
    p2 = process(new_project("Campus", IDEA, demo=True), Settings())
    queue(p, p.suggestions[0])
    p = process(p, Settings())
    assert p2.id != p.id and not p2.need.problem and len(p2.messages) == 2
    restored = restore_project(export_project(p))
    queue(restored, restored.suggestions[0])
    assert process(restored, Settings()).need.actors
    assert len(p.messages) == 4 and not p.need.actors


def test_chat_switching_keeps_each_project_and_its_messages(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.button("guest").click().run()
    navigation = [item.proto.page for item in app.sidebar.page_link]
    assert navigation.count(PAGES["assistant"][2]) == 1
    app.switch_page("app_pages/assistant.py").run()
    assert [item.proto.page for item in app.sidebar.page_link] == navigation
    app.button("ex_0").click().run()
    assert [item.proto.page for item in app.sidebar.page_link] == navigation
    assert [btn.key for btn in app.sidebar.button] == ["nav_create", "logout"]
    demo = app.session_state["active"]
    messages = list(app.session_state["projects"][demo].messages)
    app.button("new_conversation").click().run()
    assert app.session_state["active"] is None
    app.text_input("chat_name").set_value("Équipe de gestion").run()
    app.chat_input("idea_chat").set_value("Suivre les articles du magasin").run()
    stock = app.session_state["active"]
    assert (
        stock != demo
        and app.session_state["projects"][stock].name == "Équipe de gestion"
    )
    app.button("chat_history").click().run()
    app.button("chat_open_" + demo).click().run()
    assert not app.exception and app.session_state["active"] == demo
    assert app.session_state["projects"][demo].messages == messages
    app.button("new_conversation").click().run()
    assert not app.text_input("chat_name").value
    app.button("chat_history").click().run()
    app.button("chat_open_" + stock).click().run()
    assert not app.exception and app.session_state["active"] == stock


def test_streamlit_creation_confirmation_and_pages(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    app.button(key="guest").click().run()
    app.button(key="create").click().run()
    app.text_input(key="project_title").set_value("Projet étudiant")
    app.text_area(key="idea").set_value(IDEA)
    app.button(key="create_project").click().run()
    pid = app.session_state["active"]
    for i in range(5):
        assert not app.exception and not app.session_state["projects"][pid].sql
        app.button(key=f"choice_{pid}_{(i + 1) * 2}_0").click().run()
    app.button(key="confirm").click().run()
    result = app.session_state["projects"][pid]
    assert result.progress == 100 and result.need.confirmed and result.sql
    for path, *_ in PAGES.values():
        app.switch_page("app_pages/" + path + ".py").run()
        assert not app.exception, path
    assert app.session_state["projects"][pid].messages == result.messages
    other = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not other.session_state["projects"] and other.session_state["active"] is None
