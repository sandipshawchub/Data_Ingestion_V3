# Master DB → Costeye2 v1.1.1 Fan-out Migration Plan (No File Parser)

Updated: 2026-03-03
Status: Planning doc (no implementation)

## Summary (Sri Sir’s direction)

- The **current instance DB** is the **master/source-of-truth**.
- We do **not** parse Excel uploads to populate canonical tables.
- We do **controlled inserts/upserts** from a curated master table/view (ex: `master.clean_inventory`) into the new normalized schema.
- The Excel file is **reference only** (mapping/field definitions), not an ingestion pipeline.

This replaces the earlier “flat file vs flat table delta review” pattern (which would have needed `raw_inventory_rows`).

## Target schema reference (Sri workbook)

The workbook `full_schema_all_tables.xlsx` (repo root) appears to be the intended *target* schema contract.

Key implications from the workbook:

- Many entities are **project-scoped**:
  - `sites.project_id`
  - `assets.project_id`
  - `circuits.project_id`
  - `taxonomy_towers.project_id`
  - `name_mappings.project_id`
- `org_id` / `customer_id` still exist at the `projects` level, but downstream tables often only reference `project_id`.
- The workbook does **not** include lineage/cost domains (`source_systems`, ingestion tables, `cost_line_items`, etc.). Treat those as *out of scope* unless Sri explicitly wants them.

## Goals

- Define a repeatable, idempotent **fan-out load** from master → normalized schema.
- Make column mapping explicit: master columns → target tables/columns.
- Decide upsert keys so loads can be re-run safely.
- Decide where **validation** state lives in the normalized schema.

## Non-goals

- Writing the migration scripts / stored procedures.
- Changing production/server runtime or touching remote data.
- Re-introducing file-driven delta review (unless explicitly requested later).

## Source surfaces (today)

Costeye2 currently has these “master-ish” sources:

1) `freeman_master_db` (flat, refreshed from CSV; preserves `validated` / `address_validated` / `modified_*`)
2) Overlay/edit tables (ex: `site_details`, `audit_log`)
3) Transitional normalized tables created by scripts (ex: `asset_inventory`, `product_models`, taxonomy tables, `contracts`)

Sri Sir’s pseudocode assumes a curated **source view** like:

- `master.clean_inventory` (one row per “inventory thing” with enough columns to populate all target tables)

If that view does not exist yet, define it first (even if it’s just a documented contract).

## Canonical upsert keys (must decide up front)

Pick deterministic keys for each target table. Recommended defaults for Costeye2:

- `projects`: `UNIQUE (org_id, project_name)` (or a dedicated external project key)
- `holding_companies` (Sri workbook): `UNIQUE (holding_company_name)` (or name+region when names collide)
- `customers` (Sri workbook): `UNIQUE (customer_name)` (or `UNIQUE (holding_company_id, customer_name)` if holding company is always present)
- `sites` (Sri workbook): `UNIQUE (project_id, facility_name)` (plus `site_external_refs` for stable external IDs when available)
- `addresses` (Sri workbook): `UNIQUE (normalized_key)` (note: workbook does not scope addresses by `org_id`)
- `site_locations`: `UNIQUE (site_id, location_key)`
- `taxonomy_towers` (Sri workbook): `UNIQUE (project_id, tower_name)`
- `name_mappings` (Sri workbook): `UNIQUE (project_id, raw_asset_text)`
- `assets` (Sri workbook): prefer `UNIQUE (project_id, legacy_row_id)`; fall back to `UNIQUE (project_id, serial_number)` only if serial quality is high

Note:

- The workbook does not include explicit unique constraints; the above are required for safe idempotent upserts.
- If we later add `org_id` to downstream tables, update these keys accordingly.

## Validation: where it lives (decision point)

Sri Sir flagged only one necessary addition: **Validated**.

Recommended approach:

- Store validation state at the **asset** level (overall), not per extension table.
- Represent it as `assets.validation_status` + `assets.validated_at` + `assets.validated_by`.
- Map legacy fields:
  - `freeman_master_db.validated` → `assets.validation_status = 'validated'` (else `'not_started'`/`NULL`)
  - `freeman_master_db.modified_by`/`modified_at` → `assets.updated_by`/`updated_at` (and `validated_by`/`validated_at` when status is validated)

If stakeholders require per-device-type validation, add a separate `asset_validations` table keyed by `(asset_id, validation_scope)` instead of duplicating columns across every `asset_*` extension table.

## The “clean_inventory” source contract (what the fan-out loader needs)

Regardless of how it’s implemented (table vs view), the fan-out loader needs a stable set of fields.

Minimum recommended columns:

### Governance scope

- `project_id` (or `project_name`) (required for workbook-scoped tables like `sites`/`assets`/`circuits`)
- `org_name` / `org_id` (optional; can be derived by joining `projects`)
- `customer_name` / `customer_id` (optional; can be derived by joining `projects`)
- `holding_company_name` (nullable)

### Site + address

- `facility_name` (required)
- `site_name` (nullable)
- `site_type` (nullable)
- `ownership_type` (nullable)
- `transformation_state` (nullable)
- `external_site_id` (nullable)
- `street_line1` / `street_line2` / `city` / `state` / `zip_code` / `country` (nullable depending on source completeness)
- `normalized_address_key` (required if you want deterministic address upserts)
- `location_key` (required; deterministic location key)
- `is_primary_location` (bool; optional)
- `address_validated` (bool; optional)

### Inventory (asset) identity + classification

- `legacy_row_id` (recommended; ex: `freeman_master_db.Unique_ID`)
- `asset_type` (switch/router/wifi/…)
- `vendor_name` / `make` / `model` / `serial_number` (nullable)
- `raw_asset_text` (optional; for name mapping)
- `model_key` (optional; if model resolution already exists)
- taxonomy: `tower_name` / `category_name` / `sub_category_name` (optional; either raw strings or resolved IDs)

### Asset location within a site (optional)

- building/floor/rack labels if you intend to populate `buildings`/`floors`/`racks`

### Validation + audit metadata

- `validation_status` or `validated_flag`
- `validated_at` / `validated_by` (optional)
- `updated_at` / `updated_by` (optional; actor identity)

## Target table mapping (by domain)

Below is the *mapping checklist* you should fill out with the real source column names.

### Domain 1 — Governance

1) `orgs`
- Source: constant “this deployment org” (single-tenant) or derived from master
- Map: `org_name`, `org_type`, `industry`, etc.

2) `holding_companies` (optional)
- Source: `holding_company_name`, `holding_company_type`, `region`

3) `customers`
- Source: `customer_name`, `industry`, `customer_segment`, `vertical_classification`, `revenue_band`
- FK: resolve `holding_company_id` by name (optional)

4) `projects`
- Source: `project_name`, `status`, `created_by`

5) `project_plans` / `project_plan_tasks` / `projects_ai` (optional)
- Source: **not present** in most inventory masters today → treat as manual/app-entered rows unless master actually contains plan/task fields.

### Domain 2 — Physical infrastructure

1) `addresses`
- Source: address components + `normalized_key`
- Rule: compute `normalized_key` deterministically if not provided

2) `sites`
- Source: `facility_name` + optional descriptive fields
- Consider: add `site_external_refs` rows when stable external IDs exist

3) `site_locations`
- Source: `(site_id, address_id, location_key)` + `is_primary`, `address_validated`
- Rule: `location_key` must be deterministic (same raw address → same key)

4) `site_location_aliases` (optional)
- Source: raw/observed address text variants (often from ingestion)
- If we’re not doing file ingestion, this may be sparse unless master retains raw variants.

### Domain 3 — Assets/inventory

1) `product_models` + `name_mappings` + taxonomy tables
- Source: either an existing normalized catalog (preferred) or derive from master strings
- Rule: keep them `org_id` scoped (Costeye2 convention)

2) `assets`
- Source: identity (`legacy_row_id`/serial), classification, site attachment
- Validation: map master validated fields here (asset-level)

3) Extension tables (`asset_switch`, `asset_router`, …)
- Source: only when the master contains those attributes
- Rule: keep extension loads strictly `1:1` with assets (`asset_id` PK+FK)

### Domain 4 — Connectivity

- `circuits`, `circuit_endpoints`, `asset_interfaces`, `network_links`
- Only populate if master contains circuit/interface/topology details; otherwise defer.

### Domain 5 — Commercials

- `contracts` / `contract_coverage`
  - Source: contract master data (may live in separate master tables)
- `cost_line_items`
  - Source: invoices/spend facts (may live in separate master tables)
  - Enforce scope exclusivity (exactly one of asset/circuit/site/etc. unless overhead)

## Run structure (recommended)

Even if implemented in SQL, treat the load as a tracked “run”:

1) Start run (insert `load_run` / `ingestion_runs` row; record who/when)
2) For each source row:
   - Resolve/insert dimension rows (holding_company → customer → site/address/location → taxonomy/model)
   - Upsert asset + extensions
   - Insert facts (costs/contracts) if applicable
   - Record lineage/audit (optional)
3) Mark run success/failure

If the master supports it, use `processed_flag` or a `(source_row_hash, last_loaded_at)` pattern for incremental repeatability.

## Cutover checklist

1) Run the fan-out load repeatedly while master is still receiving updates (validate idempotency).
2) Reconcile totals:
   - counts by facility/site/type/tower/vendor
   - spot-check a handful of known `Unique_ID` rows end-to-end
3) Freeze master ingestion (“no more incoming data”).
4) Run final load + reconcile again.
5) Flip the app to read/write against the new schema.
6) Keep the old master tables read-only for a rollback window.
