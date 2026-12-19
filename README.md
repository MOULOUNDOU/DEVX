# DEVX · Assistant de conception logicielle

DEVX aide à préciser un besoin puis à préparer une analyse, un cahier des charges, une liste de fonctionnalités, un modèle de données et un script SQLite 3. L’application Streamlit fonctionne sur le poste local. Aucun service extérieur n’est nécessaire pour la fiche de conception ou la démo guidée.

[Aperçu de la connexion](docs/apercus/connexion.png) · [Aperçu du tableau de bord](docs/apercus/tableau-de-bord.png)

## Démarrage sur ce poste Windows

Double-cliquez sur **Lancer DEVX.cmd** dans le dossier du projet. Gardez la fenêtre ouverte pendant l’utilisation. Le navigateur affiche la connexion. Si le navigateur ne s’ouvre pas, utilisez l’adresse indiquée dans le terminal, en général [127.0.0.1:8501](http://127.0.0.1:8501/). Arrêtez le serveur avec Ctrl+C.

- **Créer un compte** enregistre vos informations et vos projets sur ce poste. Choisissez un mot de passe de 10 à 256 caractères. Copiez le code de récupération affiché après l’inscription et conservez-le séparément.
- **Continuer en mode invité** permet de travailler sans inscription. Téléchargez vos sauvegardes avant d’actualiser la page, de fermer l’onglet ou de quitter le mode invité.
- Si une actualisation demande une nouvelle connexion, utilisez votre compte local. Le dernier projet modifié se rouvre par défaut. Ce choix se modifie dans **Paramètres**.

## Installation sur un autre poste

Prévoyez Python 3.11 ou une version plus récente avec la prise en charge de SQLite et de `hashlib.scrypt`. Depuis le dossier du projet, préparez un environnement virtuel.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

### macOS et Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run streamlit_app.py
```

## Concevoir un projet

| Parcours | Utilisation |
|---|---|
| Démo guidée | **Tableau de bord → Lancer la démo**. Choisissez les règles d’une bibliothèque universitaire et confirmez le résumé. Le parcours se déroule entièrement sur le poste. |
| Projet libre en local | **Nouveau projet**. Renseignez une idée ou sélectionnez un exemple. Si un fournisseur IA est configuré, choisissez **Continuer sans IA**. Complétez la fiche dans l’assistant. Elle propose une fonction par opération, attribuée au premier acteur, et une première table avec des champs texte. Ajustez les rôles, les types et les relations dans les éditeurs. |
| Projet libre avec OpenRouter ou OpenAI | Avec un compte et une configuration active, dialoguez avec l’assistant. Relisez les hypothèses, les tables, les champs et les liens avant de confirmer. Les invités et la démo restent en mode local. |

Le bouton **Confirmer et générer** prépare les cinq livrables. Une modification du besoin retire ceux qui dépendent de la version précédente. Après avoir modifié une fonctionnalité, revoyez le modèle pour régénérer le SQL. DEVX n’exécute jamais le script produit.

Pour les nouveaux projets avec IA, DEVX vérifie que chaque fonctionnalité reprend un objectif, que tous les objectifs et toutes les règles sont couverts et que les tables, les champs et les liens correspondent au résumé. Pour changer ce périmètre, décrivez la correction dans la conversation avant de confirmer à nouveau. Les types et les contraintes de colonnes restent modifiables dans l’éditeur.

Si l’API refuse une demande avant la confirmation du projet, **Continuer sans IA** garde la conversation et ouvre la fiche locale. Vérifiez les réponses reprises et précisez la première table. La fiche locale remplace le plan proposé par l’IA une fois enregistrée.

### Récupérer les fichiers

- Depuis **Mes projets → Exporter**, téléchargez une sauvegarde `.devx.json` avec la conversation. **Importer un projet** accepte une sauvegarde de 5 Mo maximum et crée une copie à relire. Aucun appel à l’IA ne part à l’import.
- Depuis **Modèle de données**, consultez le modèle conceptuel de données (MCD) ou le schéma relationnel. Choisissez une entité pour isoler ses liens directs. Le bouton d’export enregistre la vue affichée au format Graphviz (.dot).
- Le MCD est une proposition déduite du schéma. Chaque table conserve son identifiant et chaque référence devient une association. Une référence facultative donne 0,1 au lieu de 1,1. Dans l’autre sens, une référence unique donne 0,1 au lieu de 0,N. Vérifiez les noms des associations et les participations minimales avec les règles métier.
- Depuis **Générateur SQL → Dossier complet (.zip)**, récupérez trois fichiers Markdown, le modèle JSON, les deux diagrammes complets (.dot) et le script SQL. Le dossier ne contient ni l’historique de discussion ni les informations de compte.
- Pour un fichier individuel, utilisez **Télécharger** dans le livrable correspondant.

## Données et accès

Les comptes, profils, préférences, états de lecture et projets sont conservés dans `~/.devx/devx.sqlite3`, sur le poste qui exécute DEVX. La variable `DEVX_DB_PATH` permet de choisir un autre fichier. La base de l’application est distincte des scripts SQL générés.

Les mots de passe sont traités par scrypt avec un sel aléatoire par compte. Les conversations, profils et fichiers de projet sont en clair. Protégez l’accès au poste et aux copies exportées. Pour sauvegarder l’ensemble des comptes, arrêtez DEVX avant de copier la base.

**Mot de passe oublié** utilise l’adresse et le code de récupération à usage unique. Après réinitialisation, gardez le nouveau code. Il n’y a ni vérification d’adresse par e-mail ni récupération par messagerie. Les comptes sont propres à cette installation. Cette configuration est destinée à un usage local sur `127.0.0.1`. Avant toute exposition publique, prévoyez une gestion des identités, des droits et des quotas adaptée au serveur.

## Mode IA facultatif

### Tester gratuitement avec OpenRouter

1. Connectez-vous avec un compte local et ouvrez **Paramètres → Assistant et génération**.
2. Sélectionnez **OpenRouter gratuit**. [Créez une clé OpenRouter](https://openrouter.ai/keys), saisissez-la dans le champ masqué puis choisissez **Utiliser cette clé**. La clé de session est effacée à la déconnexion.
3. Cliquez sur **Tester OpenRouter**. DEVX envoie une idée fictive et vérifie que le modèle appelle l’outil d’analyse. Ce test ne lit aucun projet existant et ne crée aucune sauvegarde.
4. Créez un projet libre. Le [routeur gratuit](https://openrouter.ai/openrouter/free) choisit un modèle disponible à chaque requête. Un tour peut consommer plusieurs requêtes du quota gratuit. En cas d’échec, DEVX ne bascule pas sur OpenAI.

### Configuration du poste

Copiez `.env.example` sous le nom `.env` sans remplacer une configuration existante. Les clés du poste sont partagées par les comptes locaux. Ne publiez jamais ce fichier. Redémarrez DEVX après modification.

| Variable | Utilisation |
|---|---|
| `AI_PROVIDER=openrouter` | Choix initial gratuit. Pour utiliser OpenAI par défaut, indiquez explicitement `openai`. |
| `OPENROUTER_MODEL=openrouter/free` | Routeur gratuit par défaut. DEVX refuse toute autre valeur avant l’appel réseau. |
| `OPENROUTER_API_KEY` | Clé OpenRouter du poste, facultative si vous saisissez une clé de session. |
| `AI_API_KEY` et `AI_MODEL` | Clé et modèle réservés à OpenAI. Les appels peuvent être facturés. |
| `DEMO_MODE=false` | Autorise les fournisseurs configurés. La valeur `true` désactive les deux. |

Même si une clé OpenAI était déjà configurée, choisissez **OpenAI** dans les paramètres pour l’utiliser. Le choix de session concerne aussi les prochains messages des projets existants. Le service choisi et, dans le cas d’OpenRouter, le fournisseur du modèle reçoivent le besoin et le contexte utile. Évitez les données sensibles. Les projets commencés avec la fiche locale restent locaux.

## Architecture et vérification

Le point d’entrée `streamlit_app.py` applique le contrôle d’accès et distribue les **17 écrans** avec `st.navigation`. Les scripts résident dans `app_pages/`. Les composants, services, modèles, outils et adaptateurs IA sont séparés. Les anciennes maquettes restent consultables dans `docs/maquettes/`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Les tests utilisent des comptes temporaires et simulent le fournisseur distant. Le [guide de démonstration](docs/DEMO.md) décrit le scénario de bibliothèque. Le [suivi des exigences](docs/COMPLIANCE.md) distingue les objectifs internes des règles officielles à confirmer.
