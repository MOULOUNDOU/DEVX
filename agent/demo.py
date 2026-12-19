"""Parcours guidé local. Les réponses proposées constituent des choix de scénario."""

import re
import unicodedata

from models.database_schema import Column, Database, Table
from models.project import Feature, Need, Project
from tools.database import creer_schema_bd
from tools.features import generer_fonctionnalites
from tools.requirements import analyser_besoin, generer_cahier_charges
from tools.sql_generator import generer_sql
from tools.validator import verifier_resultats

IDEA = "Je souhaite créer une application de gestion de bibliothèque universitaire."
GOALS = [
    "Éviter les erreurs de prêt et de retour",
    "Repérer les exemplaires disponibles",
]
ROLES = ["Étudiants et bibliothécaires", "Étudiants, enseignants et bibliothécaires"]
CATALOGS = [
    "Livres, auteurs, catégories et exemplaires",
    "Livres, auteurs et exemplaires",
]
TERMS = ["3 livres pendant 14 jours", "5 livres pendant 21 jours"]
ALERTS = ["Lister les retards", "Aucun signalement de retard"]
STAFF = "Bibliothécaire"
ACCEPT = "Valider ces droits"
ACCESS = (
    "Les lecteurs consultent le catalogue et leurs propres emprunts. "
    "Seuls les bibliothécaires gèrent les livres, les prêts et les retours."
)
LATE_RULE = "Un prêt non rendu est en retard dès que la date prévue est dépassée."
NO_ALERT = "Les retards ne font pas l’objet d’un signalement."
LOANS = "Consulter la disponibilité des livres et suivre les prêts et retours."
CATALOG = "Gérer le catalogue et les exemplaires physiques."
OVERDUE = "Lister les prêts en retard."
State = dict[str, str]


def _questions(state: State) -> list[tuple[str, list[str]]]:
    pending = []
    if "goal" not in state:
        pending.append(("Quel problème souhaitez-vous résoudre en priorité ?", GOALS))
    if "roles" not in state:
        pending.append(
            (
                f"Je propose ces droits. {ACCESS} Pour quels utilisateurs les validez-vous ?",
                ROLES,
            )
        )
    elif "permission" not in state:
        pending.append((f"Souhaitez-vous appliquer ces droits ? {ACCESS}", [ACCEPT]))
    if "catalog" not in state:
        pending.append(
            ("Que doit contenir le catalogue de la bibliothèque ?", CATALOGS)
        )
    if "limit" not in state and "days" not in state:
        pending.append(
            (
                "Combien de livres un lecteur peut-il emprunter à la fois et pour quelle durée ?",
                TERMS,
            )
        )
    elif "days" not in state:
        pending.append(("Quelle est la durée du prêt ?", ["14 jours", "21 jours"]))
    elif "limit" not in state:
        pending.append(
            ("Combien de livres par lecteur à la fois ?", ["3 livres", "5 livres"])
        )
    if "late" not in state:
        pending.append(
            ("Que faire des exemplaires non rendus après la date prévue ?", ALERTS)
        )
    return pending


def _normalize(text: str) -> str:
    folded = (
        unicodedata.normalize("NFKD", text.casefold())
        .encode("ascii", "ignore")
        .decode()
    )
    return " ".join(re.findall(r"[a-z0-9]+", folded))


def _changes(text: str, state: State) -> State:
    """Reconnaître les choix et quelques formulations libres sans décider à la place du lecteur."""
    normalized = _normalize(text)
    if "?" in text:
        return {}
    if "roles" in state and normalized == _normalize(ACCEPT):
        return {"permission": ACCESS}
    for key, choices in (
        ("goal", GOALS),
        ("catalog", CATALOGS),
        ("late", ALERTS),
    ):
        for option in choices:
            if normalized == _normalize(option):
                return {key: option}
    if re.search(r"\b(ou|peut etre|pas|sans|aucun|non|sauf|ni|jamais)\b", normalized):
        return {}
    if re.search(r"-\s*\d|\d[.,/]\d", text):
        return {}
    changes = {}
    if (
        "etudiant" in normalized
        and "bibliothecaire" in normalized
        and "admin" not in normalized
    ):
        changes["roles"] = ROLES[1] if "enseignant" in normalized else ROLES[0]
        # La simple mention des acteurs ne vaut pas accord sur leurs permissions.
        offered = _questions(state)
        if offered and offered[0][1] == ROLES and normalized in map(_normalize, ROLES):
            changes["permission"] = ACCESS
    if all(
        word in normalized for word in ("livre", "auteur", "exemplaire", "categorie")
    ):
        changes["catalog"] = CATALOGS[0]
    if re.search(
        r"\b(lister|afficher|signaler|suivre|reperer) les retards\b", normalized
    ):
        changes["late"] = ALERTS[0]
    for key, unit in (("limit", "livre|ouvrage|emprunt|pret"), ("days", "jour")):
        values = re.findall(rf"\b(\d+) (?:{unit})s?\b", normalized)
        if values:
            if len(set(values)) != 1 or len(values[0]) > 4 or int(values[0]) == 0:
                return {}
            changes[key] = str(int(values[0]))
    # Un volume de catalogue ou une date de livraison ne définit pas un quota.
    loan_context = re.search(
        r"\b(prets?|emprunt\w*|quota|limite\w*|duree|maximum|max)\b", normalized
    )
    single_answer = re.fullmatch(r"\d+ (livre|ouvrage|jour)s?", normalized)
    if (
        not loan_context
        and not single_answer
        and not {"limit", "days"} <= changes.keys()
    ):
        changes.pop("limit", None)
        changes.pop("days", None)
    return changes


def _loan(state: State) -> str:
    count, days = state["limit"], state["days"]
    books = "livre" if count == "1" else "livres"
    unit = "jour" if days == "1" else "jours"
    return f"Chaque lecteur peut emprunter au maximum {count} {books} pendant {days} {unit}."


def _summary(state: State, questions: list[str], context: str) -> Need:
    need = Need(
        problem=state.get("goal", ""),
        questions=questions,
        facts=["Application de gestion de bibliothèque universitaire."],
    )
    if context:
        need.facts.append(context)
    if "roles" in state:
        need.actors = ["Étudiant", STAFF]
        if state["roles"] == ROLES[1]:
            need.actors.append("Enseignant")
        if "permission" in state:
            need.rules.append(ACCESS)
        need.objectives.append(LOANS)
        need.assumptions.append("Chaque lecteur possède un matricule unique.")
    if "catalog" in state:
        need.objectives.append(CATALOG)
        need.facts.append(f"Catalogue à suivre — {state['catalog']}.")
        detail = " et une seule catégorie" if state["catalog"] == CATALOGS[0] else ""
        need.assumptions.append(
            f"Chaque livre a un seul auteur{detail}. Chaque exemplaire a un code unique."
        )
    if "limit" in state and "days" in state:
        need.rules.append(_loan(state))
    if "late" in state:
        if state["late"] == ALERTS[0]:
            need.objectives.append(OVERDUE)
            need.rules.append(LATE_RULE)
        else:
            need.rules.append(NO_ALERT)
    return need


def validate_demo(project: Project) -> None:
    """Contrôler également les données du scénario présentes dans une sauvegarde."""
    state = project.demo_state
    choices = {
        "scenario": ["bibliotheque"],
        "goal": [*GOALS, project.problem],
        "catalog": CATALOGS,
        "roles": ROLES,
        "permission": [ACCESS],
        "late": ALERTS,
    }
    if state.get("scenario") != "bibliotheque" or (
        "permission" in state and "roles" not in state
    ):
        raise ValueError("Scénario inconnu.")
    for key, value in state.items():
        if key in ("days", "limit"):
            if not re.fullmatch("[1-9][0-9]{0,3}", value):
                raise ValueError("Règle de prêt invalide.")
        elif not value or value not in choices.get(key, []):
            raise ValueError("Option de scénario inconnue.")
    pending = _questions(state)
    expected = _summary(state, [q for q, _ in pending], project.context)
    expected = analyser_besoin(project.description, project.messages, expected)
    expected.confirmed = project.need.confirmed
    if expected != project.need:
        raise ValueError("Le scénario et le résumé divergent.")
    project.suggestions = pending[0][1].copy() if pending else []


def _features(need: Need, state: State) -> list[Feature]:
    operations = [
        Feature(
            id="F01",
            actor=STAFF,
            name="Gérer le catalogue",
            objectives=[CATALOG],
            priority="Haute",
            description=state["catalog"] + ".",
            rules=[ACCESS],
        ),
        Feature(
            id="F02",
            actor=STAFF,
            name="Enregistrer un emprunt",
            objectives=[LOANS],
            priority="Haute",
            description="Associer un lecteur à un exemplaire disponible, dater le prêt et calculer son échéance.",
            rules=[ACCESS, _loan(state)],
        ),
        Feature(
            id="F03",
            actor=STAFF,
            name="Enregistrer un retour",
            objectives=[LOANS],
            priority="Haute",
            description="Renseigner la date du retour pour rendre l’exemplaire à nouveau disponible.",
            rules=[ACCESS, NO_ALERT] if state["late"] == ALERTS[1] else [ACCESS],
        ),
    ]
    for actor in need.actors:
        if actor != STAFF:
            operations.append(
                Feature(
                    id="F04" if actor == "Étudiant" else "F05",
                    actor=actor,
                    priority="Haute",
                    name=f"Consulter le catalogue et ses prêts ({actor.lower()})",
                    objectives=[LOANS],
                    description="Repérer les exemplaires disponibles et consulter ses propres dates de retour.",
                    rules=[ACCESS],
                )
            )
    if state["late"] == ALERTS[0]:
        operations.append(
            Feature(
                id="F06",
                actor=STAFF,
                name="Lister les retards",
                objectives=[OVERDUE],
                priority="Moyenne",
                description="Filtrer les emprunts ouverts dont l’échéance est passée.",
                rules=[LATE_RULE],
            )
        )
    return operations


def _database(state: State, features: list[Feature]) -> Database:
    def table(name: str, purpose: str, ids: list[str], *fields: Column) -> Table:
        pk = Column(name="id", type="INTEGER", primary_key=True)
        return Table(
            name=name, description=purpose, feature_ids=ids, columns=[pk, *fields]
        )

    def field(name: str, *, unique: bool = False, nullable: bool = False) -> Column:
        return Column(name=name, type="TEXT", unique=unique, nullable=nullable)

    def link(name: str, target: str) -> Column:
        return Column(name=name, type="INTEGER", references=f"{target}.id")

    ids = [f.id for f in features]
    catalog = [f for f in ids if f in ("F01", "F04", "F05")]
    loans = [f for f in ids if f != "F01"]
    readers = [field("matricule", unique=True), field("nom")]
    if state["roles"] == ROLES[1]:
        readers.append(field("type_lecteur"))
    tables = [
        table("lecteurs", "Personnes qui empruntent des exemplaires.", loans, *readers),
        table("auteurs", "Auteurs des livres du catalogue.", catalog, field("nom")),
    ]
    books = [field("titre"), link("auteur_id", "auteurs")]
    if state["catalog"] == CATALOGS[0]:
        tables.append(
            table(
                "categories",
                "Classement des livres.",
                catalog,
                field("libelle", unique=True),
            )
        )
        books.append(link("categorie_id", "categories"))
    tables.extend(
        [
            table("livres", "Une notice par livre.", catalog, *books),
            table(
                "exemplaires",
                "Copies physiques identifiées par leur code.",
                ids,
                field("code", unique=True),
                link("livre_id", "livres"),
            ),
            table(
                "emprunts",
                "Dates au format AAAA-MM-JJ. Un retour absent indique un prêt en cours.",
                loans,
                link("lecteur_id", "lecteurs"),
                link("exemplaire_id", "exemplaires"),
                field("date_emprunt"),
                field("date_retour_prevue"),
                field("date_retour", nullable=True),
            ),
        ]
    )
    return Database(tables=tables)


def _generate(project: Project) -> str:
    state, need = project.demo_state, project.need
    if _questions(state) or not need.ready or not need.confirmed:
        raise ValueError("Complétez puis confirmez le besoin avant la génération.")
    project.requirements = generer_cahier_charges(need)
    project.features = generer_fonctionnalites(need, _features(need, state))
    project.database = creer_schema_bd(
        need, project.features, _database(state, project.features)
    )
    project.sql = generer_sql(project.database)
    project.report = verifier_resultats(project)
    project.stale = False
    project.trace.extend(
        [
            "generer_cahier_charges",
            "generer_fonctionnalites",
            "creer_schema_bd",
            "generer_sql",
            "verifier_resultats",
        ]
    )
    project.suggestions = []
    if project.report.errors:
        return "Des incohérences restent à corriger. Consultez les résultats de vérification."
    return (
        "**Vos cinq livrables sont prêts pour relecture.**\n\n"
        f"Le modèle contient **{len(project.database.tables)} tables** pour les "
        f"**{len(project.features)} fonctionnalités** du projet. Le script SQL crée ces tables.\n\n"
        "**À vérifier dans l’application**\n\n"
        "- Les permissions des lecteurs et des bibliothécaires.\n"
        "- Le contrôle du quota et des dates de retour.\n\n"
        "Pour modifier la règle de prêt, écrivez par exemple « 5 livres pendant 21 jours »."
    )


def respond(project: Project, *, confirm: bool = False) -> str:
    """Faire avancer une conversation locale, sans appel réseau ni exécution SQL."""
    if confirm:
        return _generate(project)
    message = project.messages[-1].content if project.messages else project.description
    state = project.demo_state.copy()
    start = not state
    if start:
        if "bibliotheque" not in _normalize(message):
            return "La démonstration locale se limite au scénario de bibliothèque universitaire."
        state["scenario"] = "bibliotheque"
        if project.problem.strip():
            state["goal"] = project.problem.strip()
    state.update(_changes(message, state))
    pending = _questions(state)
    if state == project.demo_state:
        if pending:
            return (
                "Pour cette démonstration locale de bibliothèque, choisissez une réponse proposée "
                f"ou indiquez une limite précise, par exemple « 3 livres pendant 14 jours ».\n\n{pending[0][0]}"
            )
        return (
            "Cette démonstration guidée traite uniquement la bibliothèque. "
            "Je n’ai rien modifié. Pour réviser la règle de prêt, indiquez par exemple « 5 livres pendant 21 jours »."
        )
    proposed = _summary(state, [q for q, _ in pending], project.context)
    project.revise(analyser_besoin(project.description, project.messages, proposed))
    project.demo_state = state
    project.trace.append("analyser_besoin")
    project.suggestions = pending[0][1].copy() if pending else []
    if pending:
        intro = (
            "Dans cette démo sans IA connectée, nous allons définir le fonctionnement "
            "de votre bibliothèque en cinq étapes.\n\n"
            if start
            else ""
        )
        question, choices = pending[0]
        if choices == ROLES:
            return intro + (
                "Voici une répartition possible des droits.\n\n"
                "- **Lecteurs** — consulter le catalogue et leurs propres emprunts.\n"
                "- **Bibliothécaires** — gérer les livres, les prêts et les retours.\n\n"
                "**À quels utilisateurs applique-t-on ces droits ?**"
            )
        return intro + f"**{question}**"
    return (
        "Vous souhaitez gérer une bibliothèque universitaire. "
        f"{ACCESS} {_loan(state)}\n\n"
        "Relisez le besoin et les hypothèses. Confirmez pour obtenir les cinq livrables ou précisez une correction."
    )
