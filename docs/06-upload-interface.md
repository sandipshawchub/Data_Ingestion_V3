# Upload Interface Specification

## Architecture

```
User Browser
    │
    ▼
Streamlit Frontend  ──(HTTP multipart)──▶  FastAPI Backend  ──▶  PostgreSQL DB
```

---

## Streamlit Frontend

### Upload Flow — Step by Step

The UI is structured as a linear step-by-step flow. Each step unlocks the next.

```
Step 1:  Scope Selection (optional)
Step 2:  File Upload
Step 3:  Sheet & Header Detection
Step 3b: Scope Resolution (Mode B only — shown when no scope detected)
Step 4:  Column Mapping
Step 5:  Validate
Step 6:  Ingest
Step 7:  Results
```

Step 3b is only shown when **both** of the following are true:
- The user did not select or stage a project in Step 1 (neither an existing project chosen nor a new one staged), AND
- No scope hint columns were resolved from the uploaded file.

It is skipped entirely when the user has a project confirmed in Step 1 (Mode A), or when a new project was staged in Step 1 (pending scope).

---

### Step 1 — Scope Selection (Optional)

Before uploading a file, the user can optionally pre-select the full organisational scope using a cascading dropdown chain:

```
┌─────────────────────────────────────────────────────────┐
│  Scope Selection (optional — skip to upload if unknown) │
├─────────────────────────────────────────────────────────┤
│  Holding Company  [dropdown or "— not specified —"  ▼]  │
│  Customer         [dropdown or "— not specified —"  ▼]  │
│  Org              [dropdown or "— not specified —"  ▼]  │
│  Project          [dropdown or "— not specified —"  ▼]  │
└─────────────────────────────────────────────────────────┘
```

**Two modes depending on what the user selects:**

**Mode A — Full scope provided (all four levels selected):**
- The system treats the selected holding company, customer, org, and project as the authoritative scope for the entire batch.
- No hierarchy scanning is performed on the file. The system does not look for `holding_company_name`, `customer_name`, `org_name`, or `project_name` columns in the uploaded data.
- All rows are assigned to the selected project directly. Per-row resolution prompts are suppressed entirely.
- This is the fast path — recommended when the user knows exactly which project the file belongs to.

**Mode B — Partial or no scope provided (any level left as "not specified"):**
- Hierarchy scanning is mandatory. The system must determine the full chain (holding company → customer → org → project) before any row can be ingested.
- The file is scanned for resolution hint columns (`project_name`, `org_name`, `customer_name`, `holding_company_name`). If none are found in the file, the LLM is invoked to attempt classification from the file content (sheet names, header names, decorative text, cell values).
- If the system cannot determine the full hierarchy with confidence, it pauses and prompts the user: `"We could not determine the project scope for this upload. Please select the holding company, customer, org, and project before proceeding."` The user is returned to the scope selector to complete the selection manually.
- Ingest does not proceed until the full hierarchy is resolved — either from the file, from LLM inference, or from user input.

**Cascading behaviour:**
- Selecting a Holding Company filters the Customer dropdown to that company's customers only.
- Selecting a Customer filters Orgs, selecting an Org filters Projects.
- Any level can be selected independently — the user does not have to start from the top.

**Backend endpoints used by this step:**
- `GET /scope/holding-companies`
- `GET /scope/customers?holding_company_id=X` (or unfiltered)
- `GET /scope/orgs?customer_id=X`
- `GET /scope/projects?org_id=X`

---

### Step 2 — File Upload

- File upload widget accepting CSV and Excel (.xlsx) files.
- Maximum recommended file size: 50 MB.
- On upload, the file is sent to the backend for parsing. The raw file is never processed in the browser.

---

### Step 3 — Sheet & Header Detection

**Sheet scanning (Excel only):**

On upload, the backend automatically scans every sheet in the workbook and scores each one for schema relevance by fuzzy-matching its header row values against all known schema column names. Results are presented ranked by relevance:

```
┌──────────────────────────────────────────────────────────────────────────┐
│  Sheets found — relevance to schema:                                     │
│  ● Asset Inventory   (247 rows)  — HIGH match (serial, site…)            │
│  ● Circuits          (18 rows)   — HIGH match (provider, bw…)            │
│  ~ Change Log        (45 rows)   — UNCERTAIN — AI: "likely not schema    │
│                                    data — appears to be a change log"    │
│  ○ Instructions      (3 rows)    — NO match                              │
└──────────────────────────────────────────────────────────────────────────┘
```

- Sheets scoring clearly above the relevance threshold are pre-selected (HIGH). Sheets scoring clearly below are deselected (NO match).
- Sheets in the mid-range band (UNCERTAIN) are sent to the LLM for a final determination. The LLM receives the sheet name, its header values, and a sample of the first few rows, and returns a verdict (relevant / not relevant) with a one-line reason. The LLM's verdict is shown alongside the fuzzy score. The user can override any selection before proceeding.
- Each selected sheet gets its own independent column mapping step — the same mapping is never assumed to apply across sheets.

**Within each selected sheet, the parser also:**

- Detects blank-row boundaries and splits the sheet into separate logical tables if multiple data blocks are found. Each detected block is shown to the user with its row range and inferred header, and the user can confirm or adjust the split points.
- Strips fully blank rows (all cells empty) and fully blank columns (empty header and all empty values) automatically. Reports the count of stripped rows/columns to the user.
- Scans all data rows for rows whose values exactly match the header row values (repeated headers from print pagination) and discards them automatically, reporting the count.
- Detects merged data cells: when a "group" column (site, building, floor, project) has a non-empty value followed by empty cells in the rows below, the last non-empty value is forward-filled downward until the next non-empty value. Forward-filled values are highlighted in the preview so the user can confirm before proceeding.
- Detects formula error values (`#REF!`, `#VALUE!`, `#N/A`, `#NAME?`, `#DIV/0!`) and treats them as empty cells. Rows containing formula errors are flagged with a warning identifying the column and error type. If formula errors are widespread, a banner is shown: `"This file contains formula errors — some cells have been treated as empty. Check that all external references are resolved before uploading."`
- Colour-coded cells (cells with no text value but a coloured background) are treated as empty. If more than a configurable threshold of cells appear to use colour as data encoding, a one-time warning is shown: `"This file appears to use cell colours to encode information. Colour data cannot be ingested — please ensure all relevant values are present as text."`

**Header row detection:**

For each selected sheet (or sub-table within a sheet), the parser scores the first N rows (default 10) against known schema column names using fuzzy string matching. The detected header row is shown with a "Starts at row N" indicator the user can adjust. If no row scores above the threshold, the user is prompted to manually select the header row.

- In Mode A (full scope pre-selected), decorative rows above the header are irrelevant to scope resolution but header detection still runs to locate the actual data columns.
- In Mode B (partial or no scope), decorative rows are also scanned for scope hint values (project name, org name, etc.) before being discarded.

If the detected header row contains empty cells, the row immediately below is checked for sub-column names (merged header pattern). If found, column names are reconstructed by combining the group label with the sub-label (e.g. `"physical_location_site_name"`) and shown to the user for confirmation before column mapping proceeds.

---

### Step 3b — Scope Resolution (Mode B only)

Shown automatically after sheet detection when:
- The user did not pre-select a project in Step 1, AND
- No scope hint columns (`holding_company_name`, `customer_name`, `org_name`, `project_name`) were found in the file, OR the found entities don't exist in the database yet

**When scope hints are found in the file but entities don't exist in the DB:**

The system shows a "Found in file" card with all four detected values:

```
🏢 Holding Company   👤 Customer   🏗️ Org   📋 Project
Acme Holdings        Acme Corp     IT Ops   Network Refresh 2026
```

The user can click **"✅ Use these values & continue"** to stage all four as pending entities — they will be created atomically at ingest time. Alternatively, the user can scroll down and manually select or create a different hierarchy.

**When no scope hints are found:**

The user is presented with a folder-tree hierarchy selector to select existing entities or create new ones at each level.

**Backend endpoints used by this step:**
- `GET /scope/holding-companies`
- `GET /scope/customers?holding_company_id=X`
- `GET /scope/orgs?customer_id=X`
- `GET /scope/projects?org_id=X`
- `POST /scope/holding-companies`
- `POST /scope/customers`
- `POST /scope/orgs`
- `POST /scope/projects`

---

### Step 4 — Column Mapping

After header detection, the system presents the column mapping UI grouped by target table. Each table that has at least one matched column appears as a section header, with its columns listed beneath it:

```
── assets ──────────────────────────────────────────────
  legacy_row_id  →  [dropdown] legacy_row_id  ▼
  serial_number  →  [dropdown] serial_number  ▼
  asset_type     →  [dropdown] asset_type     ▼
  vendor_name    →  [dropdown] vendor_name    ▼

── sites ───────────────────────────────────────────────
  facility_name  →  [dropdown] facility_name  ▼
  site_type      →  [dropdown] site_type      ▼

── addresses ───────────────────────────────────────────
  street_line1   →  [dropdown] street_line1   ▼
  city           →  [dropdown] city           ▼

── (unmapped) ──────────────────────────────────────────
  Notes          →  [dropdown] — not mapped   ▼
```

The `POST /upload/suggest-mapping` response now includes a `table` field for each suggestion, which the frontend uses to build this grouped view. Columns with no suggestion (or left as `— not mapped —`) are collected at the bottom under an "unmapped" section.

---

### Step 5 — Validate

- User clicks "Validate" → `POST /upload/validate`
- Full validation report is shown: total rows, valid rows, error count, scope resolution status, unmapped columns.
- If errors are present, the affected rows are shown in an **inline editable data table**. The table highlights mandatory columns (`legacy_row_id`, `serial_number`) that are empty. The user can fill in missing values directly in the table and click **"Apply Fixes & Re-validate"** — the edited rows are sent to `POST /upload/validate-overrides` without re-uploading the file.
- The Ingest button remains disabled until all errors are resolved and scope is confirmed.

---

### Step 6 — Ingest

When Step 6 loads, the frontend automatically calls `POST /upload/preview` (a dry-run that rolls back all writes) to compute the real per-table impact before anything is committed. A pre-flight summary panel is then displayed covering:

- **File & row counts** — filename, total rows, valid rows, error count from the validation report
- **Scope card** — the four hierarchy levels (Holding Company, Customer, Org, Project) with their resolved IDs or a "*(new)*" label for any staged pending entities
- **Column mapping summary** — count of mapped vs unmapped columns; expandable lists of both
- **Real table impact** — grouped by domain (Governance & Scope, Physical Infrastructure, Taxonomy & Catalog, Assets, Connectivity). Each touched table shows a card with its icon, human-readable label, green "+N new" badge, amber "↻N updated" badge, and an expandable sample of up to 5 records. Only tables that will actually be written appear.
- **Warnings / errors** — collapsible panels for any validation warnings or errors carried forward

Once reviewed, the user clicks "🚀 Ingest Now" → `POST /upload/ingest` → returns `run_id` immediately. The UI then polls `GET /upload/status/{run_id}` and shows a live progress indicator. A "🔄 Refresh Preview" button re-runs the dry-run if the user wants to recheck after going back.

---

### Step 7 — Results

- Final summary metrics: file rows processed, DB records inserted, DB records updated, skipped, and total tables affected.
- **Visual table impact breakdown** — tables are grouped by domain (Governance, Physical Infrastructure, Taxonomy & Catalog, Assets, Connectivity). Each touched table is shown as a card with:
  - Icon and human-readable label
  - Count of new records created and existing records updated
  - Expandable "Sample data" panel showing up to 5 example records written
- Per-row errors include `legacy_row_id`, `serial_number`, `facility_name` alongside row number so the user can locate the record in their original file.
- "Rollback this run" button available.

---

### File Format Requirements

| Format | Requirements |
|---|---|
| CSV | UTF-8 encoded, first row is header |
| Excel (.xlsx) | Sheet and header row confirmed in Step 3 |

---

## FastAPI Backend

### Endpoints

| Method | Path | Description |
|---|---|---|
| GET | /scope/holding-companies | Returns all holding companies for scope selector |
| GET | /scope/customers | Returns customers, optionally filtered by `holding_company_id` |
| GET | /scope/orgs | Returns orgs, optionally filtered by `customer_id` |
| GET | /scope/projects | Returns projects, optionally filtered by `org_id` |
| POST | /scope/holding-companies | Creates a new holding company |
| POST | /scope/customers | Creates a new customer |
| POST | /scope/orgs | Creates a new org |
| POST | /scope/projects | Creates a new project |
| GET | /schema/tables | Returns all tables with mandatory/optional columns and types |
| POST | /upload/preview | Dry-run: processes rows in a rolled-back transaction and returns per-table insert/upsert counts with sample records — no data written |
| POST | /upload/validate | Accepts file + column mapping + optional scope; returns full validation report without inserting |
| POST | /upload/validate-overrides | Accepts user-edited rows as JSON (no file); re-validates after inline fixes — returns updated validation report |
| POST | /upload/ingest | Accepts file + column mapping + optional scope; validates then inserts asynchronously; returns `run_id` |
| POST | /upload/ingest-overrides | Accepts user-edited rows as JSON (no file); ingests after inline fixes — returns `run_id` |
| GET | /upload/status/{run_id} | Returns current status, summary, and per-table impact of an ingestion run (poll until completed or failed) |
| POST | /upload/rollback/{run_id} | Reverts all rows inserted or upserted by the specified run |

---

### Processing Flow — POST /upload/ingest

1. Parse uploaded file using sheet and header row offset confirmed in Step 3
2. Apply pre-parse cleaning: detect and transcode non-UTF-8 encoding, strip BOM, normalise smart quotes, replace non-breaking spaces, strip null bytes. Forward-fill merged data cells in group columns (site, building, floor, project). Treat formula error values as empty cells and flag affected rows.
3. **Scope resolution — two paths:**
   - **Mode A (full scope pre-selected):** Skip hierarchy scanning entirely. Assign all rows to the pre-selected project directly.
   - **Mode B (partial or no scope):** Scan file for resolution hint columns. If hints are found, resolve hierarchy from them. If no hints are found or resolution is ambiguous, invoke LLM to infer hierarchy from file content (sheet names, headers, decorative text). If LLM cannot resolve with confidence, return a prompt to the user to complete scope selection manually before proceeding.
4. Confirm full hierarchy (holding company → customer → org → project) is resolved — block ingest if not
5. **Per-row project resolution (mixed-project files):** Each row is resolved independently. If rows resolve to different projects, the user is informed: `"This file contains rows for N projects: [list]. Each project will be processed separately within the same batch."` The user must confirm before ingest proceeds.
6. Determine target table(s) for each row
7. Validate mandatory columns — flag rows with missing required fields
8. Run AI classification for rows with missing or conflicting `asset_type`
9. Resolve all foreign key dependencies (DB lookup + within-batch cross-reference)
10. Process rows in batch dependency order (see [05-ingestion-validation.md](05-ingestion-validation.md))
11. Upsert eligible rows using idempotency keys
12. Return `run_id` immediately — processing continues asynchronously
13. Client polls `GET /upload/status/{run_id}` for progress and final result

### Processing Flow — POST /upload/validate

Identical to ingest steps 1–7 above, but no rows are written to the database. Returns the full validation report so the user can review before committing. The Ingest button is disabled until this report is acknowledged.

---

### Response Schema — Run Summary

```json
{
  "run_id": "string",
  "status": "processing | completed | partial | failed",
  "total_rows": 0,
  "inserted": 0,
  "upserted": 0,
  "skipped": 0,
  "errors": [
    {
      "row": 0,
      "legacy_row_id": "string or null",
      "serial_number": "string or null",
      "facility_name": "string or null",
      "reason": "string"
    }
  ],
  "table_impact": {
    "assets": {
      "icon": "💻",
      "inserted": 3,
      "upserted": 1,
      "samples": [
        { "asset_type": "switch", "vendor_name": "Cisco", "model": "Catalyst 9300", "serial_number": "SN-001" }
      ]
    },
    "sites": {
      "icon": "🏭",
      "inserted": 2,
      "upserted": 0,
      "samples": [
        { "facility_name": "Chicago HQ", "site_type": "office" }
      ]
    }
  },
  "rollback_available": true
}
```

- `status: "processing"` is returned while the async job is still running. Poll until status changes.
- `table_impact` contains one entry per table that was written to. Each entry includes insert/upsert counts and up to 5 sample records (ID fields stripped, human-readable fields only).
- Each error object includes key identifying columns alongside the row number.
- `rollback_available: true` indicates the run can be reversed via `POST /upload/rollback/{run_id}`.

### Rollback Behaviour — POST /upload/rollback/{run_id}

- Deletes all rows inserted by the specified run.
- Reverts upserted rows to their pre-upload values if the previous state was captured.
- Returns a summary of rows deleted/reverted.
- Rollback is not available for runs older than a configurable retention window (default: 30 days).
