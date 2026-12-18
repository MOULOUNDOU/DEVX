import streamlit as st

from components.auth import (
    access_page,
    confirmed,
    enter,
    password_inputs,
    profile_fields,
)
from components.layout import go
from services.account_service import Account, AccountError, register

with access_page("Créer un compte", "Vos projets seront enregistrés sur ce poste."):
    with st.form("register_form", border=False):
        data = profile_fields("register")
        password, confirm = password_inputs("register", signup=True)
        submitted = st.form_submit_button(
            "Créer mon compte", key="register_submit", type="primary", width="stretch"
        )
    if submitted:
        try:
            enter(*register(Account(**data), confirmed(password, confirm)))
        except AccountError as exc:
            st.error(str(exc))
    if st.button(
        "Déjà inscrit ? Se connecter",
        type="tertiary",
        width="stretch",
        key="back_login",
    ):
        go("login")
