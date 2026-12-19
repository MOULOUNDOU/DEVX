"""État métier partagé, sans dépendance envers l'interface ou un fournisseur."""

from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from models.database_schema import Database, Identifier


def now() -> datetime:
    return datetime.now(UTC)


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


Text = Annotated[str, StringConstraints(min_length=1, max_length=2000)]
Items = Annotated[list[Text], Field(max_length=100)]


class Message(Record):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=32000)
    created_at: datetime = Field(default_factory=now)


class Entity(Record):
    """Table proposée dans le résumé avant la génération."""

    name: Identifier
    fields: list[Identifier] = Field(min_length=1, max_length=64)
    parents: list[Identifier] = Field(max_length=63)

    def label(self) -> str:
        links = " → " + ", ".join(self.parents) if self.parents else ""
        return f"{self.name} ({', '.join(self.fields)}){links}"


class Need(Record):
    entities: list[Entity] = Field(default_factory=list, max_length=32)
    problem: str = Field(default="", max_length=3000)
    objectives: Items = []
    actors: Items = []
    rules: Items = []
    constraints: Items = []
    non_functional: Items = []
    facts: Items = []
    assumptions: Items = []
    questions: Items = []
    contradictions: Items = []
    confirmed: bool = False

    @property
    def ready(self) -> bool:
        return bool(
            self.problem
            and self.actors
            and self.objectives
            and not self.questions
            and not self.contradictions
        )


Priority = Literal["Haute", "Moyenne", "Basse"]


class Feature(Record):
    id: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,30}$")
    name: str = Field(min_length=1, max_length=180)
    description: Text
    actor: Text
    priority: Priority
    rules: Items = []
    objectives: Items = []
    validated: bool = False


class Report(Record):
    errors: list[str] = []
    warnings: list[str] = []
    missing: list[str] = []
    contradictions: list[str] = []
    assumptions: list[str] = []
    suggestions: list[str] = []


class LocalPlan(Record):
    """Point de départ modifiable d'une conception sans modèle distant."""

    table: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,62}$")
    fields: list[Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,62}$")]] = (
        Field(min_length=1, max_length=63)
    )


LocalStep = Literal["", "problem", "actors", "objectives", "rules", "table"]


class Project(Record):
    id: str = Field(default_factory=lambda: uuid4().hex, pattern="^[a-f0-9]{32}$")
    name: str = Field(min_length=1, max_length=90)
    description: str = Field(min_length=1, max_length=6000)
    problem: str = Field(default="", max_length=2000)
    context: str = Field(default="", max_length=2000)
    demo: bool = False
    local_plan: LocalPlan | None = None
    local_step: LocalStep = ""
    demo_state: dict[str, str] = {}
    messages: list[Message] = []
    need: Need = Field(default_factory=Need)
    requirements: dict[str, list[str]] = {}
    features: list[Feature] = []
    database: Database | None = None
    sql: Annotated[str, StringConstraints(strip_whitespace=False)] = ""
    report: Report = Field(default_factory=Report)
    trace: list[str] = []
    suggestions: list[
        Annotated[str, StringConstraints(min_length=1, max_length=300)]
    ] = Field(default_factory=list, max_length=8)
    stale: bool = False
    reviewed: list[str] = []
    pending: Literal["", "respond", "confirm"] = ""
    failure: str = ""
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)

    def revise(self, need: Need) -> None:
        """Ne jamais présenter un ancien livrable comme résultat d'un besoin modifié."""
        if self.need.model_dump(exclude={"confirmed"}) == need.model_dump(
            exclude={"confirmed"}
        ):
            return
        self.stale = bool(
            self.stale
            or self.requirements
            or self.features
            or self.database
            or self.sql
        )
        self.need = need.model_copy(update={"confirmed": False})
        self.requirements, self.features, self.database, self.sql = {}, [], None, ""
        self.reviewed, self.report = [], Report()

    @property
    def statuses(self) -> dict[str, str]:
        if self.need.confirmed:
            summary = "Validé"
        elif self.need.contradictions or self.failure and self.pending == "respond":
            summary = "À corriger"
        elif self.need.ready:
            summary = "À confirmer"
        else:
            summary = "En cours" if self.messages else "À commencer"
        result = {"summary": summary}
        for key, item in (
            ("requirements", self.requirements),
            ("features", self.features),
            ("data_model", self.database),
            ("sql", self.sql),
        ):
            if item:
                state = "Validé" if key in self.reviewed else "Généré"
                if self.report.errors or (self.stale and key in ("data_model", "sql")):
                    state = "À corriger"
            elif self.stale or self.failure and self.pending == "confirm":
                state = "À corriger"
            else:
                state = "En cours" if self.pending == "confirm" else "À commencer"
            result[key] = state
        return result

    @property
    def progress(self) -> int:
        return sum(s in ("Généré", "Validé") for s in self.statuses.values()) * 20

    @property
    def status(self) -> str:
        if self.failure or "À corriger" in self.statuses.values():
            return "À corriger"
        if self.progress == 100:
            return "Validé" if len(self.reviewed) == 4 else "Généré"
        return (
            "À confirmer" if self.need.ready and not self.need.confirmed else "En cours"
        )
