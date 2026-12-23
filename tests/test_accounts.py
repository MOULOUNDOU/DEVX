"""Aucun compte de test n'est créé dans l'espace de l'utilisateur."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from services import account_service as accounts
from services import workspace_service as store
from services.project_service import ASSISTANT_UNAVAILABLE, new_project

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"
PASSWORD = "choisi-pour-le-test"
EMAIL = "awa@example.org"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("DEVX_DB_PATH", str(tmp_path / "test.sqlite3"))
    monkeypatch.setenv("DEMO_MODE", "true")


def client():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception and app.button("login_submit")
    return app


def profile(email=EMAIL):
    return accounts.Account(first="Awa", last="Ndiaye", email=email, school="ISI")


def test_guest_cannot_use_groq_key(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_poste")
    app = client()
    app.button("guest").click().run()
    app.switch_page("app_pages/settings.py").run()
    assert not app.exception
    assert not any(b.key == "test_grok" for b in app.button)
    assert not any(t.key == "groq_token" for t in app.text_input)
    app.button("nav_create").click().run()
    assert not app.exception and not any(b.key == "create_local" for b in app.button)


def test_server_key_is_used_without_user_configuration(monkeypatch):
    from agent import provider

    calls = []

    def analyze(p, **kwargs):
        calls.append((kwargs["model"], kwargs["api_key"]))
        p.trace.append("analyser_besoin")
        return "Test terminé"

    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setattr(provider, "respond", analyze)
    accounts.register(profile(), PASSWORD)
    app = client()
    app.text_input("login_email").set_value(EMAIL)
    app.text_input("login_password").set_value(PASSWORD)
    app.button("login_submit").click().run()
    app.switch_page("app_pages/settings.py").run()
    assert not app.exception
    assert not any(b.key == "test_grok" for b in app.button)
    assert not app.text_input and app.button("change_password_toggle")
    assert {h.value for h in app.header} == {"Préférences", "Compte et accès"}
    assert not calls
    app.button("nav_create").click().run()
    assert any("service externe" in c.value for c in app.caption)
    assert all("Groq" not in c.value for c in app.caption)
    app.button("example_2").click().run()
    app.button("create_project").click().run()
    assert not app.exception and calls == [("openai/gpt-oss-20b", "gsk_test")]
    assert not any(e.label == "Outils appelés" for e in app.expander)
    p = app.session_state["projects"][app.session_state["active"]]
    assert "gsk_test" not in p.model_dump_json()
    app.button("logout").click().run()
    assert "_groq_key" not in app.session_state


@pytest.mark.parametrize("direct", [True, False])
def test_local_choice_and_recovery_with_ai_configured(monkeypatch, direct):
    from agent import provider

    calls = []

    def exhausted(*args, **kwargs):
        calls.append(True)
        raise provider.ProviderError(provider.CREDITS)

    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.setattr(provider, "respond", exhausted)
    accounts.register(profile(), PASSWORD)
    app = client()
    app.text_input("login_email").set_value(EMAIL)
    app.text_input("login_password").set_value(PASSWORD)
    app.button("login_submit").click().run()
    app.button("nav_create").click().run()
    app.button("example_2").click().run()
    app.button("create_local" if direct else "create_project").click().run()
    pid = app.session_state["active"]
    if not direct:
        assert app.error[0].value == ASSISTANT_UNAVAILABLE
        assert (
            provider.CREDITS not in app.session_state["projects"][pid].model_dump_json()
        )
        app.button("continue_local").click().run()
    assert not app.exception and not app.error
    app.button("local_save").click().run()
    app.button("confirm").click().run()
    project = app.session_state["projects"][pid]
    assert project.progress == 100 and '"articles"' in project.sql
    assert project.messages[0].content == project.description
    assert app.session_state["active"] == pid
    app.switch_page("app_pages/sql_generator.py").run()
    assert not app.exception and app.download_button("download_bundle")
    assert len(calls) == (0 if direct else 1)


def test_previous_provider_diagnostic_is_not_displayed():
    account, _ = accounts.register(profile(), PASSWORD)
    project = new_project("Stock", "Organiser les articles")
    project.failure = "Groq indisponible. Vérifiez GROQ_API_KEY."
    store.store_project(account, project, 0)
    restored = store.load_projects(account)[0][project.id]
    assert restored.pending and restored.failure
    assert "Groq" not in restored.failure and "GROQ_API_KEY" not in restored.failure
    assert restored.messages == project.messages


def test_password_storage_recovery_and_invalidation():
    user, code = accounts.register(profile(), PASSWORD)
    assert accounts.authenticate(EMAIL.upper(), PASSWORD) == user
    with accounts.connection() as db:
        row = dict(db.execute("SELECT * FROM accounts").fetchone())
        assert PASSWORD not in str(row) and code not in str(row)
    with pytest.raises(accounts.AccountError):
        accounts.register(profile(EMAIL.upper()), PASSWORD)
    with pytest.raises(accounts.AccountError):
        accounts.reset_password(EMAIL, "incorrect", PASSWORD)
    new_code = accounts.reset_password(EMAIL, code, PASSWORD + "2")
    assert code != new_code and not accounts.is_current(user)
    with pytest.raises(accounts.AccountError):
        accounts.reset_password(EMAIL, code, PASSWORD)
    with pytest.raises(accounts.AccountError):
        accounts.authenticate(EMAIL, PASSWORD)
    fresh = accounts.authenticate(EMAIL, PASSWORD + "2")
    changed = accounts.change_password(fresh, PASSWORD + "2", PASSWORD + "3")
    assert accounts.is_current(changed) and not accounts.is_current(fresh)


def test_project_ownership_conflicts_and_seen_state():
    first, _ = accounts.register(profile(), PASSWORD)
    other, _ = accounts.register(profile("other@example.org"), PASSWORD)
    project = new_project("A", "Gestion des rendez-vous")
    assert store.store_project(first, project, 0) == 1
    projects, revisions, seen = store.load_projects(first)
    assert projects[project.id].failure and not seen
    store.mark_seen(first, revisions)
    assert store.load_projects(first)[2] == {project.id}
    assert not store.load_projects(other)[0]
    assert not store.load_projects(accounts.Account())[0]
    with pytest.raises(accounts.ConflictError):
        store.delete_project(other, project.id, 1)
    assert store.store_project(first, project, 1) == 2
    with pytest.raises(accounts.ConflictError):
        store.store_project(first, project, 1)
    with pytest.raises(accounts.ConflictError):
        store.delete_project(first, project.id, 1)
    store.delete_project(first, project.id, 2)
    assert not store.load_projects(first)[0]


def test_guards_guest_and_reset_form():
    app = client()
    app.switch_page("app_pages/settings.py").run()
    assert app.button("login_submit") and not app.sidebar.page_link
    app.button("guest").click().run()
    assert not app.exception and app.button("save_settings")
    app.button("logout").click().run()
    assert app.button("login_submit") and "account" not in app.session_state
    _, code = accounts.register(profile(), PASSWORD)
    app.button("forgot").click().run()
    for key, value in (
        ("email", EMAIL),
        ("code", code),
        ("password", PASSWORD + "4"),
        ("confirm", PASSWORD + "4"),
    ):
        app.text_input("reset_" + key).set_value(value)
    app.button("reset_submit").click().run()
    assert not app.exception and app.code[0].value.strip() != code
    app.button("back_login").click().run()
    assert accounts.authenticate(EMAIL, PASSWORD + "4").email == EMAIL


def test_signup_edit_persist_and_logout():
    app = client()
    app.button("to_register").click().run()
    for key, value in (
        ("first", "Awa"),
        ("last", "Ndiaye"),
        ("email", EMAIL),
        ("password", PASSWORD),
        ("confirm", "différent"),
    ):
        app.text_input("register_" + key).set_value(value)
    app.button("register_submit").click().run()
    assert app.error and not app.exception
    app.text_input("register_confirm").set_value(PASSWORD)
    app.button("register_submit").click().run()
    assert app.button("dismiss_recovery")
    app.button("dismiss_recovery").click().run()
    app.switch_page("app_pages/profile.py").run()
    app.text_input("profile_first").set_value("Aïda")
    app.button("save_profile").click().run()
    assert not app.exception and app.success
    app.switch_page("app_pages/settings.py").run()
    app.toggle("line_numbers").set_value(False)
    app.button("save_settings").click().run()
    app.button("nav_create").click().run()
    app.button("example_2").click().run()
    app.button("create_project").click().run()
    assert not app.exception and not app.error
    app.button("local_save").click().run()
    assert not app.exception and not app.error
    app.button("confirm").click().run()
    pid = app.session_state["active"]
    project = app.session_state["projects"][pid]
    assert project.progress == 100 and '"articles"' in project.sql
    app.switch_page("app_pages/features.py").run()
    app.button("review_features").click().run()
    app.button("top_notifications").click().run()
    app.button("mark_all_notifications").click().run()
    assert app.session_state["seen"] == {pid}
    app.button("logout").click().run()
    assert not app.session_state["projects"] and not app.sidebar.page_link
    assert (
        "account" not in app.session_state and "recovery_code" not in app.session_state
    )
    app.text_input("login_email").set_value(EMAIL)
    app.text_input("login_password").set_value("invalide")
    app.button("login_submit").click().run()
    assert app.error and not app.session_state["projects"]
    app.text_input("login_password").set_value(PASSWORD)
    app.button("login_submit").click().run()
    assert not app.exception and not app.error
    assert app.session_state["account"].first == "Aïda"
    assert not app.session_state["account"].line_numbers
    assert app.session_state["seen"] == {pid}
    restored = app.session_state["projects"][pid]
    assert "features" in restored.reviewed and restored.sql == project.sql
    assert app.session_state["active"] == pid
    app.switch_page("app_pages/projects.py").run()
    app.button("rename_" + pid).click().run()
    app.text_input[-1].set_value("Projet corrigé")
    app.form_submit_button[-1].click().run()
    assert (
        store.load_projects(app.session_state["account"])[0][pid].name
        == "Projet corrigé"
    )
    app.button("del_" + pid).click().run()
    app.button("delete_yes").click().run()
    assert (
        not app.exception and not store.load_projects(app.session_state["account"])[0]
    )
