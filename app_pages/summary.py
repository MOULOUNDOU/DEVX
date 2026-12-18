import streamlit as st

from components.layout import get_project, review
from components.needs import edit_need, show_items, summary

p = get_project("summary")
with st.container(border=True, key="panel_summary"):
    st.header("Point de départ", icon=":material/lightbulb:", anchor=False)
    st.text(p.description)
    if p.context:
        show_items("Contexte initial", [p.context])
    if not p.need.confirmed:
        st.caption(
            "Résumé provisoire. Les décisions seront prises après votre confirmation."
        )
if any(p.need.model_dump().values()):
    with st.container(border=True, key="panel_analysis"):
        st.header("Besoin exprimé", icon=":material/subject:", anchor=False)
        summary(p)
else:
    st.info("Renseignez le besoin dans l’assistant pour préparer votre analyse.")
if p.demo or p.local_plan or p.need.confirmed or p.trace:
    edit_need(p)
review(p, "summary")
