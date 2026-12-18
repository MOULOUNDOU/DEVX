# Présenter DEVX au jury en quatre minutes

**MindCraft · Groupe ISI Dakar**

Ce parcours montre comment cinq choix sur une bibliothèque universitaire deviennent cinq livrables cohérents. Le scénario est celui de l’équipe. Les conditions officielles du concours restent à vérifier dans la [matrice de conformité](COMPLIANCE.md).

## Préparer le poste

Depuis la racine du projet, après [installation](../README.md), ouvrir PowerShell avec l’environnement virtuel activé. Pour travailler hors connexion même si une clé existe, lancer DEVX dans ce terminal avec les commandes suivantes.

```powershell
$env:DEMO_MODE = "true"
python -m pytest tests/test_demo.py -q
python -m streamlit run streamlit_app.py
```

Ouvrir l’adresse locale indiquée dans le terminal. Répéter une fois le parcours complet ci-dessous. Depuis **Mes projets**, télécharger le fichier `.devx.json` du projet terminé et vérifier sa réimportation. Il servira de secours si le navigateur perd la session. Ce fichier contient la conversation en clair. Utiliser uniquement des données fictives.

## 0 à 30 secondes · Poser le problème

> Une étudiante sait qu’elle veut gérer une bibliothèque, mais elle hésite sur les droits des lecteurs, les règles de prêt et les données à conserver. DEVX l’aide à décider avant de commencer à coder.

Dans **Connexion**, choisir **Continuer en mode invité**. Dans **Tableau de bord**, cliquer sur **Lancer la démo**. Montrer le badge **Démo guidée · Sans IA connectée**. Annoncer que le dialogue utilise des choix locaux et que les outils Python produisent et contrôlent les documents. Aucun modèle distant n’intervient dans ce parcours.

## 30 à 90 secondes · Clarifier et confirmer

Lire la phrase initiale dans **Assistant IA**.

> Je souhaite créer une application de gestion de bibliothèque universitaire.

Cliquer sur la première suggestion proposée à chaque étape.

| Décision | Réponse à choisir |
|---|---|
| Problème | Éviter les erreurs de prêt et de retour |
| Utilisateurs et droits | Étudiants et bibliothécaires |
| Catalogue | Livres, auteurs, catégories et exemplaires |
| Quota et durée | 3 livres pendant 14 jours |
| Échéances dépassées | Lister les retards |

Vérifier le résumé avec le jury. Un étudiant consulte ses propres prêts. Seul le bibliothécaire enregistre les sorties et les retours. Insister sur une hypothèse à discuter avec l’établissement, celle d’un auteur unique par livre. Montrer que les documents attendent une confirmation, puis cliquer sur **Confirmer et générer**.

## 90 à 180 secondes · Suivre un emprunt dans les cinq livrables

Dans **Outils appelés**, repérer les fonctions d’analyse, de génération et de contrôle. Dans la navigation, suivre le même emprunt de page en page.

| Page | Ce que le jury peut vérifier |
|---|---|
| **Analyse du besoin** | Les rôles, le problème et les règles de prêt reprennent les réponses. Les hypothèses restent visibles. |
| **Cahier des charges** | Les règles de gestion reprennent le plafond de trois livres et la durée de quatorze jours. |
| **Fonctionnalités** | Parmi les cinq fonctions, le bibliothécaire peut enregistrer un emprunt, saisir le retour et lister les retards. |
| **Modèle de données** | Les six tables sont `lecteurs`, `auteurs`, `categories`, `livres`, `exemplaires` et `emprunts`. Un livre peut avoir plusieurs exemplaires. Un prêt concerne un exemplaire précis et un lecteur. |
| **Générateur SQL** | Dans le script SQLite 3, retrouver les deux clés étrangères de `emprunts`, puis `date_retour_prevue` et `date_retour`. Une date de retour absente représente un prêt en cours. Télécharger le script sans l’exécuter. |

**Point technique à expliquer** — Le générateur construit le SQL à partir du modèle vérifié. La structure permet d’enregistrer un prêt. La future application devra contrôler les permissions, le quota et le calcul des échéances. Les documents nécessitent une relecture humaine.

## 180 à 240 secondes · Changer une décision et reprendre le projet

1. Revenir dans **Assistant IA**. Envoyer `Finalement, je veux 5 livres pendant 21 jours.`
2. Montrer le résumé **À confirmer** et les livrables dépendants **À corriger**. L’ancienne demande reste dans l’historique.
3. Cliquer sur **Confirmer et générer**. Vérifier dans les règles du cahier des charges et dans la fonctionnalité d’emprunt que seule la nouvelle limite s’applique. Le script reste identique puisque les colonnes et les relations n’ont pas changé.
4. Depuis **Mes projets**, utiliser **Exporter** pour télécharger la nouvelle sauvegarde `.devx.json`. L’importer pour retrouver la conversation et les résultats dans une copie distincte.

## En cas d’imprévu

- **Réponse mal comprise** — Reprendre la suggestion affichée. La démo guidée reconnaît un vocabulaire limité et certaines corrections chiffrées.
- **Session interrompue** — Rouvrir DEVX et importer la sauvegarde de répétition depuis **Mes projets**. En mode invité, les projets sont temporaires. Avec un compte local, se reconnecter sur le même poste pour retrouver les projets.
- **Question sur l’IA réelle** — Distinguer le scénario local du mode connecté. En mode connecté, le modèle demande des appels d’outils et Python contrôle leurs arguments. Le parcours ci-dessus ne vérifie ni la clé ni l’accès au modèle. Pour un essai autorisé, ouvrir un nouveau terminal, configurer le fichier `.env` selon le README, relancer DEVX puis se connecter avec un compte local et créer un nouveau projet.
