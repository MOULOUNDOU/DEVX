# Audit Google Stitch — DEVX

- Projet : **DEVX Software Design Agent** (`projects/8872142526511255359`)
- Contenu : un système de design et 15 écrans desktop.
- Tailles source : 1280 × 1024 px, sauf Assistant IA (1280 × 1193 px).
- Exports HTML des 15 écrans récupérés via MCP.

## Inventaire des écrans

1. Connexion
2. Tableau de bord
3. Assistant IA
4. Modèle de données
5. Générateur SQL
6. Inscription
7. Nouveau projet
8. Cahier des charges
9. Fonctionnalités
10. Historique
11. Mes projets
12. Profil utilisateur
13. Paramètres
14. Notifications
15. Aide et assistance

## Tokens et éléments communs

- Bleu primaire `#1557A6`, bleu profond `#123B70`, bleu secondaire `#2878C8`, teinte `#EAF3FC`.
- Arrière-plan `#F5F7FA`, surface `#FFFFFF`, texte `#0D1D2D`, texte secondaire `#526174`, bordure `#E2E8F0`.
- États : succès `#15966A`, attention `#E69A32`, erreur `#D94848`.
- Inter pour l’interface, Source Code Pro pour le SQL et les identifiants.
- Sidebar 260 px, barre supérieure 64 px, grille fluide, marges de 24 px et pas d’espacement de 4/8 px.
- Rayons : 6 px pour les champs compacts, 8 px pour les contrôles, 12 px pour les cartes.
- Navigation latérale, contexte de projet actif, profil, badges d’état, cartes, champs, tableaux et onglets.
- Les maquettes utilisent des icônes SVG et déclarent Lucide. Aucun fichier image raster n’est référencé dans les exports HTML récupérés.

## Éléments non récupérables via MCP

Les réponses `get_screen` ne contenaient pas de captures (`screenshot` vide). Le Design MD référence les fiches `components/badge.html`, `button.html`, `card.html`, `input-field.html`, `table.html` et `tabs.html`, mais aucune ressource ou identifiant téléchargeable n’était exposé. Les essais de téléchargement avec des chemins construits ont renvoyé « invalid argument ». Aucun logo séparé n’était référencé dans les exports HTML.

## Plan de reproduction appliqué

1. Reprendre la palette, les polices, les dimensions et la hiérarchie partagée.
2. Utiliser `st.Page` et `st.navigation` pour les 15 pages.
3. Centraliser le shell de navigation, les cartes, badges et tokens CSS.
4. Construire chaque écran dans un module dédié, avec des données de démonstration.
5. Conserver les interactions locales dans `st.session_state`, sans backend ni API externe.
