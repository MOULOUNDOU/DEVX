import streamlit as st

from components.layout import get_project, review
from components.needs import edit_need, show_items

p = get_project("requirements")
with st.container(border=True, key="panel_spec"):
    st.header("Spécifications du projet", icon=":material/description:", anchor=False)
    for i, (section, items) in enumerate(p.requirements.items(), 1):
        with st.container(key=f"spec_section_{i}"):
            show_items(f"{i:02} · {section}", items)
    st.caption("Les hypothèses nécessitent une validation humaine.")
edit_need(p)
review(p, "requirements")
