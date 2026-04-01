# Ingestion Validation Rules

## Normalisation (Pre-processing — Applied Before Any Lookup or Insert)

Every value in an uploaded file is normalised before it is used for lookups or written to the database. This ensures consistent matching regardless of how the user formatted the data.

### String normalisation rules

- Trim leading and trailing whitespace
- Collapse internal multiple spaces to a single space
- All name-based lookups (`customer_name`, `org_name`, `project_name`, `facility_name`, `holding_company_name`) use case-insensitive comparison (`LOWER()` or `ILIKE`)
- All string values written to the DB are stored as-is (original casing preserved) but looked up case-insensitively

### Address normalisation rules

- `normalized_key` is computed from: `LOWER(TRIM(street_line1)) + city + country + zip_code` (all lowercased, whitespace-trimmed, joined with `-`)
- Abbreviations are not expanded (e.g. "St" and "Street" produce different keys — this is intentional: they are treated as the same address only if they normalise identically)
- Two addresses that produce the same `normalized_key` are treated as the same address — the existing `address_id` is reused (upsert on `normalized_key`)
- A row with no address data (all address fields empty) will not produce a `normalized_key` and will not create an `addresses` row. `site_locations.address_id` will be left null for that row.
- Minimum required fields to produce a valid `normalized_key`: `street_line1` + `city` + `country`. Rows missing all three are skipped for address creation but can still create a `site` row.

---

## Asset Mandatory Fields

The `assets` table has no NOT NULL columns in the DDL beyond the auto-generated PK. The only hard requirement for ingestion is:

| Field | Requirement |
|---|---|
| `project_id` | Must be resolved before insert (via project resolution — see [04-project-resolution.md](04-project-resolution.md)) |
| `legacy_row_id` or `serial_number` | At least one must be present to serve as the upsert key |

Everything else — including `asset_type`, `vendor_name`, `make`, `model` — is optional in the upload. If `asset_type` is absent or unrecognised, the AI classification pipeline runs before the row is inserted (see below).

---

## AI Asset Classification

Uploaded asset rows will often contain only a name, model number, or partial description — no `asset_type`. The system uses an AI classification step to infer the type and populate related fields before ingestion.

### When AI classification runs

AI classification is triggered for an asset row when any of the following is true:
- `asset_type` is absent or blank
- `asset_type` is present but does not match any known extension table
- `vendor_name`, `make`, or `model` are absent but a free-text name or model number is present
- `asset_type` is present but conflicts with the extension columns also present in the row (e.g. `asset_type = "router"` but switch-specific columns like `port_count` or `l3_switch` are populated)

### Conflict detection — `asset_type` vs extension columns

When an uploaded row contains an explicit `asset_type` AND columns that belong to a different extension table, the system cannot silently pick one over the other. The AI is invoked to resolve the conflict:

1. The AI applies IT infrastructure domain knowledge to examine the `model`, `make`, `vendor_name`, and all populated extension columns. It reasons about the device the way a network engineer would — e.g. a Cisco Catalyst 9300 with `port_count` and `l3_switch` populated is a switch regardless of what `asset_type` says; a Palo Alto PA-3200 with `inspection_throughput_gbps` is a firewall/security appliance.
2. The result is presented to the user with an explanation: `"Row N: asset_type is set to 'router' but switch columns (port_count, l3_switch) are also present. AI suggests this is a [suggested_type] based on model [model_name]. Please confirm or correct."`
3. The user must explicitly confirm the correct `asset_type` before the row is processed.
4. Extension table routing is then driven exclusively by the confirmed `asset_type` — conflicting columns from the wrong extension table are discarded and reported as unmapped.

### What the AI does

The AI classification engine is built on IT infrastructure domain knowledge. It understands vendor product lines, device families, and the relationship between model numbers and device types — the same knowledge a network engineer or IT asset manager would apply when looking at a device name.

1. Takes the available identifying text from the row: `vendor_name`, `make`, `model`, `serial_number`, or any free-text name column mapped by the user.
2. Applies domain knowledge first: well-known model numbers are classified directly without an external lookup (e.g. `"Catalyst 9300"` → switch, `"ASR 1001"` → router, `"Meraki MR46"` → wifi, `"Palo Alto PA-820"` → security, `"Cradlepoint IBR900"` → fwa).
3. Searches the `product_models` table for a matching `model_key`, `canonical_name`, or `model` using fuzzy/semantic matching.
4. If a match is found in `product_models`:
   - Populates `assets.model_key`, `assets.vendor_name`, `assets.make`, `assets.model` from the matched record.
   - Infers `asset_type` from the product family or a classification rule tied to that model.
5. If no match is found in `product_models`, the AI queries an external knowledge source (LLM with IT infrastructure grounding) using the name/model number. The LLM is prompted to reason as an IT infrastructure expert: it considers the vendor, product line naming conventions, and any available context columns to determine the most likely device category.
6. The result is written to `name_mappings` with a `confidence` score:
   - `confidence >= 0.85` → classification is accepted automatically, asset is ingested.
   - `0.5 <= confidence < 0.85` → classification is shown to the user for confirmation before the row is inserted.
   - `confidence < 0.5` → row is flagged as unclassified; user must manually assign `asset_type` or the row is routed to `device_generic`.

### Fallback: `device_generic`

If AI classification produces no result (no identifying text at all, or confidence below threshold and user skips), the asset row is inserted with `asset_type = null` and an extension row is created in `device_generic`. The asset is marked for manual review.

### Classification result stored in `name_mappings`

Every AI classification result is persisted:

| Column | Value |
|---|---|
| `project_id` | resolved project |
| `raw_asset_text` | original text from the upload row |
| `normalized_text` | cleaned/canonical form used for matching |
| `model_key` | matched product model (if found) |
| `confidence` | AI confidence score (0.00–1.00) |
| `notes` | source of classification (e.g. `"product_models match"`, `"external lookup"`, `"device_generic fallback"`) |

On re-upload, if the same `(project_id, raw_asset_text)` already exists in `name_mappings`, the cached result is reused — the AI is not called again unless the user explicitly requests re-classification.

---

## Type Coercion & Sanitisation

Before any validation or DB insert, every cell value is passed through the type coercion pipeline. The goal is to accept the widest reasonable range of human-formatted input and convert it to the correct DB type — or produce a clear, actionable error if conversion is impossible.

Coercion runs after string normalisation (trim, collapse whitespace) and before mandatory field checks.

---

### Integer columns

Target columns: `port_count`, `poe_ports`, `bandwidth_mbps`, `floor_number`, `rack_units`, `rack_position`, etc.

Coercion steps (applied in order):
1. Trim whitespace.
2. Strip thousands-separator commas: `"1,500"` → `"1500"`.
3. Strip trailing unit suffixes (case-insensitive): `"48 ports"` → `"48"`, `"100 Mbps"` → `"100"`.
4. Attempt integer parse on the cleaned string.
5. If the value contains a decimal point after cleaning (e.g. `"48.0"`), truncate to integer.

On failure: flag the row with a warning — `"Row N: column 'port_count' value '48x' could not be parsed as an integer"`. The row is not rejected unless the column is mandatory.

---

### Decimal / float columns

Target columns: `bandwidth_mbps` (where fractional values are valid), `latitude`, `longitude`, `confidence`, price/cost fields, etc.

Coercion steps:
1. Trim whitespace.
2. Strip currency symbols: `"$1,500.00"` → `"1500.00"`.
3. Strip thousands-separator commas.
4. Strip unit suffixes: `"1.5 Gbps"` → `"1.5"`, `"2.4 kW"` → `"2.4"`, `"500 sqft"` → `"500"`.
5. Handle scientific notation: `"1.5e3"` → `1500.0`.
6. Attempt float parse on the cleaned string.

On failure: same warn-and-skip behaviour as integers.

---

### Boolean columns

Target columns: `l3_switch`, `poe_enabled`, `is_managed`, `is_active`, `dual_band`, `mesh_capable`, etc.

Normalisation map (case-insensitive):

| Input values | Normalised to |
|---|---|
| `true`, `yes`, `y`, `1`, `on`, `enabled`, `active` | `true` |
| `false`, `no`, `n`, `0`, `off`, `disabled`, `inactive` | `false` |

Any value not in this map is flagged as a warning: `"Row N: column 'poe_enabled' value 'maybe' is not a recognised boolean"`. The cell is treated as null.

---

### Date columns

Target columns: `end_of_sale_date`, `license_expiry_date`, `task_start_date`, `task_end_date`, `created_at`, etc.

Parse order (first successful parse wins):
1. ISO 8601: `"2026-03-15"`, `"2026-03-15T14:30:00Z"`
2. Common unambiguous formats: `"15-Mar-2026"`, `"March 15, 2026"`, `"15 March 2026"`
3. Excel serial date integer: `43905` → converted using Excel epoch (base date: 1900-01-01, accounting for the Excel 1900 leap year bug)
4. Locale-ambiguous formats (`"03/15/2026"`, `"15/03/2026"`): attempt to detect locale from other date values in the same column. If ambiguous, flag the value and ask the user to confirm the date format before parsing proceeds.

On failure: flag the row with a warning showing the raw value — `"Row N: column 'license_expiry_date' value '99/99/9999' could not be parsed as a date"`. The cell is treated as null.

---

### String columns — preserve-as-string (never coerce to integer)

Some columns contain values that look numeric but must never be converted to an integer. Converting them would silently corrupt data (e.g. leading zeros lost, IMEI check digit invalidated).

Columns that are always parsed as strings regardless of content:

| Column | Reason |
|---|---|
| `serial_number` | May have leading zeros; not a numeric quantity |
| `legacy_row_id` | Arbitrary legacy identifier — format unknown |
| `imei` | 15-digit number; leading zeros and check digit must be preserved |
| `mac_address` | Hex string with colons/dashes |
| `firmware_version` | Semantic version string (e.g. `"1.0.2"`) |
| `model` | May be purely numeric (e.g. `"3750"`) but is a name, not a quantity |
| `zip_code` | Leading zeros in US zip codes (e.g. `"01234"`) |
| `phone_number` | Leading `+` or `0` must be preserved |
| `normalized_key` | Computed field — never from upload |
| `location_key` | Computed field — never from upload |

The batch processor must check the column's profile (see [09-column-type-profiles.md](09-column-type-profiles.md)) for the `preserve_as_string` flag before applying any numeric coercion.

---

### Coercion failure behaviour

| Column criticality | On coercion failure |
|---|---|
| Mandatory column | Reject the row. Add to error report: `"Row N: mandatory column '[col]' value '[val]' could not be coerced to [type]"` |
| Non-mandatory column | Warn only. Set the cell to null. Row continues to ingest. Add to warning report: `"Row N: column '[col]' value '[val]' could not be coerced to [type] — stored as null"` |
| Preserve-as-string column | Never coerce. Store raw string value as-is. |

The error/warning report is shown to the user in the review step before final submission (see [06-upload-interface.md](06-upload-interface.md)).

---

## Mandatory Column Check

Every uploaded row must be checked against the mandatory columns of its target table (see [03-table-reference.md](03-table-reference.md)).

A row is eligible for ingestion only if all mandatory fields are present and non-null. Rows missing mandatory fields must be flagged as errors and excluded from the insert.

---

## Dependency (Foreign Key) Resolution

Before inserting a row, every foreign key reference must be satisfied by one of:
- An existing record already in the database, OR
- A record present in the same upload batch (parent rows must be processed before child rows)

If a dependency cannot be resolved, the row must be flagged as an error and excluded from the current insert.

---

## Batch Processing Order

Uploads must be processed in this dependency order to ensure parent records exist before child records are inserted:

```
1.  holding_companies
2.  billing_profiles
3.  customers
4.  orgs
5.  projects
6.  project_plan
7.  projects_ai
8.  addresses
9.  taxonomy_towers
10. taxonomy_categories
11. taxonomy_sub_categories
12. product_models
13. name_mappings
14. sites
15. site_locations
16. buildings
17. floors
18. racks
19. assets
20. asset-type extension tables
    (asset_switch, asset_router, asset_wifi, asset_fwa, asset_security,
     asset_mobile, asset_iot, asset_edge_compute, das, device_generic)
21. asset_interfaces
22. network_links
23. circuits
24. circuit_endpoints

Audit (written outside the main transaction):
25. ingestion_runs  ← created at job start, updated on completion with
                       final counts and table_impact breakdown
```

The `ingestion_runs` record is created before the batch transaction begins (so a `run_id` is available immediately) and updated after the transaction commits or rolls back.

---

## Upsert Keys (Idempotency)

Re-running the same upload must not create duplicates. The following keys are used for upsert (`INSERT ... ON CONFLICT DO UPDATE`):

| Table | Upsert Key | DDL Enforcement |
|---|---|---|
| holding_companies | holding_company_name | UNIQUE constraint in DDL |
| billing_profiles | (default_currency, payment_terms) | Application-level |
| customers | (holding_company_id, customer_name) | Application-level |
| orgs | (customer_id, org_name) | Application-level |
| projects | (org_id, project_name) | Application-level |
| addresses | normalized_key | UNIQUE constraint in DDL |
| sites | (project_id, facility_name) | Application-level |
| site_locations | (site_id, location_key) | Application-level |
| taxonomy_towers | (project_id, tower_name) | Application-level |
| taxonomy_categories | (tower_id, category_name) | Application-level |
| taxonomy_sub_categories | (category_id, sub_category_name) | Application-level |
| name_mappings | (project_id, raw_asset_text) | Composite PK in DDL |
| product_models | model_key | Natural PK in DDL |
| assets | (project_id, legacy_row_id) preferred; fallback: serial_number (globally unique); last resort: reject | DDL partial UNIQUE indexes |

### Asset upsert key rules

- If `legacy_row_id` is present → use `(project_id, legacy_row_id)` as the upsert key
- If `legacy_row_id` is absent but `serial_number` is present → use `serial_number` as the fallback key (globally unique — not scoped to project, since a physical device has one serial number regardless of which project it belongs to)
- If both are absent → **reject the row** with error: `"Asset row has no upsert key — legacy_row_id and serial_number are both empty"`
- Do not insert an asset row with no deduplication key — every re-upload would create a new duplicate

### Extension table upsert

Each asset extension table (`asset_switch`, `asset_router`, `asset_wifi`, etc.) uses `asset_id` as its primary key. On re-upload, extension rows are upserted using `INSERT ... ON CONFLICT (asset_id) DO UPDATE SET ...` — all extension columns are overwritten with the new values.

### `asset_type` change detection

Before upserting an extension row, the batch processor checks whether the `asset_type` in the uploaded row matches the `asset_type` currently stored in the database for that asset:

- If `asset_type` is unchanged → proceed with the normal extension table upsert.
- If `asset_type` has changed (e.g. was `"switch"`, now `"router"`):
  1. The system detects the mismatch and **pauses processing for that asset row**.
  2. The user is shown a prompt: `"Asset [legacy_row_id / serial_number] was previously classified as '[old_type]' but this upload sets it to '[new_type]'. Confirm to reclassify and delete the old extension data, or skip this row."`
  3. If the user confirms: delete the old extension row, insert the new extension row, update `assets.asset_type`.
  4. If the user skips: the asset row is left unchanged and reported as skipped.
  5. The batch does not proceed past this asset until the user responds.

This prevents orphaned extension rows and ensures type changes are always intentional.

### Intra-batch duplicate detection

Before any inserts begin, the backend scans all asset rows in the batch and checks for duplicate upsert keys within the same file:

- Group rows by their resolved upsert key `(project_id, legacy_row_id)` or `(project_id, serial_number)`
- If two or more rows share the same key, flag all but the first as errors: `"Duplicate upsert key in batch: (project_id=X, legacy_row_id=Y) — row N is a duplicate of row M"`
- Only the first occurrence is processed; subsequent duplicates are skipped and reported

---

## Project Resolution (Pre-condition)

Before any row destined for a project-scoped table is validated, the full hierarchy (holding company → customer → org → project) must be resolved.

- If the user pre-selected all four levels in Step 1, this pre-condition is already satisfied — no scanning required.
- If scope was not fully pre-selected, the system scans the file for resolution hint columns, then falls back to LLM inference if no hints are found.
- If neither file scanning nor LLM can resolve the hierarchy, ingest is blocked and the user is prompted to complete scope selection manually.

See [04-project-resolution.md](04-project-resolution.md) for the full resolution logic and LLM fallback behaviour.

---

## Transaction Boundary

Every batch is wrapped in a single database transaction opened at the start of `POST /upload/ingest` and committed only after all eligible rows across all tables have been processed.

**How it works:**
- The backend opens one transaction before processing the first row.
- All inserts and upserts across all tables (addresses, sites, assets, extension tables, circuits, etc.) execute within that single transaction.
- If the batch completes without fatal errors, the transaction is committed in one atomic operation.
- If a fatal error occurs (cancelled project creation, unresolvable FK chain, unexpected DB error), `ROLLBACK` is called — the database is left exactly as it was before the upload began. No partial state.
- Row-level failures (missing mandatory field, bad FK on a single row) do not trigger a rollback. Those rows are skipped and added to the error report; all other eligible rows continue within the same transaction and are committed together.
- The transaction boundary applies to every table in the batch without exception.

## Table Impact Tracking

As the batch processor runs, it maintains an in-memory `table_impact` dictionary that records — per table — how many rows were inserted vs upserted, and up to 5 sample records (ID fields stripped, human-readable fields only).

This data is stored in `ingestion_runs.table_impact` (JSONB) when the run completes and is returned by `GET /upload/status/{run_id}`. The Results page (Step 7) uses it to render the visual domain-grouped table impact breakdown for stakeholders.

---

## Cascade Failure on Address Insert

`site_locations` requires both `site_id` and `address_id`. If an address row fails to insert (e.g. unexpected conflict on `normalized_key`), `address_id` is never assigned.

The batch processor tracks a dependency map as it processes rows. When an address insert fails:

1. The failed address row is added to the error report with the specific reason.
2. The batch processor marks that address as "failed" in its in-memory dependency map.
3. Every subsequent row that references that `address_id` (directly or transitively) is automatically skipped — the processor does not attempt the insert.
4. Cascade skips cover: the `site_locations` row, and transitively any `buildings`, `floors`, `racks`, and `assets` scoped to that location.
5. All cascade-skipped rows are reported with reason: `"Skipped — parent address insert failed (row N)"`, identifying the original failing row.

This cascade is handled entirely in the batch processor. The DB never sees a FK violation from this chain — the processor filters it out before the insert is attempted.

---

## `location_key` Generation

`location_key` uniquely identifies a specific location within a site. It is a deterministic string computed by the batch processor immediately after both `site_id` and `address_id` are resolved — never in the frontend, never in SQL, always in one place.

**Algorithm:**

```
location_key = "site-{site_id}-addr-{address_id}"
```

Examples:
- Site 42, address 17 → `"site-42-addr-17"`
- Site 42, no address → `"site-42-addr-null"`

**Why this matters:**

`site_locations` uses `(site_id, location_key)` as its upsert key. If two different code paths computed `location_key` differently (e.g. one used `site_id-address_id`, another used `{site_id}_{address_id}`), the same physical location would get two rows in `site_locations`. By centralising the computation in one function in the batch processor and documenting the exact format here, this is prevented.

**Rules:**
- If `address_id` is null (no address data in the row), `location_key` is `"site-{site_id}-addr-null"`. This is a valid key — a site location without a resolved address.
- `location_key` is computed after the address upsert completes, so `address_id` is always the final DB-assigned ID, not a temporary value.
- The upsert key for `site_locations` is `(site_id, location_key)`.

---

## `circuit_endpoints` FK Validation

`circuit_endpoints` references both `circuit_id` and `asset_id`. Before inserting any `circuit_endpoints` row, the batch processor must verify:

- The referenced `circuit_id` was successfully inserted in this batch, or already exists in the DB.
- The referenced `asset_id` was successfully inserted in this batch, or already exists in the DB.

If either FK is unresolved (the parent row failed or was skipped), the `circuit_endpoints` row is skipped and reported with reason: `"Skipped — referenced circuit_id or asset_id not available"`.

---

## `network_links` FK Validation

`network_links` references two `asset_interfaces`: `a_interface_id` and `b_interface_id`. Both must be valid before the row is inserted.

- If either interface failed to insert or does not exist in the DB, the entire `network_links` row is skipped.
- Partial insertion (one valid interface, one missing) is not allowed.
- Skipped rows are reported with reason: `"Skipped — one or both interface FKs not available (a_interface_id=X, b_interface_id=Y)"`.

---

## Unmapped Column Handling

After column mapping is applied, any columns in the uploaded file that were not mapped to a schema column are collected and surfaced to the user before ingest proceeds.

- The UI displays a list of unmapped columns with a warning: `"The following columns were not mapped and will not be ingested: [col1, col2, ...]"`.
- The user must explicitly acknowledge this list (checkbox or confirmation step) before the Submit/Ingest button becomes active.
- This prevents silent data loss from typos or misnamed columns in the source file.
- See [06-upload-interface.md](06-upload-interface.md) for the visual column mapping UI.

---

## Error Handling

| Scenario | Action |
|---|---|
| Missing mandatory column | Flag row as error, skip insert |
| FK dependency not found in DB or batch | Flag row as error, skip insert |
| project_id cannot be resolved | Reject row entirely |
| Hierarchy unresolvable from file — LLM invoked | LLM attempts to infer hierarchy from file content |
| LLM resolves hierarchy with confidence | Present to user for confirmation before proceeding |
| LLM cannot resolve hierarchy | Block ingest, prompt user to complete scope selection manually |
| Asset row has no upsert key (no legacy_row_id and no serial_number) | Reject row with error |
| asset_type absent or unrecognised | Trigger AI classification pipeline |
| asset_type conflicts with extension columns in row | Trigger AI conflict resolution, pause and prompt user to confirm |
| AI confidence >= 0.85 | Accept classification, proceed with insert |
| AI confidence 0.5–0.84 | Show classification to user for confirmation |
| AI confidence < 0.5 or no result | Route to device_generic, flag for manual review |
| Duplicate upsert key within the same batch | Skip duplicate rows, report which row each duplicates |
| Duplicate row (upsert key match against DB) | Update existing record (upsert) |
| Extension table re-upload (same asset_id) | Upsert — overwrite extension columns |
| asset_type changed on re-upload | Pause batch, prompt user to confirm reclassification or skip |
| File parse error | Abort upload, return error to user |
| Address insert fails | Skip all downstream rows scoped to that address, report cascade |
| circuit_endpoints FK unresolved | Skip row, report missing circuit_id or asset_id |
| network_links interface FK unresolved | Skip row, report missing interface IDs |
| Unmapped columns present | Surface to user for acknowledgement before ingest |
| Coercion failure on mandatory column | Reject row, add to error report with raw value shown |
| Coercion failure on non-mandatory column | Warn only, store null, row continues to ingest |
| Ambiguous date format (e.g. 03/04/2026) | Pause, ask user to confirm locale/format before parsing |
| Excel serial date detected | Convert using Excel epoch (1900-01-01 base) |
| Boolean value not in normalisation map | Warn, store null |
| Formula error cell (`#REF!`, `#VALUE!`, etc.) | Treat as empty, flag row with warning |
| Merged data cell (group column, empty rows below) | Forward-fill from last non-empty value, show in preview for confirmation |
| File uses colour encoding with no text values | Treat as empty, show one-time banner warning |
| File contains rows for multiple projects | Inform user of project list, require confirmation before proceeding |
| User maps a file column to a FK field | Warn and ignore the mapping — FK resolved by name lookup only |
| Fatal error or cancelled project creation | Roll back entire batch transaction |
