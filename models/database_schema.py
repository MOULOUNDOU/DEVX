"""Schéma relationnel de DEVX, commun au modèle IA, à l'interface et au SQL."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

_NAME = r"[A-Za-z][A-Za-z0-9_]{0,62}"
Identifier = Annotated[str, Field(pattern=rf"^{_NAME}$")]
Reference = Annotated[str, Field(pattern=rf"^{_NAME}\.{_NAME}$")]
FeatureId = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,30}$")]
SQLType = Literal["INTEGER", "REAL", "TEXT", "BLOB", "NUMERIC"]


class _SchemaModel(BaseModel):
    # Recontrôler aussi les instances déjà construites et modifiées dans un éditeur.
    model_config = ConfigDict(
        extra="forbid", strict=True, revalidate_instances="always"
    )


class Column(_SchemaModel):
    name: Identifier
    type: SQLType
    primary_key: bool = False
    nullable: bool = False
    unique: bool = False
    references: Reference | None = Field(
        default=None, description="Clé cible au format table.colonne, sinon null."
    )


class Table(_SchemaModel):
    name: Identifier
    columns: list[Column] = Field(min_length=1, max_length=64)
    feature_ids: list[FeatureId] = Field(
        min_length=1,
        max_length=100,
        description="Identifiants des fonctionnalités couvertes.",
    )
    description: str = Field(default="", max_length=1000)


class Database(_SchemaModel):
    tables: list[Table] = Field(min_length=1, max_length=32)
