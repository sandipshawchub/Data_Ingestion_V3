# Database Setup

Source file: `database/init.sql`

## How to Run

The script creates all tables in one command. Since the project uses an existing PostgreSQL database (`DataIngestion`), run it as:

```bash
psql -U postgres -d DataIngestion -f database/init.sql
```

If you need to create a fresh database first, run without `-d`:

```bash
psql -U postgres -f database/init.sql
```

This will drop and recreate `asset_ingestion` (the default name in the script). To use your own database name, update the `DATABASE_URL` in `.env`.

**Alternative — Python one-liner (if `psql` is not on your PATH):**

```python
# Run from the project root with the venv activated
venv\Scripts\python -c "
import asyncio, asyncpg, re

async def main():
    conn = await asyncpg.connect('postgresql://postgres:YOUR_PASSWORD@localhost:5432/DataIngestion')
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

## Environment Configuration

Database credentials are read from `.env` at the project root:

```
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/DataIngestion
```

The `postgresql+asyncpg://` prefix is required — the plain `postgresql://` prefix will not work with the async SQLAlchemy driver.

## DDL Conventions

- All surrogate primary keys use `SERIAL` (PostgreSQL auto-increment integer sequence), except `product_models` which uses a `VARCHAR(255)` natural key (`model_key`).
- `name_mappings` uses a composite primary key: `(project_id, raw_asset_text)`.
- All `created_at` / `updated_at` columns default to `CURRENT_TIMESTAMP`.
- Column names are lowercase throughout (e.g. `l3_switch`, `rag_status`, `wips_enabled`, `sim_type`, `mocn_radio`, `cpu_type`, `appliance_category`, `number_of_vrf`). Uploads must map to these exact names.

## Unique Constraints

| Table | Unique Column(s) | Notes |
|---|---|---|
| holding_companies | holding_company_name | Enforced in DDL |
| addresses | normalized_key | Enforced in DDL — used as deduplication key |
| name_mappings | (project_id, raw_asset_text) | Composite PK acts as unique constraint |
| product_models | model_key | Natural PK — not SERIAL |
| sites | (project_id, facility_name) | Enforced in DDL — prevents duplicate sites per project |
| site_locations | (site_id, location_key) | Enforced in DDL — prevents duplicate locations per site |

## Check Constraints

| Table | Column | Allowed Values |
|---|---|---|
| projects | status | `'active'`, `'inactive'`, `'archived'`, `'draft'` |
| assets | asset_type | `'switch'`, `'router'`, `'wifi'`, `'fwa'`, `'security'`, `'mobile'`, `'iot'`, `'edge_compute'`, `'das'`, `'device_generic'` |

## Column Defaults

| Table | Column | Default |
|---|---|---|
| billing_profiles | default_currency | `'USD'` |
| projects | status | `'active'` |
| project_plan | task_complete_percentage | `0` |
| site_locations | address_validated | `FALSE` |
| assets | transformation_flag | `FALSE` |
| All tables | created_at / updated_at | `CURRENT_TIMESTAMP` |

## Performance Indexes

Created at the end of `init.sql`:

| Index Name | Table | Column(s) | Type |
|---|---|---|---|
| idx_assets_project_id | assets | project_id | Standard |
| idx_assets_site_id | assets | site_id | Standard |
| idx_assets_asset_type | assets | asset_type | Standard |
| idx_sites_project_id | sites | project_id | Standard |
| idx_site_locations_site_id | site_locations | site_id | Standard |
| idx_assets_project_legacy | assets | (project_id, legacy_row_id) | Partial UNIQUE — WHERE legacy_row_id IS NOT NULL |
| idx_assets_serial_number | assets | serial_number | Partial UNIQUE — WHERE serial_number IS NOT NULL |

## Domain Grouping (as defined in init.sql)

| Domain | Tables |
|---|---|
| 1 — Governance | holding_companies, billing_profiles, customers, orgs, projects, project_plan, projects_ai |
| 2 — Physical Infrastructure | addresses, sites, site_locations, buildings, floors, racks |
| 3 — Product Catalog & Taxonomy | product_models, taxonomy_towers, taxonomy_categories, taxonomy_sub_categories, name_mappings |
| 4 — Assets (Core) | assets |
| 5 — Asset Extensions | asset_switch, asset_router, asset_wifi, asset_fwa, asset_security, asset_mobile, asset_iot, asset_edge_compute, das, device_generic |
| 6 — Connectivity | asset_interfaces, circuits, circuit_endpoints, network_links |
| 7 — Ingestion Audit | ingestion_runs |

## Seed Data

`init.sql` inserts the following sample rows on initialization:

| Table | Rows Inserted |
|---|---|
| holding_companies | TechCorp Holdings (Technology, North America), Global Networks Inc (Telecommunications, Global) |
| billing_profiles | USD / Net 30, EUR / Net 45 |
| customers | Enterprise Solutions Ltd (linked to holding 1), Network Services Co (linked to holding 2) |
| orgs | Enterprise IT Division (USA), Network Operations (USA) |
| projects | Network Modernization 2026 (active), Infrastructure Upgrade (active) |
