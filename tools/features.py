"""Vérification des rôles, priorités et règles des fonctionnalités candidates."""

from agent.coverage import check_actions
from models.project import Feature, Need
from tools.requirements import require_confirmation


def generer_fonctionnalites(need: Need, proposed: list[Feature]) -> list[Feature]:
    require_confirmation(need)
    if not 1 <= len(proposed) <= 100:
        raise ValueError("Une à cent fonctionnalités sont attendues.")
    seen: set[str] = set()
    identities: set[tuple[str, str]] = set()
    result = []
    for draft in proposed:
        feature = Feature.model_validate(draft.model_dump())
        if feature.actor not in need.actors:
            raise ValueError(f"{feature.id} — Acteur absent du besoin confirmé.")
        if not set(feature.rules).issubset(need.rules):
            raise ValueError(f"{feature.id} — Règle différente du besoin confirmé.")
        if not set(feature.objectives).issubset(need.objectives):
            raise ValueError(f"{feature.id} — Objectif différent du besoin confirmé.")
        identity = (feature.name.casefold(), feature.actor.casefold())
        if feature.id.casefold() in seen or identity in identities:
            raise ValueError(
                f"{feature.id} — Identifiant en double ou fonctionnalité contradictoire pour ce rôle."
            )
        identities.add(identity)
        seen.add(feature.id.casefold())
        feature.validated = False
        result.append(feature)
    if need.entities:
        check_actions(need, result)
    return result
