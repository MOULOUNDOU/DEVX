import streamlit as st

from components.layout import link, start_demo
from components.ui import html, section_title

section_title(
    "Aide et assistance",
    "Préparez un premier dossier, retrouvez un projet ou révisez vos livrables.",
)
with st.container(border=True, key="panel_help"):
    st.header("Du besoin aux livrables", anchor=False)
    with st.grid(3, min_column_width=220):
        for n, title, body in (
            (
                "01",
                "Décrire",
                "Précisez le problème, les acteurs et les opérations attendues.",
            ),
            (
                "02",
                "Confirmer",
                "Vérifiez les règles et les hypothèses avant de lancer la génération.",
            ),
            (
                "03",
                "Relire",
                "Contrôlez les fonctionnalités, les tables et le script SQL avant de les exporter.",
            ),
        ):
            html(
                f'<div class="dx-step"><span class="dx-feature-icon">{n}</span><div>'
                f'<div class="devx-card-title">{title}</div><div class="devx-card-copy">{body}</div></div></div>'
            )
    if st.button(
        "Lancer la démo", icon=":material/play_arrow:", type="primary", key="help_demo"
    ):
        start_demo()

st.header("Questions fréquentes", anchor=False)
with st.expander("Que puis-je faire sans connexion à une IA ?", expanded=True):
    st.write(
        "La démo de bibliothèque propose cinq décisions guidées. Pour un autre sujet, complétez la fiche de conception locale. Elle associe les opérations au premier acteur et crée une première table. Adaptez ensuite les responsables, les types et les relations."
    )
    link("new_project")
with st.expander("Comment activer l’assistant OpenAI ?"):
    st.write(
        "Connectez-vous avec un compte local. Sur le poste qui héberge DEVX, copiez le fichier .env.example dans .env, renseignez AI_API_KEY et AI_MODEL, puis définissez DEMO_MODE=false. Redémarrez DEVX et créez un nouveau projet libre."
    )
    st.write(
        "Le mode IA envoie votre besoin et le contexte utile à OpenAI. Évitez les secrets et les données personnelles. Les appels API peuvent être facturés. Le mode invité et les projets guidés restent locaux."
    )
with st.expander("Où sont conservés mes projets ?"):
    st.write(
        "Avec un compte, reconnectez-vous sur le même poste pour retrouver vos dossiers. En mode invité, les projets restent dans cet onglet. Téléchargez une copie avant de le fermer ou de l’actualiser."
    )
    st.write(
        "Dans Mes projets, choisissez Exporter pour obtenir le fichier .devx.json. Ce fichier contient les échanges en clair. Importer un projet crée une copie indépendante à relire."
    )
    link("projects")
with st.expander("Comment corriger un dossier ?"):
    st.write(
        "Modifiez la fiche locale ou décrivez la correction dans la conversation. En démo, essayez « 5 livres pendant 21 jours ». Confirmez de nouveau le résumé. Un changement du besoin retire les documents obsolètes."
    )
    st.write(
        "Après une modification de fonctionnalité, revoyez le modèle pour régénérer le SQL."
    )
with st.expander("Comment télécharger les cinq livrables ?"):
    st.write(
        "Après génération et contrôle, ouvrez Générateur SQL et cliquez sur Dossier complet (.zip). Vous obtiendrez trois documents Markdown, le modèle JSON et le script SQLite 3. DEVX n’exécute jamais le script généré."
    )
    link("sql")
with st.expander("Comment récupérer mon compte ?"):
    st.write(
        "Depuis Connexion, choisissez Mot de passe oublié et utilisez le code de récupération remis à l’inscription. Gardez ensuite le nouveau code. DEVX n’envoie pas d’e-mail. Sans code ni mot de passe, il n’est pas possible de rouvrir le compte."
    )
    link("settings")
