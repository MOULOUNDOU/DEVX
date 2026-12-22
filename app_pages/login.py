from time import monotonic, sleep

import streamlit as st

from components.auth import access_page, enter
from components.branding import devx_logo_image
from components.layout import go
from components.ui import html
from services.account_service import Account, AccountError, authenticate

LOGIN_SECONDS = 3

# En dehors du panneau animé pour couvrir toute la fenêtre, même sur mobile.
loading = st.empty()


def sign_in(email: str, password: str) -> None:
    loading.html(
        f'<div class="dx-login-loading" role="status" style="--duration:{LOGIN_SECONDS}s">'
        + devx_logo_image("dx-login-logo", "DEVX", variant="dark")
        + '<div class="dx-login-track" aria-hidden="true"></div>'
        + "<span>Connexion en cours…</span></div>"
    )
    deadline = monotonic() + LOGIN_SECONDS
    try:
        account = authenticate(email, password)
    finally:
        sleep(max(0, deadline - monotonic()))
    # Le changement de page remplace directement le logo par l'espace de travail.
    enter(account)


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
            sign_in(email, password)
        except AccountError as exc:
            loading.empty()
            st.error(str(exc))
        except Exception:
            loading.empty()
            raise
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
