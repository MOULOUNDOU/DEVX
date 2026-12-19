import streamlit as st

from components.auth import confirmed, password_inputs
from components.layout import exit_workspace, link
from components.session import settings, update_account, user
from components.ui import section_title
from config.ai import LABELS
from services.account_service import AccountError, change_password
from services.project_service import new_project, process

person = user()
config = settings()
section_title("Paramètres", "Adaptez votre espace et gérez vos accès.")
if st.session_state.pop("password_updated", False):
    st.success("Mot de passe modifié. Les autres sessions devront se reconnecter.")
if st.session_state.pop("settings_saved", False):
    st.success("Préférences enregistrées.")


@st.dialog("Modifier le mot de passe")
def password_dialog():
    with st.form("password_form", border=False):
        old = st.text_input(
            "Mot de passe actuel",
            key="old_password",
            type="password",
            autocomplete="current-password",
        )
        new, confirm = password_inputs("change")
        if st.form_submit_button(
            "Mettre à jour", type="primary", key="update_password"
        ):
            try:
                st.session_state.account = change_password(
                    user(), old, confirmed(new, confirm)
                )
                st.session_state.password_updated = True
                st.rerun()
            except AccountError as exc:
                st.error(str(exc))


with st.grid(2, min_column_width=310):
    with st.container(border=True, key="panel_preferences", height="stretch"):
        st.header("Préférences", icon=":material/tune:", anchor=False)
        with st.form("preferences", border=False):
            notify = st.toggle(
                "Afficher le nombre de notifications non lues",
                value=person.notify,
                key="notify",
            )
            lines = st.toggle(
                "Numéroter les lignes du script SQL",
                value=person.line_numbers,
                key="line_numbers",
            )
            resume = person.resume
            if person.id:
                resume = st.toggle(
                    "Rouvrir le dernier projet modifié à la connexion",
                    value=person.resume,
                    key="resume",
                )
            else:
                st.caption("En mode invité, les préférences s’appliquent à cet onglet.")
            if st.form_submit_button(
                "Enregistrer les préférences", type="primary", key="save_settings"
            ):
                update_account(
                    person.model_copy(
                        update={
                            "notify": notify,
                            "resume": resume,
                            "line_numbers": lines,
                        }
                    )
                )
                st.session_state.settings_saved = True
                st.rerun()
    with st.container(border=True, key="panel_security", height="stretch"):
        st.header("Compte et accès", icon=":material/lock:", anchor=False)
        if person.id:
            st.text(person.email)
            st.caption(
                "Les données de votre compte sont enregistrées sur ce poste. Le code de récupération permet de réinitialiser votre mot de passe."
            )
            if st.button("Modifier le mot de passe", key="change_password_toggle"):
                password_dialog()
        else:
            st.write(
                "Vous utilisez une session temporaire. Un compte local permet de retrouver vos projets après la fermeture de l’onglet."
            )
            if st.button("Créer un compte"):
                exit_workspace("register")
        link("profile")
    with st.container(border=True, key="panel_engine", height="stretch"):
        st.header(
            "Assistant et génération", icon=":material/auto_awesome:", anchor=False
        )
        if person.id and not config.offline:
            st.segmented_control(
                "Fournisseur IA de cette session",
                list(LABELS),
                format_func=LABELS.__getitem__,
                default=config.provider,
                required=True,
                key="devx_provider",
                persist_state="session",
                wrap=True,
            )
            st.caption(
                "Ce choix s’applique aux prochains messages et aux nouvelles générations, y compris dans les projets existants."
            )
            st.text(f"Modèle · {config.model}")
            if config.provider == "openrouter":
                st.caption(
                    "OpenRouter choisit un modèle gratuit disponible. Les requêtes sont limitées. "
                    "Aucun basculement automatique vers OpenAI."
                )
                if st.session_state.get("_router_key"):
                    if st.button(
                        "Retirer la clé de cette session", key="clear_router_key"
                    ):
                        st.session_state.pop("_router_key", None)
                        st.rerun()
                else:
                    with st.form(
                        "router_credentials", clear_on_submit=True, border=False
                    ):
                        token = st.text_input(
                            "Clé OpenRouter pour cette session",
                            type="password",
                            autocomplete="off",
                            key="router_token",
                        )
                        st.caption(
                            "La clé saisie ici reste en mémoire jusqu’à la déconnexion. [Créer une clé OpenRouter](https://openrouter.ai/keys)"
                        )
                        if st.form_submit_button(
                            "Utiliser cette clé", key="use_router_key"
                        ):
                            if token.strip().startswith("sk-or-") and not any(
                                c.isspace() for c in token.strip()
                            ):
                                st.session_state["_router_key"] = token.strip()
                                st.rerun()
                            else:
                                st.error(
                                    "Saisissez une clé OpenRouter commençant par sk-or-."
                                )
                if config.connected:
                    st.badge(
                        "Clé de session active"
                        if st.session_state.get("_router_key")
                        else "Clé du poste active",
                        color="green",
                    )
                    st.caption(
                        "Le test envoie une idée fictive et vérifie l’analyse du besoin sans utiliser vos projets."
                    )
                    if st.button(
                        "Tester OpenRouter",
                        key="test_router",
                        icon=":material/science:",
                    ):
                        with st.spinner("Test du modèle gratuit…"):
                            sample = process(
                                new_project(
                                    "Test DEVX",
                                    "Je souhaite gérer le catalogue de ma librairie.",
                                ),
                                config,
                            )
                        if sample.failure:
                            st.error(sample.failure)
                        elif "analyser_besoin" in sample.trace:
                            st.success(
                                "OpenRouter a répondu et DEVX a validé l’analyse du projet fictif."
                            )
                        else:
                            st.warning(
                                "OpenRouter a répondu sans utiliser l’outil d’analyse. Réessayez pour tester un autre modèle gratuit."
                            )
                else:
                    st.info(
                        "Ajoutez une clé pour tester OpenRouter. En attendant, vos projets restent en mode local."
                    )
            elif config.connected:
                st.badge("OpenAI configuré", color="green")
                st.caption("Les appels OpenAI peuvent être facturés.")
            else:
                st.info(
                    "Ajoutez AI_API_KEY dans .env puis redémarrez DEVX pour utiliser OpenAI."
                )
        else:
            st.badge("Mode local")
            st.caption(
                "Pour activer les fournisseurs IA, définissez DEMO_MODE=false dans .env et redémarrez DEVX."
                if person.id
                else "Connectez-vous avec un compte local pour choisir OpenRouter ou OpenAI."
            )
            st.write(
                "Le scénario guidé de bibliothèque fonctionne hors connexion. Pour un projet libre, remplissez la fiche de conception et ajustez les livrables obtenus."
            )
        st.caption(
            "Le générateur produit du SQL pour SQLite 3. DEVX ne lance jamais les scripts générés."
        )
        link("help", "Configurer l’assistant")
    with st.container(border=True, key="panel_about", height="stretch"):
        st.header("À propos de DEVX", icon=":material/info:", anchor=False)
        st.write(
            "DEVX accompagne la conception d’applications, de l’analyse des besoins à la préparation du script SQL."
        )
        st.caption("MindCraft · Groupe ISI Dakar")
        link("projects", "Gérer mes sauvegardes")
