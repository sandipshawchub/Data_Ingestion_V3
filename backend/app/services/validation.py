"""
Validation pipeline — mandatory field checks, FK resolution, intra-batch dedup.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from backend.app.services.coercion import coerce_value
from backend.app.config.column_type_profiles import COLUMN_PROFILES

# Logically mandatory columns per table (beyond DB NOT NULL)
MANDATORY: dict[str, list[str]] = {
    "holding_companies": ["holding_company_name"],
    "customers": ["customer_name"],
    "orgs": ["org_name"],
    "projects": ["project_name"],
    "sites": ["facility_name"],
    "site_locations": ["location_key"],
    "taxonomy_towers": ["tower_name"],
    "taxonomy_categories": ["category_name"],
    "taxonomy_sub_categories": ["sub_category_name"],
    "name_mappings": ["raw_asset_text"],
    "product_models": ["model_key"],
    "assets": [],  # project_id resolved separately; legacy_row_id OR serial_number checked below
}


def check_mandatory(table: str, row: dict, row_num: int) -> list[str]:
    """Returns list of error strings for missing mandatory fields."""
    errors = []
    for col in MANDATORY.get(table, []):
        val = row.get(col)
        if val is None or str(val).strip() == "":
            errors.append(f"Row {row_num}: mandatory column '{col}' is missing or empty")
    return errors


def check_asset_upsert_key(row: dict, row_num: int) -> list[str]:
    """Assets need legacy_row_id OR serial_number."""
    legacy = row.get("legacy_row_id")
    serial = row.get("serial_number")
    if (not legacy or str(legacy).strip() == "") and (not serial or str(serial).strip() == ""):
        return [
            f"Row {row_num}: asset row has no upsert key — "
            "legacy_row_id and serial_number are both empty"
        ]
    return []


def detect_intra_batch_duplicates(
    rows: list[dict],
    project_id: int,
) -> tuple[list[dict], list[str]]:
    """
    Remove intra-batch duplicate asset rows.
    Returns (deduplicated_rows, error_messages).
    """
    seen: dict[tuple, int] = {}  # key → first row_num
    deduped = []
    errors = []

    for i, row in enumerate(rows, start=1):
        legacy = row.get("legacy_row_id", "")
        serial = row.get("serial_number", "")

        if legacy and str(legacy).strip():
            key = ("legacy", project_id, str(legacy).strip())
        elif serial and str(serial).strip():
            key = ("serial", str(serial).strip())
        else:
            deduped.append(row)
            continue

        if key in seen:
            errors.append(
                f"Row {i}: duplicate upsert key — same as row {seen[key]} "
                f"(legacy_row_id='{legacy}', serial_number='{serial}')"
            )
        else:
            seen[key] = i
            deduped.append(row)

    return deduped, errors


def coerce_row(row: dict, row_num: int) -> tuple[dict, list[str], list[str]]:
    """
    Apply coercion to every cell in a row.
    Returns (coerced_row, errors, warnings).
    """
    coerced = {}
    all_errors: list[str] = []
    all_warnings: list[str] = []

    for col, val in row.items():
        c_val, errs, warns = coerce_value(col, val, row_num)
        coerced[col] = c_val
        all_errors.extend(errs)
        all_warnings.extend(warns)

    return coerced, all_errors, all_warnings


async def check_fk_exists(
    table: str,
    pk_col: str,
    pk_val,
    session: AsyncSession,
) -> bool:
    """Check if a FK value exists in the DB."""
    if pk_val is None:
        return False
    result = await session.execute(
        text(f"SELECT 1 FROM {table} WHERE {pk_col} = :val LIMIT 1"),
        {"val": pk_val},
    )
    return result.first() is not None
