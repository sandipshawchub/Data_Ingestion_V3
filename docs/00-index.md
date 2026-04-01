# Database Documentation — Index

This folder contains the full documentation for the PostgreSQL relational database used in the Data Ingestion project.

## Files

| File | Contents |
|---|---|
| [01-database-setup.md](01-database-setup.md) | How the database was created — DDL conventions, constraints, indexes, seed data |
| [02-dependency-tree.md](02-dependency-tree.md) | Full entity dependency tree and domain groupings |
| [03-table-reference.md](03-table-reference.md) | All 34 tables — columns, types, constraints, foreign keys |
| [04-project-resolution.md](04-project-resolution.md) | How to resolve `project_id` before inserting any project-scoped row |
| [05-ingestion-validation.md](05-ingestion-validation.md) | Validation rules, batch processing order, upsert/idempotency keys |
| [06-upload-interface.md](06-upload-interface.md) | Upload interface spec — Streamlit frontend + FastAPI backend |
| [07-example-upload-workflow.md](07-example-upload-workflow.md) | End-to-end example: how a real file is processed step by step |
| [08-gaps-and-edge-cases.md](08-gaps-and-edge-cases.md) | Known gaps, edge cases, and failure scenarios across all layers |
| [09-column-type-profiles.md](09-column-type-profiles.md) | Per-column validation profiles for all 34 tables — expected types, formats, ranges, constrained values |

## Quick Reference — Dependency Chain

```
holding_companies → customers → orgs → projects
                                           ↓
                          sites → site_locations → buildings → floors → racks
                                                                           ↓
                                                                        assets → asset-type tables
                          circuits
                          taxonomy_towers → taxonomy_categories → taxonomy_sub_categories
                          name_mappings
```

> Everything from `sites` downward requires a resolved `project_id`. See [04-project-resolution.md](04-project-resolution.md).
