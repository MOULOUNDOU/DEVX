"""API Responses de Groq. Chaque tour est atomique."""

import json
import re
from collections.abc import Callable
from time import monotonic
from typing import Any

import httpx

from agent import prompts, tool_registry
from agent.coverage import check_plan
from config.ai import RESPONSES_URL, valid_key
from models.project import Project

MAX_REQUESTS = 3  # Analyse, éventuelle correction et réponse.
TURN_SECONDS = 150
REQUEST_SECONDS = 45
INVALID = "Réponse IA incomplète ou invalide. Vos données sont conservées. Réessayez."
QUOTA = "Quota de requêtes Groq atteint. Réessayez plus tard."
CREDITS = (
    "Vérifiez les crédits et les limites de votre compte dans la console Groq. "
    "Le mode local reste disponible."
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
        return "Clé Groq refusée. Vérifiez GROQ_API_KEY."
    if code in ("402", "credit_balance_exhausted", "insufficient_quota"):
        return CREDITS
    if code == "403":
        return (
            "Groq a refusé l’accès. Vérifiez les autorisations du projet et du modèle."
        )
    if code == "413":
        return "Requête trop volumineuse pour Groq. Réduisez le contexte du projet."
    if code in ("429", "rate_limit_exceeded"):
        return QUOTA
    if code in ("400", "404", "422"):
        return "Requête Groq refusée. Vérifiez GROQ_MODEL et les modèles accessibles à votre compte."
    if code in ("500", "502", "503", "504"):
        return "Groq est temporairement indisponible. Réessayez plus tard."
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


def _generate(client: httpx.Client, project: Project, model: str) -> str:
    """Deux propositions structurées, puis validation et production locales."""
    deadline = monotonic() + TURN_SECONDS
    done: set[str] = set()

    def run(name: str, arguments: str = "{}") -> None:
        tool_registry.execute(project, name, arguments, confirm=True, done=done)

    context = _context(project, True)
    run(tool_registry.SPECIFY)
    for name, instruction, label in (
        (tool_registry.LIST, prompts.FEATURES, "les fonctionnalités"),
        (tool_registry.MODEL, prompts.DATABASE, "le modèle de données"),
    ):
        messages = [
            {"role": "system", "content": prompts.SYSTEM + instruction},
            *context,
        ]
        if name == tool_registry.MODEL:
            features = {f.id: f.name for f in project.features}
            messages.append(
                {
                    "role": "user",
                    "content": "Fonctionnalités validées\n"
                    + json.dumps(features, ensure_ascii=False),
                }
            )
        schema = tool_registry.generation_schema(project, name)
        for attempt in range(2):
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise ProviderError(TIMEOUT)
            response = client.post(
                RESPONSES_URL,
                headers={"Accept": "application/json"},
                json={
                    "model": model,
                    "input": messages,
                    "max_output_tokens": 8192,
                    "text": {
                        "format": {
                            "type": "json_schema",
                            "name": name,
                            "strict": True,
                            "schema": schema,
                        }
                    },
                },
                timeout=min(remaining, REQUEST_SECONDS),
            )
            if response.status_code == 400 and _schema_rejected(response):
                if attempt:
                    raise ProjectError(
                        f"Le format reçu pour {label} est invalide. Votre besoin est conservé. Réessayez."
                    )
                messages.append(
                    {
                        "role": "user",
                        "content": "Corrige le format JSON. Respecte tous les champs obligatoires, "
                        "les types, les références table.colonne et les valeurs autorisées.",
                    }
                )
                continue
            if not response.is_success:
                raise ProviderError(_error(response.status_code))
            data = response.json()
            if data.get("status") != "completed":
                raise ProjectError(
                    f"La génération a été interrompue pour {label}. Le besoin est conservé. Réessayez."
                )
            outputs = [item for item in data["output"] if item["type"] != "reasoning"]
            if len(outputs) != 1 or outputs[0]["type"] != "message":
                raise ProviderError(INVALID)
            parts = outputs[0]["content"]
            if len(parts) != 1 or parts[0]["type"] != "output_text":
                raise ProviderError(INVALID)
            try:
                run(name, parts[0]["text"])
                break
            except ValueError as exc:
                if attempt:
                    raise ProjectError(
                        f"Impossible de valider {label} par rapport au besoin confirmé. "
                        "Réessayez ou annulez la demande pour préciser le besoin."
                    ) from None
                messages.append(
                    {
                        "role": "user",
                        "content": "Reprends la proposition complète en corrigeant ce problème de validation. "
                        + str(exc)[:400],
                    }
                )
    run(tool_registry.SQL)
    run(tool_registry.CHECK)
    return "Les cinq livrables sont prêts. Vérifiez les fonctionnalités, les tables et les relations avant l’export."


def _schema_rejected(response: httpx.Response) -> bool:
    """Groq peut rejeter le JSON généré avant de livrer la réponse."""
    try:
        return response.json()["error"]["code"] == "json_validate_failed"
    except (ValueError, LookupError, TypeError):
        return False


def _discuss(
    client: httpx.Client,
    project: Project,
    model: str,
    on_text: TextCallback | None,
) -> str:
    instructions = prompts.SYSTEM + prompts.DISCUSSION
    history = [{"role": "system", "content": instructions}, *_context(project, False)]
    deadline = monotonic() + TURN_SECONDS
    done: set[str] = set()
    seen: set[str] = set()
    retry = False
    for _ in range(MAX_REQUESTS):
        tools = tool_registry.available(False, done)
        required = bool(tools) and retry
        params = {
            "model": model,
            "stream": True,
            "input": history,
            "max_output_tokens": 4096,
        }
        if tools:
            params.update(
                tools=tools,
                tool_choice="required" if required else "auto",
                parallel_tool_calls=False,
            )
        analyzed = tool_registry.ANALYZE in done
        # Contrôler la réponse qui suit l'analyse avant d'afficher un éventuel
        # écho des arguments JSON. Les autres réponses restent progressives.
        items = _stream(
            client, params, deadline, None if required or analyzed else on_text
        )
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
            if analyzed:
                if re.search(r'```json|\{\s*"', text, re.IGNORECASE):
                    need = project.need
                    if need.contradictions:
                        text = (
                            f"Pouvez-vous clarifier ce point ? {need.contradictions[0]}"
                        )
                    elif need.questions:
                        text = need.questions[0]
                    else:
                        text = "Relisez la synthèse, puis confirmez le besoin ou indiquez vos corrections."
                if on_text:
                    on_text(text)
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
                project, name, call["arguments"], confirm=False, done=done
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
        raise ProviderError("Clé manquante. Renseignez GROQ_API_KEY.")
    if not valid_key(api_key):
        raise ProviderError(
            "Vérifiez la clé Groq. Elle doit commencer par gsk_ et ne contenir aucun espace."
        )
    if not re.fullmatch(
        r"(?:[a-zA-Z0-9][a-zA-Z0-9_.-]*/)?[a-zA-Z0-9][a-zA-Z0-9_.-]*", model
    ):
        raise ProviderError("Renseignez un modèle Groq valide dans GROQ_MODEL.")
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
            text = (
                _generate(client, draft, model)
                if confirm
                else _discuss(client, draft, model, on_text)
            )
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
            "Groq est inaccessible. Vérifiez votre connexion puis réessayez."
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
