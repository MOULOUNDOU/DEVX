import streamlit as st

from components.auth import access_page, enter
from components.layout import go
from components.ui import html
from services.account_service import Account, AccountError, authenticate

with access_page("Connexion", "Retrouvez vos projets et vos livrables DEVX."):
    if st.session_state.pop("reset_done", False):
        st.success("Mot de passe modifié. Vous pouvez vous connecter.")
    with st.form("login_form", border=False):
        email = st.text_input(
            "Adresse e-mail",
            type="email",
            placeholder="vous@exemple.com",
            autocomplete="username",
            icon=":material/mail:",
            key="login_email",
        )
        password = st.text_input(
            "Mot de passe",
            type="password",
            autocomplete="current-password",
            placeholder="Votre mot de passe",
            icon=":material/lock:",
            key="login_password",
        )
        submit = st.form_submit_button(
            "Se connecter",
            key="login_submit",
            type="primary",
            width="stretch",
            icon=":material/arrow_forward:",
            icon_position="right",
        )
    if submit:
        try:
            enter(authenticate(email, password))
        except AccountError as exc:
            st.error(str(exc))
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        gap="xsmall",
    ):
        if st.button("Créer un compte", type="tertiary", key="to_register"):
            go("register")
        if st.button("Mot de passe oublié ?", type="tertiary", key="forgot"):
            go("recovery")
    html('<div class="auth-divider">ou</div>')
    if st.button(
        "Continuer en mode invité",
        icon=":material/person_outline:",
        key="guest",
        width="stretch",
    ):
        enter(Account())
    html(
        '<div class="auth-caption">Essayez la démo sans compte. Les projets invités restent dans cet onglet.</div>'
    )
