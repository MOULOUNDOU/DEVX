"""Projets locaux avec protection contre les modifications concurrentes."""

import sqlite3

from models.project import Project
from services.account_service import Account, ConflictError, connection


def load_projects(
    account: Account,
) -> tuple[dict[str, Project], dict[str, int], set[str]]:
    projects, revisions, seen = {}, {}, set()
    if account.id:
        with connection() as db:
            for row in db.execute(
                "SELECT * FROM projects WHERE owner=?", (account.id,)
            ):
                project = Project.model_validate_json(row["body"])
                # Une reconnexion ne doit jamais relancer une demande distante.
                # Les anciennes versions enregistraient les diagnostics du fournisseur.
                if project.pending and not (project.demo or project.local_plan):
                    project.failure = "Votre dernière demande n’a pas abouti. Votre projet est conservé."
                elif project.pending and not project.failure:
                    project.failure = (
                        "La demande a été interrompue. Relancez-la pour continuer."
                    )
                projects[project.id] = project
                revisions[project.id] = row["revision"]
                if row["seen"]:
                    seen.add(project.id)
    return projects, revisions, seen


def store_project(account: Account, project: Project, revision: int) -> int:
    if not account.id:
        return revision + 1
    data = (project.model_dump_json(), account.id, project.id)
    with connection() as db:
        if not revision:
            try:
                db.execute(
                    "INSERT INTO projects (body, owner, id) VALUES (?, ?, ?)", data
                )
            except sqlite3.IntegrityError as exc:
                raise ConflictError from exc
        else:
            result = db.execute(
                """UPDATE projects SET body=?, revision=revision+1, seen=0
                                  WHERE owner=? AND id=? AND revision=?""",
                (*data, revision),
            )
            if not result.rowcount:
                raise ConflictError
    return revision + 1


def delete_project(account: Account, pid: str, revision: int) -> None:
    if not account.id:
        return
    with connection() as db:
        result = db.execute(
            "DELETE FROM projects WHERE owner=? AND id=? AND revision=?",
            (account.id, pid, revision),
        )
        if not result.rowcount:
            raise ConflictError


def mark_seen(account: Account, revisions: dict[str, int]) -> None:
    if account.id:
        with connection() as db:
            db.executemany(
                "UPDATE projects SET seen=1 WHERE owner=? AND id=? AND revision=?",
                [(account.id, pid, rev) for pid, rev in revisions.items()],
            )
