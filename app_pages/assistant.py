"""Conversation active, avec un fil défilant et une saisie toujours accessible."""

import streamlit as st

from components.branding import devx_logo_path
from components.chat import composer, introduction, message, note, safe_markdown
from components.layout import EXAMPLES, go, link, safe_label, start_demo
from components.local_design import local_brief, suggested_answer
from components.needs import summary
from components.session import begin, current, save, settings
from services.local_design import QUESTIONS, answer_locally, start_dialogue
from services.project_service import process, queue

config = settings()
p = current()
if not p:
    template = st.session_state.pop("chat_template", None)
    if template in EXAMPLES:
        st.session_state["idea_chat"] = EXAMPLES[template]
        st.session_state["chat_name"] = template
    examples = ("Bibliothèque", "Étudiants", "Stocks", "Rendez-vous")
    icons = ("auto_stories", "school", "inventory_2", "calendar_month")
    with st.container(key="chat_welcome", gap="medium"):
        introduction()
        prompt = composer(
            key="idea_chat",
            placeholder="Décrivez votre idée d’application…",
            mode=config.label if config.connected else "Conception guidée",
            welcome=True,
        )
        if prompt and prompt.strip():
            try:
                begin(
                    st.session_state.chat_name,
                    prompt,
                    context=st.session_state.chat_notes,
                )
                st.rerun()
            except ValueError:
                st.error(
                    "Vérifiez la longueur de l’idée et des informations du projet."
                )
        with st.container(key="chat_examples", horizontal=True, gap="small"):
            for i, name in enumerate(EXAMPLES):
                label = (
                    "Démo guidée" if i == 0 and not config.connected else examples[i]
                )
                if st.button(
                    label,
                    key=f"ex_{i}",
                    icon=f":material/{icons[i]}:",
                    width="stretch",
                    help="Lancer la démo de bibliothèque"
                    if i == 0 and not config.connected
                    else EXAMPLES[name],
                ):
                    if i == 0 and not config.connected:
                        start_demo()
                    st.session_state["chat_template"] = name
                    st.rerun()
        if not config.connected and not config.offline:
            link("settings", "Configurer le modèle gratuit ou choisir OpenAI")
        note(remote=config.connected)
    st.stop()

assert p is not None
manual = bool(p.local_step or p.local_plan) or (
    not p.demo and not config.connected and not p.need.confirmed and not p.pending
)
remote = config.connected and not p.demo and not manual
can_type = p.demo or remote or bool(p.local_step)
waiting = bool(p.pending and not p.failure)
reply_key = "reply_" + p.id
last_user = next(
    (i for i in reversed(range(len(p.messages))) if p.messages[i].role == "user"), -1
)
choice = ""
skip = False
prompt = None
with st.container(key="chat_room", gap=None):
    thread = st.container(
        height=520, autoscroll=True, border=False, key="thread_" + p.id
    )
    with thread, st.container(key="chat_flow", gap="medium"):
        for index, entry in enumerate(p.messages):
            message(
                entry,
                p,
                index,
                reuse=bool(
                    index == last_user
                    and (p.demo or remote)
                    and not p.pending
                    and len(entry.content) <= 6000
                ),
            )
        if waiting:
            with st.chat_message("assistant", avatar=str(devx_logo_path("mark"))):
                status = st.empty()
                stream = st.empty()
        elif p.failure:
            st.error(p.failure)
            if not (p.demo or p.local_plan or config.offline):
                link("settings", "Choisir le fournisseur IA")
            with st.container(horizontal=True):
                if st.button("Réessayer", key="retry", icon=":material/refresh:"):
                    p.failure = ""
                    st.rerun()
                if not (p.demo or p.local_plan or p.need.confirmed) and st.button(
                    "Continuer sans IA",
                    key="continue_local",
                    icon=":material/computer:",
                    help="Gardez la conversation et reprenez le besoin dans une fiche locale avec une table de départ.",
                ):
                    start_dialogue(p)
                    save(p)
                    st.rerun()
                if st.button("Annuler la demande", key="cancel"):
                    p.pending = p.failure = ""
                    save(p)
                    st.rerun()
                if not config.connected and st.button("Lancer la démo", key="rescue"):
                    start_demo()
        else:
            if (
                p.need.ready
                and not p.need.confirmed
                and not (p.demo or p.local_plan or (remote and p.need.entities))
            ):
                st.info(
                    "Précisez dans la conversation les données à conserver avant de confirmer."
                    if remote
                    else "Complétez la fiche locale pour définir votre première table."
                )
            elif p.need.ready and not p.need.confirmed:
                with st.expander(
                    "Résumé à confirmer",
                    expanded=True,
                    icon=":material/fact_check:",
                    key="chat_summary",
                ):
                    summary(p)
                if st.button(
                    "Confirmer et générer",
                    key="confirm",
                    type="primary",
                    icon=":material/check_circle:",
                ):
                    queue(p, confirm=True)
                    save(p)
                    st.rerun()
            elif p.suggestions and not p.need.confirmed and not manual:
                with st.container(
                    horizontal=True, key="chat_suggestions", gap="xsmall"
                ):
                    for i, option in enumerate(p.suggestions[:4]):
                        if st.button(
                            safe_label(option),
                            icon=":material/subdirectory_arrow_right:",
                            key=f"choice_{p.id}_{len(p.messages)}_{i}",
                            wrap=True,
                        ):
                            choice = option
            elif p.local_step:
                suggestion = suggested_answer(p)
                if p.local_step == "rules":
                    if st.button(
                        "Passer cette étape",
                        key="skip_rules",
                        icon=":material/skip_next:",
                    ):
                        choice, skip = "Passer cette étape", True
                elif suggestion and st.button(
                    suggestion.replace("\n", " · "),
                    key="chat_suggest_local",
                    icon=":material/subdirectory_arrow_right:",
                    wrap=True,
                ):
                    choice = suggestion
            elif p.sql:
                with st.container(horizontal=True, gap="xsmall"):
                    if st.button(
                        "Consulter les livrables",
                        type="primary",
                        key="show_outputs",
                        icon=":material/arrow_forward:",
                        icon_position="right",
                    ):
                        go("summary")
                    if st.button("Voir le SQL", icon=":material/code:", key="see_sql"):
                        go("sql")
            if manual:
                local_brief(p)
            elif not can_type:
                st.caption(
                    "Ce projet utilise le mode IA. Les livrables restent consultables hors connexion."
                )
                link("help", "Activer le mode IA")
    with st.container(key="chat_dock", gap="xxsmall"):
        if can_type:
            mode = config.label
            placeholder = "Écrivez à DEVX…"
            if p.demo:
                pending = len(p.need.questions)
                mode = (
                    f"Question {6 - pending} sur 5"
                    if 0 < pending <= 5
                    else "Démo guidée"
                )
                placeholder = (
                    "Votre réponse ou une précision…"
                    if pending
                    else "Modifiez la durée ou le quota de prêt…"
                )
            elif p.local_step:
                mode = f"Étape {list(QUESTIONS).index(p.local_step) + 1} sur {len(QUESTIONS)}"
                placeholder = "Écrivez votre réponse…"
            prompt = composer(
                key=reply_key,
                placeholder=placeholder,
                mode=mode,
                disabled=bool(p.pending),
            )
        note(remote=remote)
        if choice or prompt:
            try:
                text = choice or prompt or ""
                if p.local_step:
                    save(answer_locally(p, text, skip_rules=skip))
                else:
                    queue(p, text)
                    save(p)
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
if waiting:
    chunks: list[str] = []

    def delta(text: str) -> None:
        chunks.append(text)
        stream.markdown(safe_markdown("".join(chunks)), anchors=False)

    caption = (
        "Génération et vérification des livrables…"
        if p.pending == "confirm"
        else "Analyse du besoin…"
    )
    status.markdown(f":shimmer[{caption}]")
    save(process(p, config, delta))
    st.rerun()
