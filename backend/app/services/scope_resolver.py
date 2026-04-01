"""
Scope resolver — resolves holding_company → customer → org → project
from uploaded data (Mode B) or uses pre-selected IDs (Mode A).
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from backend.app.models.governance import HoldingCompany, Customer, Org, Project
from backend.app.schemas.upload import ScopeSelection


async def _ilike(session: AsyncSession, model, col_attr, name: str):
    """Case-insensitive name lookup, returns first match or None."""
    result = await session.execute(
        select(model).where(func.lower(col_attr) == name.strip().lower())
    )
    return result.scalars().first()


async def resolve_scope_mode_a(scope: ScopeSelection) -> dict | None:
    """
    Mode A — all four IDs already provided by the user.
    Returns resolved dict or None if project_id is missing.
    """
    if scope.project_id:
        return {
            "holding_company_id": scope.holding_company_id,
            "customer_id": scope.customer_id,
            "org_id": scope.org_id,
            "project_id": scope.project_id,
        }
    return None


async def resolve_scope_from_row(
    row: dict,
    session: AsyncSession,
) -> tuple[dict | None, str | None]:
    """
    Mode B — resolve hierarchy from name columns in a single row.
    Returns (resolved_dict, error_message).
    resolved_dict keys: project_id, org_id, customer_id, holding_company_id
    """
    project_name = row.get("project_name")
    org_name = row.get("org_name")
    customer_name = row.get("customer_name")
    hc_name = row.get("holding_company_name")

    # Step 1: project_name present
    if project_name:
        project = await _ilike(session, Project, Project.project_name, project_name)
        if project:
            return {
                "project_id": project.project_id,
                "org_id": project.org_id,
                "customer_id": project.customer_id,
                "holding_company_id": None,
            }, None
        return None, f"Project '{project_name}' not found in database"

    # Step 2: org_name
    if org_name:
        org = await _ilike(session, Org, Org.org_name, org_name)
        if org:
            # Return org_id — caller must prompt user to select/create project
            return {
                "project_id": None,
                "org_id": org.org_id,
                "customer_id": org.customer_id,
                "holding_company_id": None,
                "_needs_project_selection": True,
            }, None
        return None, f"Org '{org_name}' not found in database"

    # Step 3: customer_name
    if customer_name:
        customer = await _ilike(session, Customer, Customer.customer_name, customer_name)
        if customer:
            return {
                "project_id": None,
                "org_id": None,
                "customer_id": customer.customer_id,
                "holding_company_id": customer.holding_company_id,
                "_needs_org_selection": True,
            }, None
        return None, f"Customer '{customer_name}' not found in database"

    # Step 4: holding_company_name
    if hc_name:
        hc = await _ilike(session, HoldingCompany, HoldingCompany.holding_company_name, hc_name)
        if hc:
            return {
                "project_id": None,
                "org_id": None,
                "customer_id": None,
                "holding_company_id": hc.holding_company_id,
                "_needs_customer_selection": True,
            }, None
        return None, f"Holding company '{hc_name}' not found in database"

    return None, "No scope hint columns found in row (project_name, org_name, customer_name, holding_company_name)"


from backend.app.schemas.upload import ScopeSelection, PendingScope


async def resolve_batch_scope(
    rows: list[dict],
    scope: ScopeSelection,
    session: AsyncSession,
    pending_scope: PendingScope | None = None,
) -> tuple[int | None, list[str]]:
    """
    Resolve project_id for the entire batch.
    Mode A: use pre-selected project_id directly.
    Pending scope: treat as resolved (will be created at ingest time).
    Mode B: scan rows for hint columns, resolve unique combinations.
    Returns (project_id, errors).
    """
    # Mode A — real project already selected
    if scope.project_id:
        return scope.project_id, []

    # Pending scope — new project staged, not in DB yet
    # Return a sentinel value (-1) so validation passes; batch_processor creates it
    if pending_scope and pending_scope.project:
        return -1, []

    # Mode B — collect unique hint combos
    seen: set[tuple] = set()
    resolved_project_ids: set[int] = set()
    errors: list[str] = []

    for row in rows:
        key = (
            row.get("project_name"),
            row.get("org_name"),
            row.get("customer_name"),
            row.get("holding_company_name"),
        )
        if key in seen or all(v is None for v in key):
            continue
        seen.add(key)

        resolved, err = await resolve_scope_from_row(row, session)
        if err:
            errors.append(err)
        elif resolved and resolved.get("project_id"):
            resolved_project_ids.add(resolved["project_id"])

    if len(resolved_project_ids) == 1:
        return resolved_project_ids.pop(), errors
    if len(resolved_project_ids) > 1:
        errors.append(
            f"File contains rows for multiple projects: {resolved_project_ids}. "
            "Each project will be processed separately — user confirmation required."
        )
        return None, errors

    return None, errors or ["Could not resolve project scope from file content"]
