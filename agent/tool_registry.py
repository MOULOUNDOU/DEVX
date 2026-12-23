"""Contrats des outils, droits par étape et exécution Python sans évaluation de code."""

import json
from copy import deepcopy
from typing import Any

from jsonschema import Draft202012Validator
from pydantic import BaseModel, Field

from agent.coverage import check_plan
from models.database_schema import Database
from models.project import Feature, Need, Project
from tools.database import creer_schema_bd
from tools.features import generer_fonctionnalites
from tools.requirements import analyser_besoin, generer_cahier_charges
from tools.sql_generator import generer_sql
from tools.validator import verifier_resultats


class Analysis(BaseModel):
    need: Need
    suggestions: list[str] = Field(max_length=3)


class Actions(BaseModel):
    features: list[Feature] = Field(min_length=1, max_length=100)


class Empty(BaseModel):
    pass


def _strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Dériver le sous-ensemble JSON Schema de Groq sans exposer les validations humaines."""

    def visit(node: dict) -> None:
        for key in ("title", "default", "maxLength", "minLength"):
            node.pop(key, None)
        if node.get("type") == "object":
            fields = node.get("properties", {})
            fields.pop("confirmed", None)
            fields.pop("validated", None)
            node.update(required=list(fields), additionalProperties=False)
            for field in fields.values():
                visit(field)
        if "items" in node:
            visit(node["items"])
        for field in node.get("anyOf", []):
            visit(field)
        for field in node.get("$defs", {}).values():
            visit(field)

    schema = model.model_json_schema()
    visit(schema)
    return schema


def _tool(
    name: str, description: str, model: type[BaseModel] = Empty
) -> dict[str, Any]:
    return {
        "type": "function",
        "name": name,
        "description": description,
        "strict": True,
        "parameters": _strict_schema(model),
    }


ANALYZE = "analyser_besoin"
SPECIFY = "generer_cahier_charges"
LIST = "generer_fonctionnalites"
MODEL = "creer_schema_bd"
SQL = "generer_sql"
CHECK = "verifier_resultats"

TOOLS = {
    ANALYZE: _tool(
        ANALYZE, "Actualise le besoin complet et les réponses suggérées.", Analysis
    ),
    SPECIFY: _tool(SPECIFY, "Rédige le cahier des charges du besoin confirmé."),
    LIST: _tool(LIST, "Structure et vérifie les fonctionnalités proposées.", Actions),
    MODEL: _tool(
        MODEL, "Vérifie le modèle et sa couverture des fonctionnalités.", Database
    ),
    SQL: _tool(SQL, "Construit le DDL SQLite du modèle validé, sans exécution."),
    CHECK: _tool(CHECK, "Contrôle la cohérence et retourne les anomalies."),
}

# La trace historique du projet n'accorde aucun droit pour le tour courant.
DEPENDENCIES = {
    SPECIFY: set(),
    LIST: set(),
    MODEL: {LIST},
    SQL: {MODEL},
    CHECK: {SPECIFY, SQL},
}


def available(confirm: bool, done: set[str]) -> list[dict[str, Any]]:
    if not confirm:
        return [] if done else [TOOLS[ANALYZE], TOOLS[CHECK]]
    return [
        TOOLS[name]
        for name, required in DEPENDENCIES.items()
        if name not in done and required <= done
    ]


def generation_schema(project: Project, name: str) -> dict[str, Any]:
    """Limiter les choix de Groq au projet courant sans modifier le registre partagé."""
    schema = deepcopy(TOOLS[name]["parameters"])
    if name == LIST:
        fields = schema["$defs"]["Feature"]["properties"]
        fields["actor"]["enum"] = list(dict.fromkeys(project.need.actors))
        fields["objectives"]["items"]["enum"] = list(
            dict.fromkeys(project.need.objectives)
        )
        if project.need.rules:
            fields["rules"]["items"]["enum"] = list(dict.fromkeys(project.need.rules))
        else:
            fields["rules"]["maxItems"] = 0
    elif name == MODEL:
        fields = schema["$defs"]["Table"]["properties"]
        fields["name"]["enum"] = [e.name for e in project.need.entities]
        fields["feature_ids"]["items"]["enum"] = [f.id for f in project.features]
    else:
        raise ValueError(
            "Seuls les fonctionnalités et le modèle nécessitent une proposition."
        )
    return schema


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Champ en double.")
    return obj


def execute(
    project: Project, name: str, arguments: str, *, confirm: bool, done: set[str]
) -> str:
    """Applique un appel autorisé à la copie du projet. Seul le contrôleur peut confirmer."""
    if name not in {tool["name"] for tool in available(confirm, done)}:
        raise ValueError("Outil indisponible à cette étape.")
    if confirm and not (project.need.confirmed and project.need.ready):
        raise ValueError("Le besoin doit être confirmé.")
    if confirm:
        check_plan(project.need)
    if not isinstance(arguments, str) or len(arguments) > 64_000:
        raise ValueError("Arguments incorrects ou trop longs.")
    obj = json.loads(arguments, object_pairs_hook=_unique_fields)
    schema = TOOLS[name]["parameters"]
    if not schema:
        raise ValueError("Arguments incompatibles avec le schéma de l’outil.")
    issue = next(iter(Draft202012Validator(schema).iter_errors(obj)), None)
    if issue:
        # Renvoyer le chemin et la règle pour guider le second essai, sans les valeurs.
        hint = f"{issue.json_path} — {issue.validator}"
        if issue.validator == "required":
            missing = [k for k in issue.validator_value if k not in issue.instance]
            hint += " — champs manquants " + ", ".join(missing)
        elif issue.validator == "additionalProperties" and isinstance(
            issue.schema, dict
        ):
            hint += " — propriétés autorisées " + ", ".join(issue.schema["properties"])
        raise ValueError(f"Arguments incompatibles avec le schéma de l’outil. {hint}")

    result: Any
    if name == ANALYZE:
        analysis = Analysis.model_validate(obj, strict=True)
        need = analyser_besoin(project.description, project.messages, analysis.need)
        check_plan(need)
        project.revise(need)
        project.suggestions = [
            s.strip()[:300] for s in analysis.suggestions if s.strip()
        ]
        # Les arguments de l'appel contiennent déjà le besoin. Ne pas inviter
        # le modèle à recopier tout le schéma dans la réponse à l'utilisateur.
        result = {
            "prêt": project.need.ready,
            "questions": project.need.questions,
            "contradictions": project.need.contradictions,
        }
    elif name == SPECIFY:
        project.requirements = generer_cahier_charges(project.need)
        result = {"sections": list(project.requirements)}
    elif name == LIST:
        features = Actions.model_validate(obj, strict=True).features
        project.features = generer_fonctionnalites(project.need, features)
        result = {"fonctionnalités": {f.id: f.name for f in project.features}}
    elif name == MODEL:
        db = Database.model_validate(obj, strict=True)
        project.database = creer_schema_bd(project.need, project.features, db)
        result = {"tables": [t.name for t in project.database.tables]}
    elif name == SQL and project.database:
        project.sql = generer_sql(project.database)
        result = {"script_généré": bool(project.sql), "exécuté": False}
    elif name == CHECK:
        project.report = verifier_resultats(project)
        result = project.report.model_dump()
    else:
        raise ValueError("Impossible d’exécuter cet outil.")

    done.add(name)
    project.trace.append(name)
    return json.dumps(result, ensure_ascii=False)
