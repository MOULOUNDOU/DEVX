"""Contrôle entre livrables, sans ouvrir de connexion SQL."""

from agent.coverage import check_tables
from models.project import Project, Report
from tools.database import validate_database
from tools.features import generer_fonctionnalites
from tools.requirements import generer_cahier_charges
from tools.sql_generator import generer_sql


def verifier_resultats(project: Project) -> Report:
    n = project.need
    result = Report(
        missing=n.questions, contradictions=n.contradictions, assumptions=n.assumptions
    )
    if not n.ready or not n.confirmed:
        result.missing.append("Besoin à clarifier et à confirmer.")
    else:
        if project.requirements and project.requirements != generer_cahier_charges(n):
            result.contradictions.append(
                "Le cahier des charges diffère du besoin confirmé."
            )
        if project.features:
            try:
                generer_fonctionnalites(n, project.features)
            except ValueError as exc:
                result.contradictions.append(str(exc))
            used = {r for f in project.features for r in f.rules}
            if set(n.rules) - used:
                result.warnings.append(
                    "Certaines règles sont sans fonctionnalité associée. Vérifiez leur couverture."
                )
    for label, value in (
        ("Cahier des charges", project.requirements),
        ("Fonctionnalités", project.features),
        ("Modèle de données", project.database),
        ("Script SQL", project.sql),
    ):
        if not value:
            result.missing.append(label)
    if project.database:
        result.errors.extend(validate_database(project.database, project.features))
        if n.entities and not result.errors:
            try:
                check_tables(n, project.database)
            except ValueError as exc:
                result.contradictions.append(str(exc))
        if (
            not result.errors
            and project.sql
            and project.sql != generer_sql(project.database)
        ):
            result.errors.append("Le script SQL ne correspond pas au modèle validé.")
        if not result.errors:
            result.warnings.append(
                "Contrôlez les permissions et les règles métier dans la future application. Le DDL décrit la structure des données."
            )
    elif project.sql:
        result.errors.append("Script sans modèle de données.")
    if result.contradictions:
        result.errors.extend(result.contradictions)
        result.suggestions.append(
            "Corrigez le besoin puis confirmez la nouvelle version."
        )
    if result.errors:
        result.suggestions.append(
            "Vérifiez les identifiants, les rôles, les clés et les relations avant de régénérer."
        )
    if n.assumptions:
        result.suggestions.append(
            "Confirmez ou écartez chaque hypothèse avant développement."
        )
    return result
