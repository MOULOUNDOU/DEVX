"""Un dossier de départ entièrement explicite, sans appel au fournisseur."""

from models.database_schema import Column, Database, Table
from models.project import Feature, LocalPlan, Message, Need, Project, now
from tools.database import creer_schema_bd
from tools.features import generer_fonctionnalites
from tools.requirements import analyser_besoin, generer_cahier_charges
from tools.sql_generator import generer_sql


def _items(value: str) -> list[str]:
    return list(dict.fromkeys(x.strip() for x in value.splitlines() if x.strip()))


def prepare(
    project: Project,
    problem: str,
    actors: str,
    objectives: str,
    rules: str,
    table: str,
    fields: str,
) -> None:
    """Ne modifie le projet qu'après validation de tout le formulaire."""
    plan = LocalPlan(
        table=table, fields=[f.strip() for f in fields.split(",") if f.strip()]
    )
    names = {f.casefold() for f in plan.fields}
    if (
        "id" in names
        or len(names) != len(plan.fields)
        or plan.table.casefold().startswith("sqlite_")
    ):
        raise ValueError("Nom réservé ou nom de champ en double.")
    need = Need(
        problem=problem,
        actors=_items(actors),
        objectives=_items(objectives),
        rules=_items(rules),
        facts=[
            *[
                project.description[i : i + 2000]
                for i in range(0, len(project.description), 2000)
                if project.description[i : i + 2000].strip()
            ],
            *([project.context] if project.context else []),
            f"Table initiale « {plan.table} » avec les champs id, {', '.join(plan.fields)}.",
        ],
        assumptions=[
            "Les opérations sont attribuées au premier acteur. Vérifiez leurs responsables dans Fonctionnalités.",
            "Le modèle commence par une table et des champs texte. Adaptez les types et les relations dans Modèle de données.",
        ],
    )
    need = analyser_besoin(project.description, project.messages, need)
    if (
        not need.ready
        or any(len(o) > 180 for o in need.objectives)
        or len({o.casefold() for o in need.objectives}) != len(need.objectives)
    ):
        raise ValueError("Vérifiez le problème, les acteurs et les opérations.")
    if (
        project.need.model_dump(exclude={"confirmed"})
        == need.model_dump(exclude={"confirmed"})
        and project.local_plan == plan
    ):
        return
    project.revise(need)
    project.local_plan = plan
    project.trace.append("analyser_besoin")
    project.pending = project.failure = ""
    project.suggestions = []
    project.messages.append(
        Message(
            role="assistant",
            content="Votre fiche de conception est prête. Vérifiez les hypothèses et confirmez le résumé pour générer les livrables.",
        )
    )
    project.updated_at = now()


def generate(project: Project) -> str:
    plan, need = project.local_plan, project.need
    if not plan or not need.confirmed or not need.ready:
        raise ValueError("Confirmez le besoin avant de générer.")
    project.requirements = generer_cahier_charges(need)
    project.features = generer_fonctionnalites(
        need,
        [
            Feature(
                id=f"F{i:02}",
                name=objective,
                actor=need.actors[0],
                priority="Haute",
                description=f"{need.actors[0]} · {objective[:1].lower() + objective[1:]}.",
                rules=need.rules,
            )
            for i, objective in enumerate(need.objectives, 1)
        ],
    )
    table = Table(
        name=plan.table,
        feature_ids=[f.id for f in project.features],
        columns=[
            Column(name="id", type="INTEGER", primary_key=True),
            *(Column(name=name, type="TEXT") for name in plan.fields),
        ],
    )
    project.database = creer_schema_bd(need, project.features, Database(tables=[table]))
    project.sql = generer_sql(project.database)
    project.trace.extend(
        [
            "generer_cahier_charges",
            "generer_fonctionnalites",
            "creer_schema_bd",
            "generer_sql",
            "verifier_resultats",
        ]
    )
    return "Les cinq livrables sont prêts. Vérifiez les acteurs et les priorités, puis complétez les tables, les types et les relations dans le modèle de données."
