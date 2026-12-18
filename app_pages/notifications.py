from html import escape

import streamlit as st

from components.icons import svg_icon
from components.layout import go, tone
from components.session import mark_read, recent
from components.ui import badge, html, section_title

items = recent()
unread = [p.id for p in items if p.id not in st.session_state.seen]
section_title("Notifications", "La dernière mise à jour de chacun de vos projets.")
with st.container(
    horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"
):
    selected = st.segmented_control(
        "Afficher les notifications",
        ["Toutes", "Non lues"],
        required=True,
        default="Toutes",
        label_visibility="collapsed",
        key="alerts_view",
    )
    if st.button(
        "Tout marquer comme lu",
        icon=":material/done_all:",
        key="mark_all_notifications",
        disabled=not unread,
    ):
        mark_read(*unread)
        st.rerun()
if not items or (selected == "Non lues" and not unread):
    with st.container(border=True, key="panel_inbox"):
        st.header(
            "Vous êtes à jour", icon=":material/notifications_none:", anchor=False
        )
        st.caption("Vos prochaines mises à jour apparaîtront ici.")
        if st.button("Voir mes projets"):
            go("projects")
for p in items:
    seen = p.id not in unread
    if seen and selected == "Non lues":
        continue
    label, icon, page = {
        "À corriger": (
            "Un point demande votre attention",
            "alert",
            "data_model" if p.stale and p.database else "assistant",
        ),
        "À confirmer": (
            "L’analyse du besoin attend votre confirmation",
            "clipboard",
            "assistant",
        ),
        "Généré": ("Les cinq livrables sont disponibles", "layers", "summary"),
        "Validé": ("Vous avez validé les cinq livrables", "check-circle", "sql"),
    }.get(p.status, ("Projet mis à jour", "folder", "assistant"))
    with st.container(border=True, key="panel_notice_" + p.id):
        html(
            f'<div class="devx-row"><div class="devx-row-start">{svg_icon(icon, 20)}'
            f"<strong>{label}</strong></div>{badge('Lue' if seen else 'Non lue', 'gray' if seen else 'blue')}</div>"
            f'<div class="devx-card-copy">{escape(p.name)} · {p.updated_at:%d/%m/%Y à %H:%M} UTC</div>'
        )
        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button(
                "Ouvrir",
                key="view_notice_" + p.id,
                icon=":material/arrow_forward:",
                icon_position="right",
            ):
                mark_read(p.id)
                st.session_state.active = p.id
                go(page)
            if not seen and st.button(
                "Marquer comme lu", key="notification_read_" + p.id, type="tertiary"
            ):
                mark_read(p.id)
                st.rerun()
            html(badge(p.status, tone(p.status)))
