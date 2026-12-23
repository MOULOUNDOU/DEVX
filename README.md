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
| Projet libre en local | **Nouveau projet**. Renseignez une idée ou sélectionnez un exemple. Si Groq est configuré, choisissez **Continuer avec le guide**. Complétez la fiche dans l’assistant. Elle propose une fonction par opération, attribuée au premier acteur, et une première table avec des champs texte. Ajustez les rôles, les types et les relations dans les éditeurs. |
| Projet libre avec Groq | Avec un compte et une configuration active, dialoguez avec l’assistant. Relisez les hypothèses, les tables, les champs et les liens avant de confirmer. Les invités et la démo restent en mode local. |

Le bouton **Confirmer et générer** prépare les cinq livrables. Une modification du besoin retire ceux qui dépendent de la version précédente. Après avoir modifié une fonctionnalité, revoyez le modèle pour régénérer le SQL. DEVX n’exécute jamais le script produit.

Pour les nouveaux projets avec IA, DEVX vérifie que chaque fonctionnalité reprend un objectif, que tous les objectifs et toutes les règles sont couverts et que les tables, les champs et les liens correspondent au résumé. Pour changer ce périmètre, décrivez la correction dans la conversation avant de confirmer à nouveau. Les types et les contraintes de colonnes restent modifiables dans l’éditeur.

Si l’API refuse une demande avant la confirmation du projet, **Continuer avec le guide** garde la conversation et ouvre la fiche locale. Vérifiez les réponses reprises et précisez la première table. La fiche locale remplace le plan proposé par l’IA une fois enregistrée.

### Envoyer un message vocal

Dans **Assistant**, avec un compte connecté et Groq activé, cliquez sur le micro à côté de la flèche d’envoi. Autorisez le micro dans le navigateur, parlez puis cliquez sur **✓** pour envoyer ou **×** pour annuler. Le micro fonctionne sur `localhost`, `127.0.0.1` ou en HTTPS.

Le vocal peut ouvrir une conversation ou compléter un texte déjà saisi. DEVX ajoute la transcription après ce texte et transmet le message à l’agent. Le projet et ses exports ne conservent que le texte. Si la transcription échoue, le texte saisi reste disponible. La limite de 6 000 caractères s’applique à l’ensemble du message. Les modes invité, guide local et démo fonctionnent sans micro.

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

## Configuration de Groq côté serveur

Seule la personne qui gère le serveur configure [la clé API Groq](https://console.groq.com/keys). Les utilisateurs n’ont aucune clé à saisir. Les appels des comptes connectés utilisent le même budget et peuvent être facturés. Une conversation peut entraîner plusieurs requêtes.

Si le fichier `.env` est absent, copiez `.env.example` sous ce nom. Modifiez le fichier puis redémarrez DEVX. Ne publiez jamais votre clé. Les diagnostics d’accès et de quota apparaissent dans le terminal du serveur.

| Variable | Utilisation |
|---|---|
| `GROQ_API_KEY` | Clé partagée par les comptes locaux. Laissez ce champ vide pour utiliser uniquement le guide et la démo. |
| `GROQ_MODEL=openai/gpt-oss-20b` | DEVX utilise par défaut l’un des modèles du [kit du hackathon](https://hackathon.empireduweb.com/kit#modeles). Vous pouvez aussi choisir `openai/gpt-oss-120b`. |
| `DEMO_MODE=false` | Utilisez `true` pour désactiver les appels à Groq, même si une clé est configurée. |

Pour chaque vocal validé, `agent/voice.py` envoie le fichier WAV (16 kHz, 25 Mo maximum) à [Whisper Large V3 Turbo sur Groq](https://console.groq.com/docs/speech-to-text) avec la même clé. La langue est détectée automatiquement. La transcription utilise un [quota distinct sur l’offre gratuite](https://console.groq.com/docs/rate-limits).

Pour la conversation, DEVX appelle [l’API Responses de Groq](https://console.groq.com/docs/responses-api). Le préfixe `openai/` fait partie du nom du modèle hébergé par Groq. Pendant la discussion, DEVX envoie les consignes de `agent/prompts.py`, le contexte du projet actif, jusqu’à 12 messages récents et les résultats des outils de clarification. Évitez les données sensibles.

Après confirmation, DEVX envoie le nom du projet et le besoin validé à Groq. Une première requête propose les fonctionnalités. La seconde reçoit aussi leurs identifiants et leurs noms pour proposer les tables et les relations. Choisissez un modèle qui accepte les [réponses structurées en mode strict](https://console.groq.com/docs/structured-outputs). En cas de format rejeté ou d’incohérence, DEVX demande une seule correction par étape. Les outils Python produisent le cahier des charges et le SQL localement, puis contrôlent la cohérence de l’ensemble.

En cas d’interruption, ouvrez le projet dans **Assistant** et cliquez sur **Réessayer**. Le besoin reste enregistré. Si la limite de requêtes est atteinte, attendez le renouvellement du quota avant de relancer.

## Architecture et vérification

Le point d’entrée `streamlit_app.py` applique le contrôle d’accès et distribue les **17 écrans** avec `st.navigation`. Les scripts résident dans `app_pages/`. Le dossier `models/` définit les structures de données des projets. Le connecteur Groq se trouve dans `agent/provider.py`. Les anciennes maquettes restent consultables dans `docs/maquettes/`.

### Les cinq modules d’outils de l’agent

Le [registre de l’agent](agent/tool_registry.py) expose **six fonctions réparties dans cinq modules Python**. Le module `requirements` intervient deux fois, d’abord pour clarifier le besoin, puis pour rédiger le cahier des charges après confirmation par l’utilisateur.

| Module | Fonctions | Rôle dans le projet |
|---|---|---|
| [`requirements`](tools/requirements.py) | `analyser_besoin()` et `generer_cahier_charges()` | Repère les informations manquantes et les contradictions dans le besoin proposé. Organise ensuite les objectifs, les acteurs, les règles et les contraintes confirmés en cahier des charges. |
| [`features`](tools/features.py) | `generer_fonctionnalites()` | Vérifie que chaque fonctionnalité proposée correspond à un acteur du projet, respecte les objectifs et les règles du besoin et possède un identifiant unique. Produit la liste des fonctionnalités avec leur priorité. |
| [`database`](tools/database.py) | `creer_schema_bd()` | Vérifie les tables, les champs, les clés et les relations. Contrôle que chaque fonctionnalité est couverte par au moins une table, puis ordonne les tables selon leurs dépendances. |
| [`sql_generator`](tools/sql_generator.py) | `generer_sql()` | Traduit le modèle validé en instructions `CREATE TABLE` pour SQLite 3, avec les clés et les contraintes. Produit le script sans l’exécuter. |
| [`validator`](tools/validator.py) | `verifier_resultats()` | Compare les livrables au besoin confirmé et vérifie que le SQL correspond au modèle. Produit un rapport qui distingue les éléments manquants, les erreurs et les avertissements. |

#### Exemple de la bibliothèque universitaire

Dans la [démo](agent/demo.py), seuls les bibliothécaires peuvent enregistrer les prêts. `requirements` inscrit cette règle dans le cahier des charges. La démo attribue la fonctionnalité **F02 · Enregistrer un emprunt** au bibliothécaire. `features` vérifie que ce rôle et cette règle figurent dans le besoin confirmé.

Pour savoir quel exemplaire a été prêté, la table `emprunts` conserve son identifiant. `database` contrôle le lien entre `emprunts.exemplaire_id` et `exemplaires.id`. `sql_generator` traduit ce lien en clé étrangère. Si le modèle change et que le script conserve l’ancienne référence, `validator` signale l’écart avant l’export.

### Lancer les tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Les tests utilisent des comptes temporaires et simulent le fournisseur distant. Le [guide de démonstration](docs/DEMO.md) décrit le scénario de bibliothèque. Le [suivi des exigences](docs/COMPLIANCE.md) distingue les objectifs internes des règles officielles à confirmer.
