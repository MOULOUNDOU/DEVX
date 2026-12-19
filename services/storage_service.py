"""Sauvegardes portables par projet. Aucun fichier serveur partagé entre visiteurs."""

from uuid import uuid4

from agent.coverage import check_plan
from models.project import Project, now
from tools.validator import verifier_resultats


def export_project(project: Project) -> bytes:
    return project.model_dump_json(indent=2).encode("utf-8")


def restore_project(data: bytes) -> Project:
    if len(data) > 5_000_000:
        raise ValueError("La sauvegarde dépasse 5 Mo.")
    try:
        project = Project.model_validate_json(data)
        if project.need.entities:
            check_plan(project.need)
        if project.local_step and (
            project.demo
            or project.local_plan
            or project.need.confirmed
            or project.need.ready
        ):
            raise ValueError
        if project.local_plan:
            names = {field.casefold() for field in project.local_plan.fields}
            if (
                project.demo
                or "id" in names
                or len(names) != len(project.local_plan.fields)
                or project.local_plan.table.casefold().startswith("sqlite_")
                or not project.need.ready
            ):
                raise ValueError
        if project.demo:
            from agent.demo import validate_demo

            validate_demo(project)
        if any(
            t.tzinfo is None
            for t in (
                project.created_at,
                project.updated_at,
                *(m.created_at for m in project.messages),
            )
        ):
            raise ValueError
        if project.need.confirmed and not (
            project.need.ready
            and project.requirements
            and project.features
            and project.database
        ):
            raise ValueError
        if not project.need.confirmed and (
            project.features or project.requirements or project.database or project.sql
        ):
            raise ValueError
        if (
            project.database
            and not project.features
            or (project.sql and not project.database)
        ):
            raise ValueError
        if project.database:
            project.stale = not project.sql
        project.report = verifier_resultats(project)
        if (project.need.confirmed and project.report.errors) or (
            project.sql and project.report.missing
        ):
            raise ValueError
        # Aucun appel réseau déclenché par le contenu d'une sauvegarde.
        project.failure = project.pending = ""
        project.trace = []
        project.id = uuid4().hex
        project.updated_at = now()
        project.reviewed = []
        for f in project.features:
            f.validated = False
        return project
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        raise ValueError(
            "Sauvegarde DEVX non valide ou livrables incohérents."
        ) from exc
