# Dependency Tree

## Full Entity Hierarchy

```
holding_companies
  └── customers                      (holding_company_id → holding_companies)
        └── orgs                     (customer_id → customers)
              └── projects           (org_id → orgs, customer_id → customers)
                    │
                    ├── sites                      (project_id → projects)
                    │     └── site_locations        (site_id → sites, address_id → addresses)
                    │           └── buildings       (site_location_id → site_locations)
                    │                 └── floors    (building_id → buildings)
                    │                       └── racks (floor_id → floors)
                    │                             └── assets (rack_id → racks [optional])
                    │                                   └── asset-type tables (asset_id → assets)
                    │
                    ├── circuits                   (project_id → projects)
                    │     └── circuit_endpoints    (circuit_id → circuits)
                    │
                    ├── taxonomy_towers            (project_id → projects)
                    │     └── taxonomy_categories  (tower_id → taxonomy_towers)
                    │           └── taxonomy_sub_categories (category_id → taxonomy_categories)
                    │
                    └── name_mappings              (project_id → projects)
```

## Supporting / Reference Tables

These tables have no direct project scope but are referenced by project-scoped tables:

| Table | Referenced By | Via Column |
|---|---|---|
| addresses | site_locations | address_id |
| billing_profiles | customers | billing_profile_id |
| product_models | assets, name_mappings | model_key |
| asset_interfaces | network_links | a_interface_id, b_interface_id |

## Audit Table

| Table | Purpose |
|---|---|
| ingestion_runs | Tracks every upload run — status, row counts, per-table impact, rollback flag |

`ingestion_runs` is not project-scoped and has no FK dependencies. It is written to at the start of every `POST /upload/ingest` call and updated when the async job completes.

## Asset Extensions

All asset-type extension tables hang directly off `assets` via `asset_id` (PK + FK):

```
assets
  ├── asset_switch
  ├── asset_router
  ├── asset_wifi
  ├── asset_fwa
  ├── asset_security
  ├── asset_mobile
  ├── asset_iot
  ├── asset_edge_compute
  ├── das
  └── device_generic
```

Each asset row belongs to exactly one extension table based on its `asset_type`.

## Key Rule

> Everything from `sites` downward is project-scoped. A `project_id` must be resolved before any row in these tables can be inserted.
> See [04-project-resolution.md](04-project-resolution.md) for the full resolution logic.
