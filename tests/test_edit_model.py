"""Parcours de relecture humaine, d'édition et de refus d'un script obsolète."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from services.project_service import update_feature
from tests.test_demo import complete, start
from tools.sql_generator import generer_sql

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_modifier_une_table_met_a_jour_les_references_et_le_script():
    p = start()
    complete(p)
    app = AppTest.from_file(str(APP), default_timeout=25).run()
    app.button("guest").click().run()
    app.session_state["projects"] = {p.id: p}
    app.session_state["active"] = p.id
    app.switch_page("app_pages/data_model.py").run()
    assert not app.exception and app.download_button(key="download_model")
    assert app.download_button(key="download_mcd")
    app.selectbox("focus_mcd").select("livres").run()
    assert not app.exception and len(app.dataframe[0].value) == 3
    app.session_state["model_views"] = "Schéma relationnel"
    app.run()
    assert not app.exception and app.download_button(key="download_schema")
    app.session_state["model_views"] = "Tables"
    app.run()
    assert p.database and len(app.dataframe) == len(p.database.tables)
    app.session_state["model_views"] = "Modifier"
    app.run()
    app.selectbox(key="edit_table_" + p.id).select("auteurs").run()
    assert app.data_editor

    # Le formulaire ne publie jamais un brouillon en erreur.
    original_sql = p.sql
    app.text_input[0].set_value("livres")
    app.button(key="save_table").click().run()
    assert app.error and p.sql == original_sql
    app.text_input[0].set_value("ecrivains")
    editor_key = app.data_editor[0].key
    assert editor_key
    app.session_state[editor_key] = {
        "edited_rows": {},
        "deleted_rows": [],
        "added_rows": [
            {
                "name": "pays",
                "type": "TEXT",
                "nullable": True,
                "primary_key": False,
                "unique": False,
                "references": "",
            }
        ],
    }
    app.button(key="save_table").click().run()
    assert not app.exception and not app.error
    assert 'REFERENCES "ecrivains"' in p.sql and '"auteurs"' not in p.sql
    assert '"pays" TEXT' in p.sql
    assert p.sql == generer_sql(p.database)
    app.switch_page("app_pages/sql_generator.py").run()
    assert not app.exception and app.download_button(key="download_sql")
    assert app.code[0].value.strip() == p.sql.strip()


def test_un_changement_de_fonctionnalite_suspend_le_telechargement():
    p = start()
    complete(p)
    update_feature(p, p.features[0].model_copy(update={"priority": "Basse"}))
    assert p.stale and not p.sql
    app = AppTest.from_file(str(APP), default_timeout=25).run()
    app.button("guest").click().run()
    app.session_state["projects"] = {p.id: p}
    app.session_state["active"] = p.id
    app.switch_page("app_pages/sql_generator.py").run()
    assert app.warning and not app.download_button
    app.switch_page("app_pages/data_model.py").run()
    assert app.download_button("download_mcd").disabled
    app.button(key="recheck_model").click().run()
    assert not app.exception and not p.stale and p.sql
    p.sql += "-- modification externe"
    app.switch_page("app_pages/sql_generator.py").run()
    assert app.warning and not app.download_button and not app.code
