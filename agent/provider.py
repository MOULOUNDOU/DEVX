"""API Responses de Grok. Chaque tour est atomique."""

import json
from collections.abc import Callable
from time import monotonic
from typing import Any

import httpx

from agent import prompts, tool_registry
from agent.coverage import check_plan
from config.ai import RESPONSES_URL, valid_key
from models.project import Project

MAX_REQUESTS = 9
TURN_SECONDS = 150
REQUEST_SECONDS = 45
INVALID = "Réponse IA incomplète ou invalide. Vos données sont conservées. Réessayez."
CREDITS = (
    "Grok a bloqué les appels de votre équipe pour une raison de facturation. "
    "Dans la console xAI, ouvrez Billing → API Credits et vérifiez le solde de crédits "
    "et le plafond mensuel. Le mode local reste disponible."
)
TIMEOUT = (
    "Le délai de réponse de l’IA est dépassé. Réessayez ou lancez la démonstration."
)
TextCallback = Callable[[str], None]


class ProviderError(Exception):
    """Diagnostic interne, sans clé, contenu du projet ou réponse brute."""


class ProjectError(ProviderError):
    """Conseil que l’utilisateur peut appliquer à son projet."""


def _error(code: object) -> str:
    code = str(code)
    if code in ("401", "invalid_api_key"):
        return "Clé xAI refusée. Vérifiez XAI_API_KEY."
    if code in ("402", "credit_balance_exhausted", "insufficient_quota"):
        return CREDITS
    if code == "403":
        return "Grok a refusé l’accès. Vérifiez les autorisations et crédits du compte xAI."
    if code in ("429", "rate_limit_exceeded"):
        return "Quota de requêtes Grok atteint. Réessayez plus tard."
    if code in ("400", "404", "422"):
        return "Requête Grok refusée. Vérifiez XAI_MODEL et les modèles accessibles à votre compte."
    if code in ("500", "502", "503", "504"):
        return "Grok est temporairement indisponible. Réessayez plus tard."
    return INVALID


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
        raise ProjectError(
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
                raise ProjectError(
                    "Raccourcissez le dernier message avant de réessayer."
                )
            break
        recent.append({"role": msg.role, "content": msg.content})
        budget -= len(msg.content)
    return messages + recent[::-1]


def _stream(
    client: httpx.Client,
    params: dict[str, Any],
    deadline: float,
    on_text: TextCallback | None,
) -> list[dict[str, Any]]:
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise ProviderError(TIMEOUT)
    with client.stream(
        "POST", RESPONSES_URL, json=params, timeout=min(REQUEST_SECONDS, remaining)
    ) as response:
        if response.status_code == 403:
            # xAI utilise aussi 403 pour la facturation. Ne jamais afficher le
            # corps brut, qui peut inclure des identifiants ou la clé.
            detail = next(response.iter_bytes(chunk_size=8192), b"").lower()
            if b"available credits" in detail or b"monthly spending limit" in detail:
                raise ProviderError(CREDITS)
        if not response.is_success:
            raise ProviderError(_error(response.status_code))
        # Un événement SSE se termine par une ligne vide. Seul le résultat final
        # peut déclencher un outil, jamais un fragment de ses arguments.
        data: list[str] = []
        for line in response.iter_lines():
            if monotonic() >= deadline:
                raise ProviderError(TIMEOUT)
            if line.startswith("data:"):
                data.append(line[5:].lstrip(" "))
            if line or not data:
                continue
            event = json.loads("\n".join(data))
            data.clear()
            kind = event["type"]
            if kind == "response.output_text.delta" and on_text:
                if not isinstance(event["delta"], str):
                    raise ProviderError(INVALID)
                on_text(event["delta"])
            elif kind == "response.completed":
                result = event["response"]
                if result["status"] != "completed" or not isinstance(
                    result["output"], list
                ):
                    raise ProviderError(INVALID)
                return result["output"]
            elif kind in ("error", "response.failed", "response.incomplete"):
                error = (event.get("response") or event).get("error") or event
                raise ProviderError(_error(error.get("code")))
    raise ProviderError(INVALID)


def _turn(
    client: httpx.Client,
    project: Project,
    model: str,
    confirm: bool,
    on_text: TextCallback | None,
) -> str:
    instructions = prompts.SYSTEM + (
        prompts.GENERATION if confirm else prompts.DISCUSSION
    )
    history = [{"role": "system", "content": instructions}, *_context(project, confirm)]
    deadline = monotonic() + TURN_SECONDS
    done: set[str] = set()
    seen: set[str] = set()
    retry = False
    for _ in range(MAX_REQUESTS):
        tools = tool_registry.available(confirm, done)
        required = bool(tools) and (confirm or retry)
        params = {
            "model": model,
            "stream": True,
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
        items = _stream(client, params, deadline, None if required else on_text)
        if any(
            item["type"] not in {"function_call", "message", "reasoning"}
            for item in items
        ):
            raise ProviderError(INVALID)
        calls = [item for item in items if item["type"] == "function_call"]
        if not calls:
            text = "".join(
                part["text"]
                for item in items
                if item["type"] == "message"
                for part in item["content"]
                if part["type"] == "output_text"
            ).strip()
            if required or not text or len(text) > 32_000:
                raise ProviderError(INVALID)
            return text
        if len(calls) != 1:
            raise ProviderError(INVALID)
        call = calls[0]
        call_id, name = call["call_id"], call["name"]
        if (
            not isinstance(call_id, str)
            or not call_id
            or call_id in seen
            or name not in {t["name"] for t in tools}
        ):
            raise ProviderError(INVALID)
        seen.add(call_id)
        try:
            output = tool_registry.execute(
                project, name, call["arguments"], confirm=confirm, done=done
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
        history.append(call)
        history.append(
            {"type": "function_call_output", "call_id": call_id, "output": output}
        )
    raise ProjectError(
        "La demande est trop complexe. Essayez de la décomposer en plusieurs étapes."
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
    api_key, model = api_key.strip(), model.strip()
    if not api_key:
        raise ProviderError("Clé manquante. Renseignez XAI_API_KEY.")
    if not valid_key(api_key):
        raise ProviderError(
            "Vérifiez la clé xAI. Elle doit commencer par xai- et ne contenir aucun espace."
        )
    if (
        not model.startswith("grok-")
        or len(model) <= 5
        or "/" in model
        or any(c.isspace() for c in model)
    ):
        raise ProviderError("Renseignez un modèle Grok valide dans XAI_MODEL.")
    if confirm and not (project.need.confirmed and project.need.ready):
        raise ProjectError("Clarifiez et confirmez le besoin avant la génération.")
    if confirm:
        try:
            check_plan(project.need)
        except ValueError as exc:
            raise ProjectError(
                "Complétez le plan de données dans la conversation avant de confirmer. "
                + str(exc)
            ) from None
    draft = project.model_copy(deep=True)
    if confirm:
        draft.reviewed = []
        draft.stale = False
        draft.suggestions = []
    try:
        with httpx.Client(
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "text/event-stream",
            },
            follow_redirects=False,
        ) as client:
            text = _turn(client, draft, model, confirm, on_text)
        if confirm and (
            not all((draft.requirements, draft.features, draft.database, draft.sql))
            or draft.report.errors
            or draft.report.contradictions
        ):
            raise ProjectError(
                "Les livrables sont incohérents. Précisez le besoin ou réessayez."
            )
    except httpx.TimeoutException:
        raise ProviderError(TIMEOUT) from None
    except httpx.TransportError:
        raise ProviderError(
            "Grok est inaccessible. Vérifiez votre connexion puis réessayez."
        ) from None
    except (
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
