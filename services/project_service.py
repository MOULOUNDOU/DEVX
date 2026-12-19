"""Orchestration transactionnelle d'un tour, commune à l'UI et aux tests."""

import os
from collections.abc import Callable
from dataclasses import dataclass, field

from pydantic import ValidationError

from config.ai import FREE_MODEL, KEY_NAMES, LABELS, Provider
from models.database_schema import Database
from models.project import Feature, Message, Project, now
from tools.database import creer_schema_bd
from tools.features import generer_fonctionnalites
from tools.sql_generator import generer_sql
from tools.validator import verifier_resultats


@dataclass(frozen=True)
class Settings:
    key: str = field(default="", repr=False)
    model: str = "gpt-4.1-mini"
    offline: bool = False
    provider: Provider = "openai"

    @classmethod
    def load(cls, selected: str | None = None, *, router_key: str = ""):
        choice = selected or os.getenv("AI_PROVIDER", "openrouter").strip().lower()
        # Seul un choix explicite autorise l’usage du fournisseur payant.
        provider: Provider = "openai" if choice == "openai" else "openrouter"
        key = os.getenv(KEY_NAMES[provider], "").strip()
        if provider == "openrouter":
            key = router_key.strip() or key
            model = os.getenv("OPENROUTER_MODEL", "").strip() or FREE_MODEL
        else:
            model = os.getenv("AI_MODEL", "").strip() or "gpt-4.1-mini"
        return cls(
            key=key,
            model=model,
            provider=provider,
            offline=os.getenv("DEMO_MODE", "false").strip().lower()
            not in ("0", "no", "false", "off"),
        )

    @property
    def label(self) -> str:
        return LABELS[self.provider]

    @property
    def connected(self):
        return bool(self.key and not self.offline)


def new_project(
    name: str, description: str, *, problem="", context="", demo=False
) -> Project:
    description = description.strip()
    if not description:
        raise ValueError("Décrivez votre idée en quelques mots.")
    p = Project(
        name=name.strip() or description.splitlines()[0][:55],
        description=description,
        problem=problem,
        context=context,
        demo=demo,
    )
    queue(p, description)
    return p


def queue(p: Project, text: str = "", *, confirm=False):
    if p.pending:
        raise ValueError("Une réponse est déjà attendue.")
    if confirm:
        if not p.need.ready or p.need.confirmed:
            raise ValueError("Vérifiez le résumé avant de confirmer.")
        p.pending = "confirm"
    else:
        if not text.strip() or len(text) > 6000:
            raise ValueError("Votre message doit contenir entre 1 et 6 000 caractères.")
        p.messages.append(Message(role="user", content=text))
        p.pending = "respond"
    p.updated_at = now()


def process(
    p: Project, settings: Settings, on_text: Callable[[str], None] | None = None
) -> Project:
    """Aucune réponse partielle n'écrase l'état confirmé. Réessai sans doubler le message."""
    if not p.pending:
        return p
    draft = p.model_copy(deep=True)
    confirm = p.pending == "confirm"
    draft.failure = ""
    if confirm:
        if not draft.need.ready:
            p.failure = "Le résumé doit être complet pour générer."
            return p
        draft.need.confirmed = True
    try:
        if draft.local_plan and confirm:
            from services.local_design import generate

            reply = generate(draft)
        elif draft.demo:
            from agent.demo import respond

            reply = respond(draft, confirm=confirm)
        else:
            if not settings.connected:
                p.failure = f"{settings.label} indisponible. Vérifiez {KEY_NAMES[settings.provider]} et DEMO_MODE dans les paramètres de DEVX."
                return p
            from agent import provider

            try:
                reply = provider.respond(
                    draft,
                    api_key=settings.key,
                    model=settings.model,
                    backend=settings.provider,
                    confirm=confirm,
                    on_text=on_text,
                )
            except provider.ProviderError as exc:
                p.failure = str(exc)
                return p
        if confirm:
            draft.report = verifier_resultats(draft)
            if draft.report.errors or draft.report.missing:
                p.failure = (
                    "Vérification incomplète. "
                    + " · ".join(draft.report.errors + draft.report.missing)[:700]
                )
                return p
            draft.stale = False
            draft.reviewed = []
            draft.messages.append(
                Message(
                    role="user",
                    content="Je confirme le besoin et demande les cinq livrables.",
                )
            )
        draft.messages.append(Message(role="assistant", content=reply))
        draft.pending = ""
        draft.updated_at = now()
        return draft
    except (ValueError, TypeError, KeyError, IndexError, OverflowError):
        p.failure = "Les données reçues ne sont pas cohérentes. Réessayez ou apportez une précision."
        return p


def update_feature(p: Project, feature: Feature):
    if not any(f.id == feature.id for f in p.features):
        raise ValueError("Fonctionnalité inconnue.")
    updated = [feature if f.id == feature.id else f for f in p.features]
    generer_fonctionnalites(p.need, updated)
    p.features = updated
    p.reviewed = [k for k in p.reviewed if k == "requirements"]
    # L'ancien modèle reste disponible comme brouillon dans l'éditeur, jamais son SQL.
    p.sql = ""
    p.stale = True
    p.updated_at = now()
    p.report = verifier_resultats(p)


def update_model(p: Project, data: str):
    if len(data) > 256000:
        raise ValueError("Modèle trop volumineux.")
    try:
        db = Database.model_validate_json(data)
    except ValidationError as exc:
        first = exc.errors(include_input=False)[0]
        raise ValueError(
            f"Structure ou type incorrect. Vérifiez {'.'.join(map(str, first['loc'])) or 'le JSON'}."
        ) from None
    model = creer_schema_bd(p.need, p.features, db)
    sql = generer_sql(model)
    p.database, p.sql = model, sql
    p.stale = False
    p.reviewed = [k for k in p.reviewed if k not in ("data_model", "sql")]
    p.report = verifier_resultats(p)
    p.updated_at = now()
