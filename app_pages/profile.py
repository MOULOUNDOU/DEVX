from base64 import b64encode
from html import escape
from io import BytesIO

import streamlit as st
from PIL import Image, ImageOps

from components.auth import profile_fields
from components.layout import avatar, exit_workspace, link
from components.session import update_account, user
from components.ui import html, section_title
from services.account_service import Account, AccountError


@st.dialog("Photo de profil")
def photo():
    uploaded = st.file_uploader(
        "Image PNG ou JPEG, 2 Mo maximum",
        type=["png", "jpeg", "jpg"],
        max_upload_size=2,
        key="profile_avatar_upload",
    )
    if uploaded:
        try:
            with Image.open(uploaded, formats=["PNG", "JPEG"]) as image:
                if image.width * image.height > 16_000_000:
                    raise ValueError
                preview = ImageOps.fit(
                    ImageOps.exif_transpose(image).convert("RGB"), (160, 160)
                )
                out = BytesIO()
                preview.save(out, format="PNG")
        except (OSError, ValueError, Image.DecompressionBombError):
            st.error("Choisissez une image valide de 16 mégapixels au maximum.")
            return
        st.image(preview, width=110, alt="Aperçu de votre photo de profil")
        if st.button("Enregistrer la photo", type="primary", key="save_avatar_upload"):
            update_account(
                user().model_copy(update={"avatar": b64encode(out.getvalue()).decode()})
            )
            st.rerun()
    if user().avatar and st.button("Retirer la photo"):
        update_account(user().model_copy(update={"avatar": ""}))
        st.rerun()


person = user()
section_title(
    "Mon profil", "Retrouvez les informations de votre compte et de votre cursus."
)
if st.session_state.pop("profile_saved", False):
    st.success("Les modifications de votre profil ont été enregistrées.")
with (
    st.container(border=True, key="panel_profile"),
    st.container(horizontal=True, vertical_alignment="center"),
):
    html(
        f'<div class="devx-row-start dx-person">{avatar()}<div><div class="devx-card-title">'
        f'{escape(person.name)}</div><div class="devx-card-copy">'
        f"{escape(person.email) or 'Session temporaire'}</div></div></div>"
    )
    if person.id and st.button(
        "Changer la photo",
        key="toggle_avatar_upload",
        icon=":material/photo_camera:",
    ):
        photo()
if person.id:
    with st.container(border=True, key="panel_profile_data"):
        st.header("Informations personnelles", anchor=False)
        with st.form("profile_form", border=False):
            values = profile_fields("profile", person)
            if st.form_submit_button(
                "Enregistrer les modifications", type="primary", key="save_profile"
            ):
                try:
                    update_account(
                        Account.model_validate({**person.model_dump(), **values})
                    )
                    st.session_state.profile_saved = True
                    st.rerun()
                except AccountError as exc:
                    st.error(str(exc))
    link("settings", "Mot de passe et préférences")
else:
    with st.container(border=True, key="panel_join"):
        st.header("Conserver mes projets", anchor=False)
        st.write(
            "Téléchargez vos projets avant de quitter le mode invité. Après inscription, importez vos fichiers dans votre compte local."
        )
        link("projects", "Accéder à mes sauvegardes")
        if st.button("Créer un compte", type="primary"):
            exit_workspace("register")
if st.button(
    "Se déconnecter" if person.id else "Revenir à la connexion",
    icon=":material/logout:",
    key="profile_logout",
):
    exit_workspace()
