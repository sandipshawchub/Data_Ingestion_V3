"""
Column mapper — fuzzy-matches file column names to schema column names.
FK columns are blocked from user mapping.
"""
from rapidfuzz import fuzz, process

from backend.app.routers.schema_meta import TABLE_COLUMNS, FK_COLUMNS

# Flat list of all mappable schema columns
ALL_MAPPABLE: list[str] = []
for cols in TABLE_COLUMNS.values():
    for col in cols:
        if col not in FK_COLUMNS and col not in ALL_MAPPABLE:
            ALL_MAPPABLE.append(col)

# Reverse map: schema_column → table_name
COLUMN_TO_TABLE: dict[str, str] = {}
for _table, _cols in TABLE_COLUMNS.items():
    for _col in _cols:
        if _col not in COLUMN_TO_TABLE:
            COLUMN_TO_TABLE[_col] = _table


def suggest_mappings(file_columns: list[str], threshold: int = 65) -> dict[str, str | None]:
    """
    For each file column, suggest the best-matching schema column.
    Returns {file_col: schema_col | None}
    """
    suggestions: dict[str, str | None] = {}
    for fc in file_columns:
        fc_norm = fc.strip().lower().replace(" ", "_")
        match = process.extractOne(
            fc_norm,
            ALL_MAPPABLE,
            scorer=fuzz.ratio,
            score_cutoff=threshold,
        )
        suggestions[fc] = match[0] if match else None
    return suggestions


def apply_mappings(
    rows: list[dict],
    column_mappings: list,   # list of ColumnMapping (file_column, schema_column)
) -> tuple[list[dict], list[str], list[str]]:
    """
    Apply confirmed column mappings to all rows.
    Returns (mapped_rows, unmapped_file_columns, fk_warning_columns).
    - unmapped_file_columns: file columns with no schema mapping
    - fk_warning_columns: file columns the user tried to map to a FK field
    """
    mapping_dict: dict[str, str | None] = {}
    fk_warnings: list[str] = []

    for cm in column_mappings:
        if cm.schema_column in FK_COLUMNS:
            fk_warnings.append(
                f"Column '{cm.file_column}' mapped to FK field '{cm.schema_column}' — "
                "FK columns are resolved automatically and this mapping will be ignored."
            )
            mapping_dict[cm.file_column] = None
        else:
            mapping_dict[cm.file_column] = cm.schema_column

    unmapped = [fc for fc, sc in mapping_dict.items() if sc is None]

    mapped_rows = []
    for row in rows:
        new_row: dict = {}
        for file_col, val in row.items():
            schema_col = mapping_dict.get(file_col)
            if schema_col:
                new_row[schema_col] = val
            # else: silently drop unmapped columns
        mapped_rows.append(new_row)

    return mapped_rows, unmapped, fk_warnings
