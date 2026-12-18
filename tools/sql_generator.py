"""Production de DDL SQLite 3 sans accès à un moteur de base de données."""

from models.database_schema import Column, Database
from tools.database import ordered_tables


def _column_sql(column: Column) -> str:
    tokens = [f'"{column.name}"', column.type]
    if column.primary_key:
        tokens.append("PRIMARY KEY")
    if not column.nullable:
        tokens.append("NOT NULL")
    if column.unique:
        tokens.append("UNIQUE")
    if column.references:
        table, field = column.references.split(".")
        tokens.append(f'REFERENCES "{table}" ("{field}")')
    return " ".join(tokens)


def generer_sql(database: Database) -> str:
    """Utiliser uniquement les champs autorisés, jamais les textes libres du modèle."""
    statements = ["-- DEVX · SQLite 3\nPRAGMA foreign_keys = ON;"]
    for table in ordered_tables(database):
        columns = ",\n  ".join(_column_sql(column) for column in table.columns)
        statements.append(f'CREATE TABLE "{table.name}" (\n  {columns}\n);')
    return "\n\n".join(statements) + "\n"
