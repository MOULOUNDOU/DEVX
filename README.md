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
| Projet libre en local | **Nouveau projet**. Renseignez une idée ou sélectionnez un exemple, puis complétez la fiche dans l’assistant. La fiche propose une fonction par opération, attribuée au premier acteur, et une première table avec des champs texte. Ajustez les rôles, les types et les relations dans les éditeurs. |
| Projet libre avec OpenAI | Avec un compte et une configuration active, dialoguez avec l’assistant. Relisez les hypothèses avant de valider la génération. Les invités et la démo restent en mode local. |

Le bouton **Confirmer et générer** prépare les cinq livrables. Une modification du besoin retire ceux qui dépendent de la version précédente. Après avoir modifié une fonctionnalité, revoyez le modèle pour régénérer le SQL. DEVX n’exécute jamais le script produit.

### Récupérer les fichiers

- Depuis **Mes projets → Exporter**, téléchargez une sauvegarde `.devx.json` avec la conversation. **Importer un projet** accepte une sauvegarde de 5 Mo maximum et crée une copie à relire. Aucun appel à l’IA ne part à l’import.
- Depuis **Générateur SQL → Dossier complet (.zip)**, récupérez trois fichiers Markdown, le modèle JSON et le script SQL. Le dossier ne contient ni l’historique de discussion ni les informations de compte.
- Pour un fichier individuel, utilisez **Télécharger** dans le livrable correspondant.

## Données et accès

Les comptes, profils, préférences, états de lecture et projets sont conservés dans `~/.devx/devx.sqlite3`, sur le poste qui exécute DEVX. La variable `DEVX_DB_PATH` permet de choisir un autre fichier. La base de l’application est distincte des scripts SQL générés.

Les mots de passe sont traités par scrypt avec un sel aléatoire par compte. Les conversations, profils et fichiers de projet sont en clair. Protégez l’accès au poste et aux copies exportées. Pour sauvegarder l’ensemble des comptes, arrêtez DEVX avant de copier la base.

**Mot de passe oublié** utilise l’adresse et le code de récupération à usage unique. Après réinitialisation, gardez le nouveau code. Il n’y a ni vérification d’adresse par e-mail ni récupération par messagerie. Les comptes sont propres à cette installation. Cette configuration est destinée à un usage local sur `127.0.0.1`. Avant toute exposition publique, prévoyez une gestion des identités, des droits et des quotas adaptée au serveur.

## Mode IA facultatif

Copiez `.env.example` sous le nom `.env` sans remplacer une configuration existante. Renseignez `AI_API_KEY` et un modèle accessible dans `AI_MODEL`, puis réglez `DEMO_MODE=false`. Redémarrez DEVX et créez un nouveau projet libre. Ne publiez jamais ce fichier. La configuration est commune aux comptes locaux de cette installation. Le service reçoit le besoin, des éléments du projet et le contexte de discussion nécessaire. Les appels peuvent être facturés. Évitez les données sensibles.

## Architecture et vérification

Le point d’entrée `streamlit_app.py` applique le contrôle d’accès et distribue les **17 écrans** avec `st.navigation`. Les scripts résident dans `app_pages/`. Les composants, services, modèles, outils et adaptateurs IA sont séparés. Les anciennes maquettes restent consultables dans `docs/maquettes/`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Les tests utilisent des comptes temporaires et simulent le fournisseur distant. Le [guide de démonstration](docs/DEMO.md) décrit le scénario de bibliothèque. Le [suivi des exigences](docs/COMPLIANCE.md) distingue les objectifs internes des règles officielles à confirmer.
