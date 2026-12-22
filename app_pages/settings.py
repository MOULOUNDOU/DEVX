import streamlit as st

from components.auth import confirmed, password_inputs
from components.layout import exit_workspace, link
from components.session import update_account, user
from components.ui import section_title
from services.account_service import AccountError, change_password

person = user()
section_title("Paramètres", "Gérez vos préférences et la sécurité de votre compte.")
if st.session_state.pop("password_updated", False):
    st.success("Mot de passe modifié. Les autres sessions devront se reconnecter.")
if st.session_state.pop("settings_saved", False):
    st.success("Préférences enregistrées.")


@st.dialog("Modifier le mot de passe")
def password_dialog():
    with st.form("password_form", border=False):
        old = st.text_input(
            "Mot de passe actuel",
            key="old_password",
            type="password",
            autocomplete="current-password",
        )
        new, confirm = password_inputs("change")
        if st.form_submit_button(
            "Mettre à jour", type="primary", key="update_password"
        ):
            try:
                st.session_state.account = change_password(
                    user(), old, confirmed(new, confirm)
                )
                st.session_state.password_updated = True
                st.rerun()
            except AccountError as exc:
                st.error(str(exc))


with st.grid(2, min_column_width=310):
    with st.container(border=True, key="panel_preferences", height="stretch"):
        st.header("Préférences", icon=":material/tune:", anchor=False)
        with st.form("preferences", border=False):
            notify = st.toggle(
                "Afficher le nombre de notifications non lues",
                value=person.notify,
                key="notify",
            )
            lines = st.toggle(
                "Numéroter les lignes du script SQL",
                value=person.line_numbers,
                key="line_numbers",
            )
            resume = person.resume
            if person.id:
                resume = st.toggle(
                    "Rouvrir le dernier projet modifié à la connexion",
                    value=person.resume,
                    key="resume",
                )
            else:
                st.caption("En mode invité, les préférences s’appliquent à cet onglet.")
            if st.form_submit_button(
                "Enregistrer les préférences", type="primary", key="save_settings"
            ):
                update_account(
                    person.model_copy(
                        update={
                            "notify": notify,
                            "resume": resume,
                            "line_numbers": lines,
                        }
                    )
                )
                st.session_state.settings_saved = True
                st.rerun()
    with st.container(border=True, key="panel_security", height="stretch"):
        st.header("Compte et accès", icon=":material/lock:", anchor=False)
        if person.id:
            st.text(person.email)
            st.caption(
                "Conservez votre code de récupération pour réinitialiser votre mot de passe en cas d’oubli."
            )
            if st.button("Modifier le mot de passe", key="change_password_toggle"):
                password_dialog()
        else:
            st.write(
                "Créez un compte pour retrouver vos projets à votre prochaine connexion."
            )
            if st.button("Créer un compte"):
                exit_workspace("register")
        link("profile")
