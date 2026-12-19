"""Extraction proposée par l'agent et normalisation des éléments du besoin."""

from models.project import Message, Need


def analyser_besoin(description: str, history: list[Message], proposed: Need) -> Need:
    """Applique les contrôles communs après extraction (modèle ou scénario guidé).

    L'historique est une suite d'éléments datés. Ne pas réinjecter d'anciennes
    règles à partir de messages déjà corrigés.
    """
    if not description.strip() or len(description) > 6000:
        raise ValueError("Décrivez votre idée en 1 à 6 000 caractères.")
    need = Need.model_validate(proposed.model_dump())
    need.confirmed = False
    for key, values in need.model_dump().items():
        if key != "entities" and isinstance(values, list):
            setattr(need, key, list(dict.fromkeys(values)))
    known = set(need.facts + need.rules + need.objectives + need.actors)
    for fact in known.intersection(need.assumptions):
        need.contradictions.append(f"Fait ou hypothèse à préciser — {fact}")
    if not need.questions and not need.contradictions:
        if not need.problem:
            need.questions.append("Quel problème concret cherchez-vous à résoudre ?")
        if not need.actors:
            need.questions.append("Qui utilisera l’application et avec quel rôle ?")
        if not need.objectives:
            need.questions.append("Quelles opérations doit-on pouvoir réaliser ?")
    if history and not any(m.role == "user" for m in history):
        raise ValueError(
            "Un message de l’utilisateur est nécessaire pour cette analyse."
        )
    return need


def require_confirmation(need: Need) -> None:
    if not need.confirmed or not need.ready:
        raise ValueError(
            "Clarifiez les points ouverts et confirmez le besoin avant de générer."
        )


def generer_cahier_charges(need: Need) -> dict[str, list[str]]:
    require_confirmation(need)
    return {
        "Présentation du projet": need.facts.copy() or [need.problem],
        "Problématique": [need.problem],
        "Objectifs": need.objectives.copy(),
        **(
            {"Données et relations": [e.label() for e in need.entities]}
            if need.entities
            else {}
        ),
        "Acteurs": need.actors.copy(),
        "Périmètre": [
            f"Le projet couvre les opérations confirmées pour {', '.join(need.actors)}.",
            *need.facts,
        ],
        "Exigences fonctionnelles": [
            f"EF-{i:02} · {goal}" for i, goal in enumerate(need.objectives, 1)
        ],
        "Exigences non fonctionnelles": need.non_functional.copy(),
        "Règles de gestion": need.rules.copy(),
        "Contraintes": need.constraints.copy(),
        "Hypothèses": need.assumptions.copy(),
        "Points restant à confirmer": [
            *need.questions,
            *need.contradictions,
            *need.assumptions,
        ],
    }
