# Conformité de DEVX

Audit du 17 décembre 2026, mise à jour technique du 18 décembre 2026. **Aucune conformité officielle ne peut être attestée.** Le dossier initial ouvert dans VS Code ne contenait aucun historique Git. Le dépôt [MOULOUNDOU/DEVX](https://github.com/MOULOUNDOU/DEVX) est désormais disponible sur GitHub. Aucun règlement, sujet, kit ni barème officiel n’a été identifié dans les ressources accessibles. Le guide de travail MindCraft du 15 décembre, page 8, §12, demande de vérifier ces points avant de figer les choix. Conserver les références et les versions exactes des documents quand ils seront fournis.

## Décisions suspendues à la publication des sources officielles

| Exigence à rechercher | Source et référence exacte | Solution provisoire | État | Preuve à obtenir |
|---|---|---|---|---|
| Périmètre et formats de remise | Sujet et liste des livrables absents | Cinq livrables consultables et exportables en Markdown, JSON et SQL, dossier ZIP, sans PDF ni Word | À confirmer | Articles et consignes de dépôt |
| SDK, langage, modèle, quota et API externes | Kit de développement absent | Python, Streamlit, adaptateur OpenAI optionnel, démonstration locale | À confirmer | Versions et liste des technologies autorisées |
| Recours aux assistants de programmation | Règlement absent | Assistance Codex utilisée pour cette intégration, à déclarer | À confirmer avant soumission | Article ou accord écrit des organisateurs |
| Données, conservation et accès réseau | Règlement et kit absents | Invités en mémoire, comptes et projets dans une base SQLite locale, exports en clair, sans déploiement | À confirmer | Règles de confidentialité et de stockage |
| Notation et démonstration | Grille d’évaluation absente | Parcours bibliothèque et tests automatisés | À confirmer | Critères et modalités de présentation |

## Référentiel interne MindCraft

Les références ci-dessous renvoient à `Guide_equipe_complet_DEVX_MindCraft.pdf`, lu en entier hors dépôt. Elles décrivent les objectifs de l’équipe.

| Objectif interne | Référence | Solution | État | Vérification |
|---|---|---|---|---|
| Clarifier et confirmer avant de générer | p. 2–3, §1–2 | Conversation, résumé et confirmation explicite | Local | tests/test_demo.py |
| Six outils Python indépendants | p. 3, §3 et p. 6, §7 | Registre limité et validation Pydantic | API simulée | tests/test_provider.py |
| Cinq livrables | p. 2, §1 | Projet commun et dépendances invalidées après correction | Local | tests/test_workflow.py |
| SQL déterministe sans exécution réelle | p. 6, §7 | Modèle validé, SQLite 3, test en mémoire | Local | tests/test_database.py |
| Questions, corrections, limites, scénario de repli | p. 6–8, §8–10 | Dialogue guidé et avertissement permanent | Local | docs/DEMO.md |
| Collaboration et secrets | p. 5, §6 | Branche main sur GitHub, fichier .env ignoré | Dépôt public | git remote -v, git check-ignore .env |

Le modèle configuré, son accès réel et les quatre postes des membres restent à vérifier avant le jury. Ne transmettre que des informations autorisées au fournisseur et ne pas publier de clé.
