# Conformité de DEVX

Suivi interne mis à jour le 22 décembre 2026 à partir du [kit du participant](https://hackathon.empireduweb.com/kit) et du [règlement](https://hackathon.empireduweb.com/reglement). Seul le jury peut valider la conformité du projet.

## Préparation du hackathon

| Point | Source | Préparation de DEVX |
|---|---|---|
| Mi-parcours du 23 décembre | Règlement §6, kit §8 | Détailler le problème rencontré au Sénégal, présenter le schéma ci-dessous et faire répondre le prototype sur un cas inédit. |
| Choix techniques | Règlement §8, kit §4–6 | Python, Streamlit et Groq figurent parmi les options proposées. Vérifier le quota avant la démonstration. Le guide local reste disponible en cas de coupure. |
| Code et données | Règlement §8 | L’équipe doit pouvoir expliquer le code écrit pendant le hackathon, y compris les parties réalisées avec Codex. Utiliser des cas fictifs et garder la clé dans le fichier local `.env` ignoré par Git. |
| Finale du campus le 30 décembre | Règlement §6–7, kit §2 et §8 | Préparer une démonstration en direct de cinq minutes avec chaque membre, une page de présentation et le [dépôt GitHub](https://github.com/MOULOUNDOU/DEVX) avec README et captures. Le scénario guidé seul ne montre pas la réponse à une question du jury. |

### Architecture de l’agent

```mermaid
flowchart TD
    A[Utilisateur connecté dans Streamlit] -->|Texte| B[DEVX · projet actif et échanges récents]
    A -->|Vocal validé| V[Groq · Whisper Large V3 Turbo]
    V -->|Transcription| B
    B <--> C[Groq · openai/gpt-oss-20b]
    B --> D[Contrôle des appels aux outils Python]
    D --> E[Analyse du besoin et vérification]
    E --> F[Confirmation dans Streamlit]
    F --> J[Groq · fonctionnalités puis modèle de données]
    J --> G[Outils Python · validation, cahier des charges et SQL]
    G --> H[Vérification de cohérence]
    H --> B
    B <--> I[SQLite locale · projets du compte]
```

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

Le 22 décembre, un essai réel sur un atelier fictif a validé l’appel à `analyser_besoin` et le retour de Groq. Le 23 décembre, un essai de génération avec Groq a produit les cinq livrables et un ZIP vérifié sur une copie en mémoire. Les tests automatisés simulent les réponses du fournisseur. Répéter le parcours complet sur un second poste avant le jury.
