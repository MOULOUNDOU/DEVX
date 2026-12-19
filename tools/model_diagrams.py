"""Vues Graphviz du schéma validé. Aucune dépendance au moteur SQL ni au réseau."""

from models.database_schema import Database, Table
from tools.database import Association, associations, conceptual_label, ordered_tables


def _entity(table: Table, conceptual: bool) -> str:
    """Seuls les identifiants et types validés alimentent les libellés DOT."""
    color = "#154D8E" if conceptual else "#163758"
    columns = 2 if conceptual else 3
    title = conceptual_label(table.name) if conceptual else table.name
    if conceptual:
        title = title[:1].upper() + title[1:]
    rows = [
        (
            f'<TR><TD COLSPAN="{columns}" BGCOLOR="{color}" CELLPADDING="9">'
            f'<FONT COLOR="white" POINT-SIZE="15"><B>{title}</B></FONT></TD></TR>'
        )
    ]
    for col in table.columns:
        if conceptual and col.references and not col.primary_key:
            continue
        name = conceptual_label(col.name) if conceptual else col.name
        if conceptual:
            marker = "ID" if col.primary_key else "·"
            if col.primary_key:
                name = f"<U>{name}</U>"
        else:
            marker = " ".join(
                k
                for k, enabled in (
                    ("PK", col.primary_key),
                    ("FK", col.references),
                    ("UK", col.unique),
                )
                if enabled
            )
        ink = "#116655" if col.references and not conceptual else "#175BAC"
        dtype = (
            ""
            if conceptual
            else (
                f'<TD PORT="ref_{col.name}" ALIGN="RIGHT"><FONT COLOR="#546984" POINT-SIZE="12">{col.type}</FONT></TD>'
            )
        )
        # Graphviz rejette toute la table si une balise de texte reste vide.
        key = (
            f'<FONT COLOR="{ink}" POINT-SIZE="11"><B>{marker}</B></FONT>'
            if marker
            else ""
        )
        rows.append(
            f'<TR><TD PORT="key_{col.name}" WIDTH="32">{key}</TD>'
            f'<TD ALIGN="LEFT" WIDTH="116">{name}</TD>{dtype}</TR>'
        )
    return (
        f't_{table.name} [label=<<TABLE BORDER="1" COLOR="#AFC6DF" BGCOLOR="white" '
        'CELLBORDER="0" CELLSPACING="0" CELLPADDING="5">'
        + "".join(rows)
        + "</TABLE>>];"
    )


def _association(link: Association, index: int, reverse: bool) -> list[str]:
    left, right = link.source, link.target
    first, second = link.source_card, link.target_card
    if reverse:
        left, right, first, second = right, left, second, first
    return [
        (
            f'a{index} [shape=box style="rounded,filled" margin="0.16,0.10" '
            f'fillcolor="#E0F6F0" color="#47A994" fontcolor="#085F53" '
            f'penwidth=1.3 label="{link.role}"];'
        ),
        f't_{left} -> a{index} [label="{first}"];',
        f'a{index} -> t_{right} [label="{second}"];',
    ]


def model_dot(database: Database, *, conceptual: bool, focus: str | None = None) -> str:
    """MCD ou schéma physique, éventuellement limité au voisinage d'une table."""
    tables = ordered_tables(database)
    links = associations(database)
    if focus:
        links = [link for link in links if focus in (link.source, link.target)]
        names = {
            focus,
            *(link.source for link in links),
            *(link.target for link in links),
        }
        tables = [t for t in tables if t.name in names]
    lines = [
        "digraph DEVX {",
        (
            'graph [rankdir=LR bgcolor="transparent" pad=0.24 nodesep=0.35 ranksep=0.45 '
            'fontname="Arial" outputorder=edgesfirst];'
        ),
        'node [shape=plain fontname="Arial" fontcolor="#183553" fontsize=14];',
        'edge [fontname="Arial" fontsize=13 fontcolor="#244F80" color="#7091B5" '
        "penwidth=1.5 arrowsize=0.7" + (" dir=none" if conceptual else "") + "];",
    ]
    lines.extend(_entity(t, conceptual) for t in tables)
    # Alterner les niveaux sur le MCD pour éviter de longues chaînes horizontales.
    levels: dict[str, int] = {}
    for table in tables:
        levels[table.name] = max(
            (levels[link.target] + 1 for link in links if link.source == table.name),
            default=0,
        )
    for i, link in enumerate(links):
        if conceptual:
            lines.extend(_association(link, i, levels[link.source] % 2 == 1))
        else:
            lines.append(
                f"t_{link.target}:ref_{link.target_field}:e -> t_{link.source}:key_{link.field}:w "
                "[dir=back arrowtail=vee];"
            )
    lines.append("}")
    return "\n".join(lines)
