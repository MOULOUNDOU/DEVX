"""DEVX · navigation de l’application et contrôle des accès."""

import sqlite3
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from components.auth import recovery_notice
from components.branding import devx_logo_path
from components.layout import PAGES, PUBLIC, go, render_shell
from components.mobile import mobile_viewport
from components.session import check_conflict, sign_out, user
from config.theme import MAIN_CSS
from services.account_service import is_current

load_dotenv(Path(__file__).with_name(".env"))
st.set_page_config(
    page_icon=str(devx_logo_path("mark")),
    layout="wide",
    initial_sidebar_state="auto" if "account" in st.session_state else "collapsed",
)
st.session_state.setdefault("projects", {})
st.session_state.setdefault("active", None)
refs = {
    key: st.Page(
        f"app_pages/{path}.py",
        title=f"{label} · DEVX",
        url_path=url,
        icon=f":material/{icon}:",
    )
    for key, (path, label, url, icon) in {**PUBLIC, **PAGES}.items()
}
st.session_state["_devx_pages"] = refs


def home():
    go("dashboard" if "account" in st.session_state else "login")


page = st.navigation(
    [st.Page(home, title="DEVX", default=True), *refs.values()], position="hidden"
)
st.html(f"<style>{MAIN_CSS}</style>")
mobile_viewport()
key = next((k for k, v in refs.items() if v.url_path == page.url_path), "home")
try:
    if key != "home":
        if "account" not in st.session_state:
            if key not in PUBLIC:
                st.session_state["destination"] = key
                go("login")
        else:
            if user().id and not is_current(user()):
                sign_out()
            if key in PUBLIC:
                go("dashboard")
    if key in PAGES:
        render_shell(key)
        with st.container(key=f"devx_content_{key}"):
            recovery_notice()
            check_conflict()
            page.run()
    else:
        page.run()
except (sqlite3.Error, OSError):
    st.error(
        "Stockage local indisponible. Vérifiez l’accès au dossier de données DEVX puis réessayez."
    )
    if st.button("Revenir à la connexion"):
        sign_out()
