"""Livrables portables sans conversation ni métadonnées de compte."""

import re
from html import escape
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from models.project import Project
from tools.model_diagrams import model_dot
from tools.validator import verifier_resultats

FIELDS = {
    "problem": "Problème à résoudre",
    "objectives": "Objectifs",
    "actors": "Acteurs",
    "facts": "Informations fournies",
    "rules": "Règles de gestion",
    "constraints": "Contraintes",
    "non_functional": "Exigences non fonctionnelles",
    "assumptions": "Hypothèses à vérifier",
    "questions": "Questions ouvertes",
    "contradictions": "Contradictions",
}
DOCUMENTS = {
    "summary": ("01-analyse.md", "Analyse du besoin"),
    "requirements": ("02-cahier-des-charges.md", "Cahier des charges"),
    "features": ("03-fonctionnalites.md", "Fonctionnalités"),
}


def _text(value: str) -> str:
    plain = escape(" ".join(value.split()), quote=False)
    return re.sub(r"([\\*_\x60\[\]#!|~])", r"\\\1", plain)


def markdown(p: Project, page: str) -> str:
    sections = {}
    if page == "summary":
        sections["Idée initiale"] = [p.description]
        if p.context:
            sections["Contexte"] = [p.context]
        if p.need.entities:
            sections["Données et relations"] = [e.label() for e in p.need.entities]
        for field, title in FIELDS.items():
            value = getattr(p.need, field)
            if value:
                sections[title] = [value] if isinstance(value, str) else value
    elif page == "requirements":
        sections = p.requirements
    elif page == "features":
        for f in p.features:
            sections[f"{f.id} · {f.name}"] = [
                f.description,
                f"Acteur · {f.actor}",
                f"Priorité · {f.priority}",
                *(f"Objectif · {o}" for o in f.objectives),
                *f.rules,
            ]
    lines = [f"# {DOCUMENTS[page][1]}", f"{_text(p.name)} · {p.statuses[page]}"]
    for heading, items in sections.items():
        lines.extend(
            [
                f"## {_text(heading)}",
                "\n".join(f"- {_text(x)}" for x in items) or "À préciser.",
            ]
        )
    return "\n\n".join(lines) + "\n"


def bundle(p: Project) -> bytes:
    report = verifier_resultats(p)
    if (
        not p.database
        or p.stale
        or p.progress != 100
        or report.errors
        or report.missing
    ):
        raise ValueError("Vérifiez les cinq livrables avant d’exporter le dossier.")
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        for key, (filename, _) in DOCUMENTS.items():
            archive.writestr(filename, markdown(p, key))
        archive.writestr("04-modele.json", p.database.model_dump_json(indent=2))
        archive.writestr("04-mcd.dot", model_dot(p.database, conceptual=True))
        archive.writestr("04-schema.dot", model_dot(p.database, conceptual=False))
        archive.writestr("05-schema.sql", p.sql)
    return stream.getvalue()
