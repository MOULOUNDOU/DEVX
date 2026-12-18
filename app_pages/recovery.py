import streamlit as st

from components.auth import access_page, confirmed, password_inputs
from components.layout import go
from services.account_service import AccountError, reset_password

with access_page(
    "Mot de passe oublié", "Utilisez le code reçu à la création de votre compte local."
):
    if "replacement_code" in st.session_state:
        st.success("Mot de passe modifié. Conservez ce nouveau code à usage unique.")
        st.code(st.session_state.replacement_code, language=None, wrap_lines=True)
    else:
        with st.form("recover", border=False):
            email = st.text_input(
                "Adresse e-mail",
                type="email",
                autocomplete="username",
                key="reset_email",
            )
            code = st.text_input(
                "Code de récupération",
                type="password",
                autocomplete="off",
                key="reset_code",
            )
            password, confirm = password_inputs("reset")
            submitted = st.form_submit_button(
                "Réinitialiser le mot de passe",
                type="primary",
                width="stretch",
                key="reset_submit",
            )
        if submitted:
            try:
                st.session_state.replacement_code = reset_password(
                    email, code, confirmed(password, confirm)
                )
                st.rerun()
            except AccountError as exc:
                st.error(str(exc))
        st.caption(
            "Sans ce code, vous pouvez encore changer votre mot de passe depuis les paramètres si vous connaissez l’ancien."
        )
    if st.button(
        "Retour à la connexion",
        icon=":material/arrow_back:",
        key="back_login",
        width="stretch",
    ):
        if st.session_state.pop("replacement_code", None):
            st.session_state.reset_done = True
        go("login")
