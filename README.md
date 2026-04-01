# Data Ingestion V3

A guided, multi-step web application for ingesting IT asset data from Excel and CSV files into a structured PostgreSQL database. Built for non-technical users — no SQL knowledge required.

---

## What It Does

Organisations maintain IT asset inventories in spreadsheets. This system takes those files and loads them into a fully relational database covering the complete IT asset hierarchy:

```
Holding Company → Customer → Org → Project
                                       ↓
                    Sites → Addresses → Buildings → Floors → Racks
                                                               ↓
                                                            Assets (switches, routers,
                                                            wifi, security, mobile,
                                                            IoT, edge compute, DAS…)
                                                               ↓
                                                         Connectivity (circuits,
                                                         interfaces, network links)
```

Key capabilities:

- **Guided 7-step upload flow** — scope selection, file upload, sheet detection, column mapping, validation, pre-flight preview, and ingest
- **Smart column mapping** — auto-suggests which database column each file column maps to, grouped by target table
- **Scope resolution** — detects which project the data belongs to from the file itself, or lets the user select/create the hierarchy
- **Inline error fixing** — validation errors are shown in an editable table; users fill in missing values without re-uploading
- **Atomic transactions** — everything commits in one operation or nothing does; partial failures never leave the database in a broken state
- **Pre-flight dry-run** — shows exactly which tables will be written and what data will be inserted, before committing
- **AI asset classification** — automatically identifies device type (switch, router, wifi, etc.) from vendor/model name when not provided
- **Visual results** — post-ingest breakdown showing every table touched, record counts, and sample data written
- **Safe re-uploads** — upsert logic means re-uploading the same file never creates duplicates

---

## Prerequisites

- Python 3.11+
- PostgreSQL 14+ (running locally)
- The `venv` virtual environment (already set up at `venv/`)

---

## Setup

### 1. Configure database credentials

Create a `.env` file in the project root:

```
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/YOUR_DB_NAME
```

### 2. Create the database tables

If the database is empty, run the init script. From the project root:

```bash
psql -U postgres -d YOUR_DB_NAME -f database/init.sql
```

Or if `psql` is not on your PATH, use the Python one-liner:

```bash
venv\Scripts\python -c "
import asyncio, asyncpg, re

async def main():
    conn = await asyncpg.connect('postgresql://postgres:YOUR_PASSWORD@localhost:5432/YOUR_DB_NAME')
    sql = open('database/init.sql').read()
    lines = [l for l in sql.splitlines()
             if not l.strip().startswith('\\\\')
             and not re.match(r'(DROP|CREATE)\s+DATABASE', l.strip(), re.I)]
    for stmt in '\n'.join(lines).split(';'):
        if stmt.strip():
            try: await conn.execute(stmt)
            except Exception as e: print('skip:', str(e)[:80])
    await conn.close()
    print('Done')

asyncio.run(main())
"
```

---

## Running the Application

Open **two terminals** from the project root and activate the virtual environment in each:

```bash
venv\Scripts\activate
```

**Terminal 1 — Backend API:**
```bash
uvicorn backend.app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
streamlit run frontend/app.py --server.port 8501
```

Then open **http://localhost:8501** in your browser.

The backend API runs at **http://localhost:8000** — you can explore all endpoints at **http://localhost:8000/docs**.

---

## Sample Data

The `sample_data/` folder contains 20 pre-built Excel test files covering every edge case:

| File | Scenario |
|---|---|
| 01_happy_path_clean.xlsx | Clean data, all fields present |
| 02_mode_b_scope_hints.xlsx | Scope detected from file columns |
| 03_missing_upsert_keys.xlsx | Missing legacy_row_id and serial_number |
| 04_coercion_extremes.xlsx | Unusual number/date/boolean formats |
| 05_intra_batch_duplicates.xlsx | Duplicate rows within the same file |
| 06_asset_type_conflict.xlsx | asset_type conflicts with extension columns |
| 07_ai_classification_no_type.xlsx | No asset_type — AI must classify |
| 08_merged_cells_forward_fill.xlsx | Merged cells in group columns |
| 09_formula_errors_colour_cells.xlsx | Formula errors and colour-coded cells |
| 10_multi_sheet_workbook.xlsx | Multiple sheets, mixed relevance |
| 11_compound_merged_headers.xlsx | Two-row compound headers |
| 12_repeated_header_rows.xlsx | Header row repeated mid-sheet |
| 13_fuzzy_column_names.xlsx | Column names that need fuzzy matching |
| 14_all_extension_types.xlsx | All 10 asset extension types |
| 15_reupsert_update.xlsx | Re-upload of existing data |
| 16_asset_type_change_reclassify.xlsx | Asset type changed on re-upload |
| 17_connectivity_circuits_interfaces.xlsx | Circuit and interface data |
| 18_string_preservation_leading_zeros.xlsx | Serial numbers with leading zeros |
| 19_full_hierarchy_new_entities.xlsx | Creates entire hierarchy from scratch |
| 20_blank_rows_blank_columns.xlsx | Blank rows and columns in file |

To regenerate the sample files:
```bash
venv\Scripts\python sample_data/generate_samples.py
```

---

## Documentation

All technical documentation is in the `docs/` folder:

| File | What it covers |
|---|---|
| [docs/00-index.md](docs/00-index.md) | Index and quick-reference dependency chain |
| [docs/01-database-setup.md](docs/01-database-setup.md) | How to create the database — DDL conventions, constraints, indexes, seed data |
| [docs/02-dependency-tree.md](docs/02-dependency-tree.md) | Full entity hierarchy and domain groupings |
| [docs/03-table-reference.md](docs/03-table-reference.md) | All 34 tables — every column, type, constraint, and foreign key |
| [docs/04-project-resolution.md](docs/04-project-resolution.md) | How the system resolves which project uploaded data belongs to |
| [docs/05-ingestion-validation.md](docs/05-ingestion-validation.md) | Validation rules, type coercion, batch processing order, upsert keys |
| [docs/06-upload-interface.md](docs/06-upload-interface.md) | Full spec for the Streamlit frontend and FastAPI backend — all endpoints |
| [docs/07-example-upload-workflow.md](docs/07-example-upload-workflow.md) | End-to-end walkthrough of a real upload with two scenarios |
| [docs/08-gaps-and-edge-cases.md](docs/08-gaps-and-edge-cases.md) | Known edge cases and design decisions |
| [docs/09-column-type-profiles.md](docs/09-column-type-profiles.md) | Per-column validation profiles — expected types, formats, constrained values |

---

## Project Structure

```
├── backend/
│   └── app/
│       ├── main.py              # FastAPI app entry point
│       ├── db.py                # Async SQLAlchemy engine
│       ├── core/settings.py     # Config (reads from .env)
│       ├── models/              # SQLAlchemy ORM models (34 tables)
│       ├── routers/             # API route handlers
│       ├── services/            # Business logic
│       │   ├── file_parser.py   # Excel/CSV parsing, sheet scoring
│       │   ├── column_mapper.py # Fuzzy column matching
│       │   ├── scope_resolver.py# Project hierarchy resolution
│       │   ├── validation.py    # Mandatory field checks, upsert key validation
│       │   ├── coercion.py      # Type coercion pipeline
│       │   ├── ai_classifier.py # AI asset type classification
│       │   └── batch_processor.py # Core ingest engine (24-step dependency order)
│       └── config/
│           └── column_type_profiles.py  # Per-column type rules
├── frontend/
│   ├── app.py                   # Streamlit app entry point + step router
│   └── steps/                   # One file per UI step
│       ├── scope_selection.py   # Step 1
│       ├── file_upload.py       # Step 2
│       ├── sheet_detection.py   # Step 3
│       ├── scope_resolver_ui.py # Step 3b
│       ├── column_mapping.py    # Step 4
│       ├── validate.py          # Step 5
│       ├── ingest.py            # Step 6
│       └── results.py           # Step 7
├── database/
│   └── init.sql                 # Full DDL — all 34 tables, indexes, seed data
├── sample_data/                 # 20 test Excel files + generator script
├── docs/                        # Full technical documentation
├── .env                         # Database credentials (not committed)
└── requirements.txt             # Python dependencies
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend API | FastAPI (async) |
| Database | PostgreSQL 17 |
| ORM | SQLAlchemy (async) + asyncpg |
| File parsing | openpyxl |
| Column matching | rapidfuzz |
| AI classification | OpenAI (optional — falls back to rule-based) |
