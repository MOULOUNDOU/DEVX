"""Cadre commun aux pages d'accès et aux informations du compte."""

from base64 import b64encode
from contextlib import contextmanager
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

from components.branding import devx_logo_image
from components.layout import go
from components.session import open_session
from components.ui import html
from services.account_service import Account, AccountError

TRACKS = ["Génie logiciel", "IA & Big Data", "Réseaux & Systèmes", "MIAGE", "Autre"]
LEVELS = ["Licence 1", "Licence 2", "Licence 3", "Master 1", "Master 2", "Autre"]


@lru_cache(maxsize=1)
def artwork() -> str:
    data = b64encode(Path(__file__).with_name("blueprint.svg").read_bytes()).decode()
    return f'<img class="dx-blueprint" alt="" src="data:image/svg+xml;base64,{data}">'


@contextmanager
def access_page(title: str, subtitle: str):
    with st.container(key="auth_layout"):
        visual, content = st.columns([1, 1.03], gap=None, vertical_alignment="center")
        with visual:
            html(
                '<div class="devx-auth-visual">'
                + devx_logo_image("devx-auth-logo", "DEVX", variant="dark")
                + '<div class="devx-auth-pitch">De l’idée au<br><span>script SQL.</span></div>'
                "<p>Précisez vos besoins, structurez vos fonctionnalités et concevez votre base de données avec DEVX.</p>"
                + artwork()
                + '<div class="devx-auth-foot">MindCraft <i></i> Groupe ISI Dakar</div></div>'
            )
        with content, st.container(key="auth_panel", gap="small"):
            html(
                f'<div class="auth-heading"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>'
            )
            yield


def enter(account: Account, code: str = ""):
    open_session(account)
    if code:
        st.session_state["recovery_code"] = code
    go(st.session_state.pop("destination", "dashboard"))


def profile_fields(prefix: str, profile: Account | None = None) -> dict[str, str]:
    person = profile or Account(
        first="", school="Groupe ISI Dakar", track=TRACKS[0], level=LEVELS[2]
    )
    first, last = st.columns(2)
    values = {
        "first": first.text_input(
            "Prénom",
            person.first,
            key=prefix + "_first",
            autocomplete="given-name",
            max_chars=60,
        ),
        "last": last.text_input(
            "Nom",
            person.last,
            key=prefix + "_last",
            autocomplete="family-name",
            max_chars=60,
        ),
        "email": st.text_input(
            "Adresse e-mail",
            person.email,
            type="email",
            key=prefix + "_email",
            placeholder="vous@exemple.com",
            icon=":material/mail:",
            autocomplete="email",
            max_chars=254,
        ),
        "school": st.text_input(
            "Établissement", person.school, max_chars=100, key=prefix + "_school"
        ),
    }
    a, b = st.columns(2)
    values["track"] = a.selectbox(
        "Filière",
        TRACKS,
        index=TRACKS.index(person.track or TRACKS[0]),
        key=prefix + "_field",
    )
    values["level"] = b.selectbox(
        "Niveau d’études",
        LEVELS,
        index=LEVELS.index(person.level or LEVELS[2]),
        key=prefix + "_level",
    )
    return {k: str(v).strip() for k, v in values.items()}


def password_inputs(prefix: str, *, signup: bool = False) -> tuple[str, str]:
    a, b = st.columns(2)
    password = a.text_input(
        "Mot de passe" if signup else "Nouveau mot de passe",
        type="password",
        placeholder="10 caractères min.",
        key=prefix + "_password",
        autocomplete="new-password",
    )
    confirm = b.text_input(
        "Confirmation",
        type="password",
        key=prefix + "_confirm",
        autocomplete="new-password",
    )
    return password, confirm


def confirmed(password: str, confirm: str) -> str:
    if password != confirm:
        raise AccountError("Les deux mots de passe ne correspondent pas.")
    return password


def recovery_notice():
    if "recovery_code" in st.session_state:
        with st.container(border=True, key="panel_recovery"):
            st.markdown("**Gardez votre code de récupération en lieu sûr**")
            st.caption(
                "Ce code à usage unique sert à réinitialiser votre mot de passe sur ce poste. Copiez-le maintenant."
            )
            st.code(st.session_state.recovery_code, language=None, wrap_lines=True)
            if st.button("J’ai conservé mon code", key="dismiss_recovery"):
                del st.session_state["recovery_code"]
                st.rerun()
