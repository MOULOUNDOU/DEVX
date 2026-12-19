"""Un dossier de départ entièrement explicite, sans appel au fournisseur."""

from models.database_schema import Column, Database, Table
from models.project import Feature, LocalPlan, LocalStep, Message, Need, Project, now
from tools.database import creer_schema_bd
from tools.features import generer_fonctionnalites
from tools.requirements import analyser_besoin, generer_cahier_charges
from tools.sql_generator import generer_sql

QUESTIONS: dict[LocalStep, tuple[str, str]] = {
    "problem": (
        "Quel problème voulez-vous résoudre ?",
        "Décrivez en une phrase ce qui prend du temps ou pose difficulté aujourd’hui.",
    ),
    "actors": (
        "Qui utilisera cette application ?",
        "Commencez par le rôle principal. Séparez les rôles par une virgule ou un retour à la ligne.",
    ),
    "objectives": (
        "Que doit pouvoir faire l’utilisateur principal ?",
        "Indiquez une action par ligne, par exemple « Créer un dossier » et « Suivre son avancement ».",
    ),
    "rules": (
        "Y a-t-il des règles à respecter ?",
        "Une limite, un délai ou une obligation, par exemple. Vous pouvez aussi passer cette étape.",
    ),
    "table": (
        "Quelles données voulez-vous enregistrer ?",
        (
            "Indiquez le nom de la première table, puis ses champs, comme `dossiers, reference, statut`. "
            "Utilisez des noms sans espaces ni accents. Le champ `id` est ajouté automatiquement."
        ),
    ),
}


def _ask(project: Project, step: LocalStep, intro: str = "") -> None:
    question, tip = QUESTIONS[step]
    project.local_step = step
    project.need.questions = [question]
    project.messages.append(
        Message(role="assistant", content=f"{intro}**{question}**\n\n{tip}")
    )
    project.updated_at = now()


def start_dialogue(project: Project) -> None:
    """Une question à la fois, avec les mêmes champs que dans la fiche."""
    if project.demo or project.local_plan or project.need.confirmed:
        raise ValueError("Ce projet ne peut pas démarrer une fiche locale.")
    project.pending = project.failure = ""
    project.suggestions = []
    project.need.problem = project.need.problem or project.problem
    step: LocalStep = "table"
    if not project.need.problem:
        step = "problem"
    elif not project.need.actors:
        step = "actors"
    elif not project.need.objectives:
        step = "objectives"
    elif not project.need.rules:
        step = "rules"
    _ask(
        project,
        step,
        "Je vais vous guider de l’idée au modèle de données. Vous pourrez vérifier le résumé avant de générer les documents.\n\n",
    )


def answer_locally(project: Project, text: str, *, skip_rules: bool = False) -> Project:
    """Valider sur une copie pour ne perdre ni réponse ni étape en cas d'erreur."""
    step = project.local_step
    value = text.strip()
    if not step or (skip_rules and step != "rules") or not value or len(value) > 6000:
        raise ValueError("Saisissez une réponse avant de poursuivre.")
    result = project.model_copy(deep=True)
    result.messages.append(Message(role="user", content=value))
    need = result.need
    if step == "problem":
        if len(value) > 2000:
            raise ValueError("Résumez le problème en 2 000 caractères maximum.")
        need.problem = value
        _ask(result, "actors")
    elif step == "table":
        table, _, fields = value.partition(",")
        try:
            prepare(
                result,
                need.problem,
                "\n".join(need.actors),
                "\n".join(need.objectives),
                "\n".join(need.rules),
                table,
                fields,
            )
        except ValueError:
            raise ValueError(
                "Donnez un nom de table et au moins un champ, séparés par des virgules. "
                "Utilisez des noms distincts de 1 à 63 caractères, sans id, comme dossiers, reference, statut."
            ) from None
    else:
        items = _items(value.replace(",", "\n") if step == "actors" else value)
        if not items or len(items) > 100 or any(len(item) > 2000 for item in items):
            raise ValueError(
                "Précisez de 1 à 100 éléments de 2 000 caractères maximum."
            )
        if step == "actors":
            need.actors = items
            _ask(result, "objectives")
        elif step == "objectives":
            if any(len(item) > 180 for item in items) or len(
                {v.casefold() for v in items}
            ) != len(items):
                raise ValueError(
                    "Indiquez une action distincte de 180 caractères maximum par ligne."
                )
            need.objectives = items
            _ask(result, "rules")
        else:
            need.rules = [] if skip_rules else items
            _ask(result, "table")
    return result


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
    project.local_step = ""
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
                objectives=[objective],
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
