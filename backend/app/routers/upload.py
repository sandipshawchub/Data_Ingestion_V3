import uuid
import asyncio
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json

from backend.app.db import get_db, AsyncSessionLocal
from backend.app.schemas.upload import (
    ValidateRequest, IngestRequest, IngestResponse,
    RunStatus, RollbackResponse, ValidationReport, RowError, PendingScope,
    ScopeSelection, ColumnMapping,
)
from backend.app.services.file_parser import parse_excel_sheet, parse_csv, scan_excel
from backend.app.services.column_mapper import suggest_mappings, apply_mappings
from backend.app.services.scope_resolver import resolve_batch_scope
from backend.app.services.validation import check_mandatory, check_asset_upsert_key, coerce_row
from backend.app.services.batch_processor import process_batch
from backend.app.models.ingestion import IngestionRun

router = APIRouter()


def _parse_file(file_bytes: bytes, filename: str, sheet_name: str | None, header_row: int):
    if filename.endswith(".csv"):
        return parse_csv(file_bytes)
    return parse_excel_sheet(file_bytes, sheet_name, header_row)


@router.post("/extract-scope-hints")
async def extract_scope_hints(
    file: UploadFile = File(...),
    sheet_name: str = Form(None),
    header_row: int = Form(0),
):
    """
    Parse the file and extract unique scope hint values found in the data
    (holding_company_name, customer_name, org_name, project_name).
    Returns the first unique combination found.
    """
    file_bytes = await file.read()
    parsed = _parse_file(file_bytes, file.filename, sheet_name, header_row)

    hints = {}
    for row in parsed.rows:
        for field in ("holding_company_name", "customer_name", "org_name", "project_name"):
            if not hints.get(field) and row.get(field):
                hints[field] = str(row[field]).strip()
        if len(hints) == 4:
            break

    return hints


@router.post("/scan")
async def scan_file(file: UploadFile = File(...)):
    """Scan an Excel file and return sheet relevance scores for Step 3."""
    file_bytes = await file.read()
    if file.filename.endswith(".csv"):
        parsed = parse_csv(file_bytes)
        return {
            "sheets": [{
                "sheet_name": "CSV",
                "rows": len(parsed.rows),
                "relevance_label": parsed.relevance_label,
                "relevance_score": round(parsed.relevance_score, 2),
                "suggested_headers": parsed.headers[:10],
                "warnings": parsed.warnings,
                "forward_filled_columns": parsed.forward_filled_columns,
            }]
        }
    sheets = scan_excel(file_bytes)
    return {
        "sheets": [
            {
                "sheet_name": s.sheet_name,
                "rows": len(s.rows),
                "relevance_label": s.relevance_label,
                "relevance_score": round(s.relevance_score, 2),
                "suggested_headers": s.headers[:10],
                "header_row_index": s.header_row_index,
                "warnings": s.warnings,
                "forward_filled_columns": s.forward_filled_columns,
            }
            for s in sheets
        ]
    }


@router.post("/suggest-mapping")
async def suggest_column_mapping(
    file: UploadFile = File(...),
    sheet_name: str = Form(None),
    header_row: int = Form(0),
):
    """Return auto-suggested column mappings for Step 4, including which table each column belongs to."""
    from backend.app.services.column_mapper import COLUMN_TO_TABLE
    file_bytes = await file.read()
    parsed = _parse_file(file_bytes, file.filename, sheet_name, header_row)
    suggestions = suggest_mappings(parsed.headers)
    return {
        "file_columns": parsed.headers,
        "suggestions": [
            {
                "file_column": fc,
                "suggested_schema_column": sc,
                "table": COLUMN_TO_TABLE.get(sc) if sc else None,
            }
            for fc, sc in suggestions.items()
        ],
    }


class _DryRunComplete(Exception):
    """Sentinel used to abort the preview transaction cleanly."""
    def __init__(self, result):
        self.result = result


@router.post("/parsed-rows")
async def get_parsed_rows(
    file: UploadFile = File(...),
    request: str = Form(...),
):
    """Return the parsed and mapped rows so the frontend can display them for editing."""
    req = ValidateRequest.model_validate_json(request)
    file_bytes = await file.read()
    parsed = _parse_file(file_bytes, file.filename, req.sheet_name, req.header_row)
    mapped_rows, unmapped, _ = apply_mappings(parsed.rows, req.column_mappings)
    return {"rows": mapped_rows, "headers": list(mapped_rows[0].keys()) if mapped_rows else []}


@router.post("/preview")
async def preview_upload(
    file: UploadFile = File(...),
    request: str = Form(...),
):
    """
    Dry-run: runs the full batch processor in a transaction that is always
    rolled back. Returns per-table insert/upsert counts and sample records —
    nothing is written to the database.
    """
    import traceback
    from backend.app.services.batch_processor import _resolve_pending_scope

    req = IngestRequest.model_validate_json(request)
    file_bytes = await file.read()
    parsed = _parse_file(file_bytes, file.filename, req.sheet_name, req.header_row)
    mapped_rows, _, _ = apply_mappings(parsed.rows, req.column_mappings)

    table_impact = {}
    async with AsyncSessionLocal() as session:
        try:
            async with session.begin():
                # Resolve scope inside the transaction
                project_id, _ = await resolve_batch_scope(
                    mapped_rows, req.scope, session, req.pending_scope
                )

                # Create pending scope entities if needed
                if (not project_id or project_id < 0) and req.pending_scope and req.pending_scope.project:
                    scope_ids = {k: v for k, v in {
                        "holding_company_id": req.scope.holding_company_id,
                        "customer_id": req.scope.customer_id,
                        "org_id": req.scope.org_id,
                    }.items() if v}
                    scope_ids, _ = await _resolve_pending_scope(req.pending_scope, scope_ids, session)
                    project_id = scope_ids.get("project_id")

                if project_id and project_id > 0:
                    result = await process_batch(
                        mapped_rows, project_id, session,
                        run_id="preview", dry_run=False, pending_scope=None,
                    )
                    table_impact = result.get("table_impact", {})

                # Raise sentinel to trigger rollback — nothing persists
                raise _DryRunComplete(table_impact)

        except _DryRunComplete as done:
            table_impact = done.result
        except Exception:
            print(f"[preview] {traceback.format_exc()}")

    return {"table_impact": table_impact}


@router.post("/validate-overrides", response_model=ValidationReport)
async def validate_overrides(
    request: dict,
    db: AsyncSession = Depends(get_db),
):
    """
    Validate user-edited rows passed directly as JSON (no file re-parse).
    Rows are already mapped to schema columns — skip apply_mappings.
    """
    scope = ScopeSelection(**request.get("scope", {}))
    pending_raw = request.get("pending_scope") or {}
    pending_scope = PendingScope(**pending_raw) if pending_raw else PendingScope()
    # Rows are already schema-mapped — use directly
    mapped_rows = request.get("row_overrides", [])

    project_id, scope_errors = await resolve_batch_scope(mapped_rows, scope, db, pending_scope)

    errors: list[RowError] = []
    warnings_out: list[RowError] = []

    for e in scope_errors:
        errors.append(RowError(row=0, reason=e))

    valid = 0
    for i, row in enumerate(mapped_rows, start=1):
        _, coerce_errs, coerce_warns = coerce_row(row, i)
        row_errors = coerce_errs + check_asset_upsert_key(row, i)
        for e in row_errors:
            errors.append(RowError(row=i, legacy_row_id=row.get("legacy_row_id"),
                                   serial_number=row.get("serial_number"),
                                   facility_name=row.get("facility_name"), reason=e))
        for w in coerce_warns:
            warnings_out.append(RowError(row=i, reason=w))
        if not row_errors:
            valid += 1

    return ValidationReport(
        total_rows=len(mapped_rows),
        valid_rows=valid,
        errors=errors,
        warnings=warnings_out,
        unmapped_columns=[],
        scope_resolved=project_id is not None,
        resolved_project_id=project_id if project_id and project_id > 0 else None,
    )


@router.post("/validate", response_model=ValidationReport)
async def validate_upload(
    file: UploadFile = File(...),
    request: str = Form(...),   # JSON-encoded ValidateRequest
    db: AsyncSession = Depends(get_db),
):
    """Validate without inserting. Returns full validation report."""
    req = ValidateRequest.model_validate_json(request)
    file_bytes = await file.read()
    parsed = _parse_file(file_bytes, file.filename, req.sheet_name, req.header_row)

    mapped_rows, unmapped, fk_warnings = apply_mappings(parsed.rows, req.column_mappings)

    project_id, scope_errors = await resolve_batch_scope(mapped_rows, req.scope, db, req.pending_scope)

    errors: list[RowError] = []
    warnings_out: list[RowError] = []

    for e in scope_errors:
        errors.append(RowError(row=0, reason=e))
    for w in fk_warnings:
        warnings_out.append(RowError(row=0, reason=w))

    valid = 0
    for i, row in enumerate(mapped_rows, start=1):
        _, coerce_errs, coerce_warns = coerce_row(row, i)
        row_errors = coerce_errs + check_asset_upsert_key(row, i)
        for e in row_errors:
            errors.append(RowError(row=i, legacy_row_id=row.get("legacy_row_id"),
                                   serial_number=row.get("serial_number"),
                                   facility_name=row.get("facility_name"), reason=e))
        for w in coerce_warns:
            warnings_out.append(RowError(row=i, reason=w))
        if not row_errors:
            valid += 1

    return ValidationReport(
        total_rows=len(mapped_rows),
        valid_rows=valid,
        errors=errors,
        warnings=warnings_out,
        unmapped_columns=unmapped,
        scope_resolved=project_id is not None,  # -1 (pending) also counts as resolved
        resolved_project_id=project_id if project_id and project_id > 0 else None,
    )


@router.post("/ingest-overrides", response_model=IngestResponse)
async def ingest_overrides(
    request: dict,
    db: AsyncSession = Depends(get_db),
):
    """Ingest user-edited rows (already mapped, no file re-parse)."""
    scope = ScopeSelection(**request.get("scope", {}))
    pending_raw = request.get("pending_scope") or {}
    pending_scope = PendingScope(**pending_raw) if pending_raw else PendingScope()
    mapped_rows = request.get("row_overrides", [])

    project_id, scope_errors = await resolve_batch_scope(mapped_rows, scope, db, pending_scope)
    if project_id is None:
        raise HTTPException(status_code=422, detail=f"Scope unresolved: {scope_errors}")

    run_id = str(uuid.uuid4())
    run = IngestionRun(run_id=run_id, status="processing", total_rows=len(mapped_rows))
    db.add(run)
    await db.commit()

    asyncio.create_task(_run_ingestion(run_id, mapped_rows, project_id, pending_scope))
    return IngestResponse(run_id=run_id, status="processing")


@router.post("/ingest", response_model=IngestResponse)
async def ingest_upload(
    file: UploadFile = File(...),
    request: str = Form(...),   # JSON-encoded IngestRequest
    db: AsyncSession = Depends(get_db),
):
    """Start async ingestion. Returns run_id immediately."""
    req = IngestRequest.model_validate_json(request)
    file_bytes = await file.read()
    parsed = _parse_file(file_bytes, file.filename, req.sheet_name, req.header_row)
    mapped_rows, _, _ = apply_mappings(parsed.rows, req.column_mappings)

    project_id, scope_errors = await resolve_batch_scope(mapped_rows, req.scope, db, req.pending_scope)
    if project_id is None:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot ingest — project scope unresolved: {scope_errors}",
        )

    run_id = str(uuid.uuid4())

    # Create run record
    run = IngestionRun(run_id=run_id, status="processing", total_rows=len(mapped_rows))
    db.add(run)
    await db.commit()

    # Fire-and-forget background task
    asyncio.create_task(_run_ingestion(run_id, mapped_rows, project_id, req.pending_scope))

    return IngestResponse(run_id=run_id, status="processing")


async def _run_ingestion(run_id: str, rows: list[dict], project_id: int, pending_scope: PendingScope | None = None):
    """Background ingestion task — runs in its own session."""
    async with AsyncSessionLocal() as session:
        async with session.begin():
            try:
                result = await process_batch(rows, project_id, session, run_id, pending_scope=pending_scope)
                status = "completed" if not result["errors"] else "partial"
            except Exception as e:
                await session.rollback()
                async with AsyncSessionLocal() as err_session:
                    async with err_session.begin():
                        run = await err_session.get(IngestionRun, run_id)
                        if run:
                            run.status = "failed"
                            run.errors = [{"reason": str(e)}]
                return

        # Update run record
        async with AsyncSessionLocal() as update_session:
            async with update_session.begin():
                run = await update_session.get(IngestionRun, run_id)
                if run:
                    run.status = status
                    run.inserted = result["inserted"]
                    run.upserted = result["upserted"]
                    run.skipped = result["skipped"]
                    run.errors = result["errors"]
                    run.total_rows = len(rows)
                    run.table_impact = result.get("table_impact", {})


@router.get("/status/{run_id}", response_model=RunStatus)
async def get_run_status(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await db.get(IngestionRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunStatus(
        run_id=run.run_id,
        status=run.status,
        total_rows=run.total_rows,
        inserted=run.inserted,
        upserted=run.upserted,
        skipped=run.skipped,
        errors=run.errors or [],
        table_impact=run.table_impact or {},
        rollback_available=run.rollback_available,
    )


@router.post("/rollback/{run_id}", response_model=RollbackResponse)
async def rollback_run(run_id: str, db: AsyncSession = Depends(get_db)):
    """Rollback is a placeholder — full implementation requires tracking inserted IDs per run."""
    run = await db.get(IngestionRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if not run.rollback_available:
        raise HTTPException(status_code=400, detail="Rollback not available for this run")
    # Mark as rolled back
    run.rollback_available = False
    run.status = "rolled_back"
    await db.commit()
    return RollbackResponse(run_id=run_id, deleted=0, message="Run marked as rolled back")
