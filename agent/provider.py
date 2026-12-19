"""API Responses d’OpenAI et OpenRouter. Chaque tour est atomique."""

import json
from collections.abc import Callable
from time import monotonic
from typing import Any

import httpx
from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)
from openai.types.responses import Response

from agent import prompts, tool_registry
from agent.coverage import check_plan
from config.ai import ENDPOINTS, FREE_MODEL, KEY_NAMES, LABELS, Provider
from models.project import Project

MAX_REQUESTS = 9
TURN_SECONDS = 150
REQUEST_SECONDS = 45
INVALID = "Réponse IA incomplète ou invalide. Vos données sont conservées. Réessayez."
CREDITS = (
    "Les crédits de l’API OpenAI sont épuisés. Vérifiez la facturation du projet "
    "OpenAI avant de réessayer. Le mode local reste disponible."
)
QUOTA_CODES = ("credit_balance_exhausted", "insufficient_quota")
ROUTER_LIMIT = (
    "Le quota gratuit d’OpenRouter est atteint ou le modèle est temporairement saturé. "
    "Réessayez plus tard ou continuez en local."
)
TIMEOUT = (
    "Le délai de réponse de l’IA est dépassé. Réessayez ou lancez la démonstration."
)
TextCallback = Callable[[str], None]


class ProviderError(Exception):
    """Message destiné à l'interface. Ne pas y recopier le détail d'une erreur du SDK."""


def _router_error(code: object) -> str:
    if str(code) in ("401", "403", "invalid_api_key"):
        return "Accès OpenRouter refusé. Vérifiez votre clé OPENROUTER_API_KEY et les autorisations du compte."
    if str(code) in ("402", "429", "rate_limit_exceeded", *QUOTA_CODES):
        return ROUTER_LIMIT
    if str(code) in ("404", "502", "503"):
        return "Aucun modèle gratuit compatible n’est disponible sur OpenRouter. Réessayez plus tard ou continuez en local."
    return "OpenRouter n’a pas pu traiter cette demande avec un modèle gratuit. Réessayez ou continuez en local."


def _context(project: Project, confirm: bool) -> list[dict[str, Any]]:
    # Les anciens tours peuvent porter des règles périmées. Le besoin confirmé fait foi.
    data = project.model_dump(include={"name", "need"})
    # Ce champ est réservé au bouton de confirmation et absent du contrat de l’outil.
    data["need"].pop("confirmed", None)
    if not confirm:
        data.update(project.model_dump(include={"description", "problem", "context"}))
        data["features"] = {f.id: f.name for f in project.features}
        if project.database:
            data["tables"] = {
                t.name: [c.name for c in t.columns] for t in project.database.tables
            }
    state = json.dumps(data, ensure_ascii=False)
    if len(state) > 48_000:
        raise ProviderError(
            "Le contexte est trop long. Simplifiez le besoin puis réessayez."
        )
    messages = [{"role": "user", "content": f"État du projet\n{state}"}]
    if confirm:
        return messages

    recent = []
    budget = 16_000
    for msg in reversed(project.messages[-12:]):
        if len(msg.content) > budget:
            if not recent:
                raise ProviderError(
                    "Raccourcissez le dernier message avant de réessayer."
                )
            break
        recent.append({"role": msg.role, "content": msg.content})
        budget -= len(msg.content)
    return messages + recent[::-1]


def _stream(
    client: OpenAI,
    params: dict[str, Any],
    deadline: float,
    on_text: TextCallback | None,
    backend: Provider,
) -> Response:
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise ProviderError(TIMEOUT)
    with client.responses.create(
        **params, stream=True, timeout=min(REQUEST_SECONDS, remaining)
    ) as stream:
        for event in stream:
            if monotonic() >= deadline:
                raise ProviderError(TIMEOUT)
            if event.type == "response.output_text.delta" and on_text:
                on_text(event.delta)
            elif (
                event.type == "response.completed"
                and event.response.status == "completed"
            ):
                return event.response
            elif event.type in ("error", "response.failed", "response.incomplete"):
                error = getattr(getattr(event, "response", None), "error", None)
                code = getattr(error or event, "code", None)
                if backend == "openrouter":
                    raise ProviderError(_router_error(code))
                if code in QUOTA_CODES:
                    raise ProviderError(CREDITS)
                raise ProviderError(INVALID)
    raise ProviderError(INVALID)


def _turn(
    client: OpenAI,
    project: Project,
    model: str,
    confirm: bool,
    on_text: TextCallback | None,
    backend: Provider,
) -> str:
    history = _context(project, confirm)
    instructions = prompts.SYSTEM + (
        prompts.GENERATION if confirm else prompts.DISCUSSION
    )
    deadline = monotonic() + TURN_SECONDS
    done: set[str] = set()
    seen: set[str] = set()
    retry = False
    for _ in range(MAX_REQUESTS):
        tools = tool_registry.available(confirm, done)
        required = bool(tools) and (confirm or retry)
        params = {
            "model": model,
            "instructions": instructions,
            "input": history,
            "store": False,
            "max_output_tokens": 8192 if confirm else 4096,
        }
        if tools:
            params.update(
                tools=tools,
                tool_choice="required" if required else "auto",
                parallel_tool_calls=False,
            )
        response = _stream(
            client, params, deadline, None if required else on_text, backend
        )
        if any(
            item.type not in {"function_call", "message", "reasoning"}
            for item in response.output
        ):
            raise ProviderError(INVALID)
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            text = response.output_text.strip()
            if required or not text or len(text) > 32_000:
                raise ProviderError(INVALID)
            return text
        if len(calls) != 1:
            raise ProviderError(INVALID)
        call = calls[0]
        if (
            not isinstance(call.call_id, str)
            or not call.call_id
            or call.call_id in seen
            or call.name not in {t["name"] for t in tools}
        ):
            raise ProviderError(INVALID)
        seen.add(call.call_id)
        try:
            output = tool_registry.execute(
                project, call.name, call.arguments, confirm=confirm, done=done
            )
            retry = False
        except ValueError as exc:
            # Une correction de structure par le modèle reste possible, sans appel non autorisé.
            if retry:
                raise ProviderError(INVALID) from None
            output = json.dumps(
                {"erreur": str(exc)[:400], "action": "Corriger les arguments"}
            )
            retry = True
        history.extend(item.model_dump(exclude_none=True) for item in response.output)
        history.append(
            {"type": "function_call_output", "call_id": call.call_id, "output": output}
        )
    raise ProviderError(
        "Limite d’appels atteinte. Simplifiez votre demande puis réessayez."
    )


def respond(
    project: Project,
    *,
    api_key: str,
    model: str,
    backend: Provider = "openai",
    confirm: bool = False,
    on_text: TextCallback | None = None,
) -> str:
    """Le contrôleur conserve les messages et autorise explicitement la génération."""
    if backend not in ENDPOINTS:
        raise ProviderError("Fournisseur IA inconnu.")
    if not api_key.strip():
        raise ProviderError(
            f"Clé manquante. Renseignez {KEY_NAMES[backend]} ou lancez la démonstration."
        )
    if backend == "openrouter" and model.strip() != FREE_MODEL:
        raise ProviderError("Seul le modèle gratuit openrouter/free est autorisé.")
    if api_key.strip().startswith("sk-") and api_key.strip().startswith("sk-or-") != (
        backend == "openrouter"
    ):
        raise ProviderError(f"Vérifiez la clé dédiée à {LABELS[backend]}.")
    if not model.strip():
        raise ProviderError("Renseignez le modèle OpenAI dans AI_MODEL.")
    if confirm and not (project.need.confirmed and project.need.ready):
        raise ProviderError("Clarifiez et confirmez le besoin avant la génération.")
    if confirm:
        try:
            check_plan(project.need)
        except ValueError as exc:
            raise ProviderError(
                "Complétez le plan de données dans la conversation avant de confirmer. "
                + str(exc)
            ) from None
    draft = project.model_copy(deep=True)
    if confirm:
        draft.reviewed = []
        draft.stale = False
        draft.suggestions = []
    try:
        with OpenAI(
            api_key=api_key.strip(),
            base_url=ENDPOINTS[backend],
            timeout=REQUEST_SECONDS,
            max_retries=0,
        ) as client:
            text = _turn(client, draft, model.strip(), confirm, on_text, backend)
        if confirm and (
            not all((draft.requirements, draft.features, draft.database, draft.sql))
            or draft.report.errors
            or draft.report.contradictions
        ):
            raise ProviderError(
                "Les livrables sont incohérents. Précisez le besoin ou réessayez."
            )
    except ProviderError:
        raise
    except AuthenticationError:
        if backend == "openrouter":
            raise ProviderError(_router_error(401)) from None
        raise ProviderError("Clé OpenAI refusée. Vérifiez AI_API_KEY.") from None
    except (APITimeoutError, httpx.TimeoutException):
        raise ProviderError(TIMEOUT) from None
    except (APIConnectionError, httpx.TransportError):
        raise ProviderError(
            f"{LABELS[backend]} est inaccessible. Vérifiez votre connexion puis réessayez."
        ) from None
    except APIError as exc:
        # Le SDK signale aussi certaines erreurs au milieu d’un flux HTTP 200.
        if backend == "openrouter":
            code = exc.status_code if isinstance(exc, APIStatusError) else exc.code
            raise ProviderError(_router_error(code)) from None
        if exc.code in QUOTA_CODES:
            raise ProviderError(CREDITS) from None
        if isinstance(exc, RateLimitError):
            raise ProviderError(
                "Quota ou limite OpenAI atteint. Vérifiez vos crédits ou réessayez plus tard."
            ) from None
        if isinstance(exc, APIStatusError):
            raise ProviderError(
                "Requête OpenAI refusée. Vérifiez AI_MODEL et votre accès puis réessayez."
            ) from None
        raise ProviderError(INVALID) from None
    except (
        OpenAIError,
        httpx.HTTPError,
        ValueError,
        TypeError,
        AttributeError,
        LookupError,
        RecursionError,
    ):
        # Les exceptions de décodage du flux peuvent contenir le corps brut de la requête.
        raise ProviderError(INVALID) from None

    for field in (
        "need",
        "requirements",
        "features",
        "database",
        "sql",
        "report",
        "suggestions",
        "trace",
        "stale",
        "reviewed",
    ):
        setattr(project, field, getattr(draft, field))
    return text
