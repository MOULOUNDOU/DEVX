"""Adaptateur OpenAI Responses. Un tour est atomique, même si le flux est interrompu."""

import json
from collections.abc import Callable
from time import monotonic
from typing import Any

import httpx
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)
from openai.types.responses import Response

from agent import prompts, tool_registry
from models.project import Project

MAX_REQUESTS = 9
TURN_SECONDS = 150
REQUEST_SECONDS = 45
INVALID = "Réponse IA incomplète ou invalide. Vos données sont conservées. Réessayez."
TIMEOUT = (
    "Le délai de réponse de l’IA est dépassé. Réessayez ou lancez la démonstration."
)
TextCallback = Callable[[str], None]


class ProviderError(Exception):
    """Message destiné à l'interface. Ne pas y recopier le détail d'une erreur du SDK."""


def _context(project: Project, confirm: bool) -> list[dict[str, Any]]:
    # Les anciens tours peuvent porter des règles périmées. Le besoin confirmé fait foi.
    data = project.model_dump(include={"name", "need"})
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
                raise ProviderError(INVALID)
    raise ProviderError(INVALID)


def _turn(
    client: OpenAI,
    project: Project,
    model: str,
    confirm: bool,
    on_text: TextCallback | None,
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
        response = _stream(client, params, deadline, None if required else on_text)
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
    confirm: bool = False,
    on_text: TextCallback | None = None,
) -> str:
    """Le contrôleur conserve les messages et autorise explicitement la génération."""
    if not api_key.strip():
        raise ProviderError(
            "Clé manquante. Renseignez AI_API_KEY dans .env ou lancez la démonstration."
        )
    if not model.strip():
        raise ProviderError("Renseignez le modèle OpenAI dans AI_MODEL.")
    if confirm and not (project.need.confirmed and project.need.ready):
        raise ProviderError("Clarifiez et confirmez le besoin avant la génération.")
    draft = project.model_copy(deep=True)
    if confirm:
        draft.reviewed = []
        draft.stale = False
        draft.suggestions = []
    try:
        with OpenAI(
            api_key=api_key.strip(),
            base_url="https://api.openai.com/v1",
            timeout=REQUEST_SECONDS,
            max_retries=0,
        ) as client:
            text = _turn(client, draft, model.strip(), confirm, on_text)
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
        raise ProviderError("Clé OpenAI refusée. Vérifiez AI_API_KEY.") from None
    except RateLimitError:
        raise ProviderError(
            "Quota ou limite OpenAI atteint. Vérifiez vos crédits ou réessayez plus tard."
        ) from None
    except (APITimeoutError, httpx.TimeoutException):
        raise ProviderError(TIMEOUT) from None
    except (APIConnectionError, httpx.TransportError):
        raise ProviderError(
            "OpenAI est inaccessible. Vérifiez votre connexion puis réessayez."
        ) from None
    except APIStatusError:
        raise ProviderError(
            "Requête OpenAI refusée. Vérifiez AI_MODEL et votre accès puis réessayez."
        ) from None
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
