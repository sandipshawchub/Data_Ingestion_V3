from pydantic import BaseModel
from typing import Any


class ColumnMapping(BaseModel):
    """Maps a file column name to a schema column name. None = unmapped."""
    file_column: str
    schema_column: str | None = None


class ScopeSelection(BaseModel):
    holding_company_id: int | None = None
    customer_id: int | None = None
    org_id: int | None = None
    project_id: int | None = None


class PendingHoldingCompany(BaseModel):
    holding_company_name: str
    holding_company_type: str | None = None
    region: str | None = None


class PendingCustomer(BaseModel):
    customer_name: str
    industry: str | None = None
    customer_segment: str | None = None


class PendingOrg(BaseModel):
    org_name: str
    org_type: str | None = None


class PendingProject(BaseModel):
    project_name: str
    status: str = "active"


class PendingScope(BaseModel):
    """
    Scope entities staged in session state — not yet in the DB.
    Committed atomically as part of the ingest transaction.
    Any field left None means that level already exists (use the ID from ScopeSelection).
    """
    holding_company: PendingHoldingCompany | None = None
    customer: PendingCustomer | None = None
    org: PendingOrg | None = None
    project: PendingProject | None = None


class ValidateRequest(BaseModel):
    sheet_name: str | None = None
    header_row: int = 0
    column_mappings: list[ColumnMapping] = []
    scope: ScopeSelection = ScopeSelection()
    pending_scope: PendingScope = PendingScope()


class IngestRequest(BaseModel):
    sheet_name: str | None = None
    header_row: int = 0
    column_mappings: list[ColumnMapping] = []
    scope: ScopeSelection = ScopeSelection()
    pending_scope: PendingScope = PendingScope()


class RowError(BaseModel):
    row: int
    legacy_row_id: str | None = None
    serial_number: str | None = None
    facility_name: str | None = None
    reason: str


class AIClassificationPrompt(BaseModel):
    """Returned when AI needs user confirmation before proceeding."""
    row: int
    legacy_row_id: str | None = None
    serial_number: str | None = None
    suggested_asset_type: str
    confidence: float
    explanation: str


class ValidationReport(BaseModel):
    total_rows: int
    valid_rows: int
    errors: list[RowError] = []
    warnings: list[RowError] = []
    unmapped_columns: list[str] = []
    ai_prompts: list[AIClassificationPrompt] = []
    scope_resolved: bool = False
    resolved_project_id: int | None = None
    resolved_project_name: str | None = None


class PreviewResponse(BaseModel):
    total_rows: int
    valid_rows: int
    table_impact: dict[str, Any] = {}


class IngestResponse(BaseModel):
    run_id: str
    status: str = "processing"


class RunStatus(BaseModel):
    run_id: str
    status: str
    total_rows: int
    inserted: int
    upserted: int
    skipped: int
    errors: list[Any] = []
    table_impact: dict[str, Any] = {}
    rollback_available: bool


class RollbackResponse(BaseModel):
    run_id: str
    deleted: int
    message: str
