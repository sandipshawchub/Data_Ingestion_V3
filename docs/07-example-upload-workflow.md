# Example Upload Workflow

A concrete walkthrough of what happens when a user uploads a file containing network assets.

---

## The File

The user uploads `site_assets_batch1.xlsx` with the following rows:

| customer_name | org_name | facility_name | street_line1 | city | country | asset_type | make | model | serial_number | legacy_row_id | port_count | l3_switch |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Enterprise Solutions Ltd | Enterprise IT Division | Chicago HQ | 123 Main St | Chicago | USA | switch | Cisco | Catalyst 9300 | SN-001 | ROW-001 | 48 | true |
| Enterprise Solutions Ltd | Enterprise IT Division | Chicago HQ | 123 Main St | Chicago | USA | router | Juniper | MX204 | SN-002 | ROW-002 | | |
| Enterprise Solutions Ltd | Enterprise IT Division | Dallas DC | 456 Oak Ave | Dallas | USA | switch | Cisco | Catalyst 9200 | SN-003 | ROW-003 | 24 | false |
| | | Austin Office | 789 Pine Rd | Austin | USA | wifi | Cisco | Catalyst 9120 | SN-004 | ROW-004 | | |

Notes on the file:
- Rows 1–3 have `customer_name` and `org_name` but no `project_id`, `org_id`, or `customer_id`
- Row 4 has no customer, org, or project reference at all
- `legacy_row_id` is the preferred asset upsert key (see [05-ingestion-validation.md](05-ingestion-validation.md))

---

## Step 1 — User Actions in Streamlit

1. User uploads `site_assets_batch1.xlsx`
2. Streamlit parses the file and shows a column mapping UI. The user maps each file column to a schema column:

| File Column | Maps To | Notes |
|---|---|---|
| customer_name | *(resolution hint)* | Used to look up `customer_id` — not a schema column |
| org_name | *(resolution hint)* | Used to look up `org_id` — not a schema column |
| facility_name | `sites.facility_name` | |
| street_line1 | `addresses.street_line1` | |
| city | `addresses.city` | |
| country | `addresses.country` | |
| asset_type | `assets.asset_type` | |
| make | `assets.make` | |
| model | `assets.model` | |
| serial_number | `assets.serial_number` | |
| legacy_row_id | `assets.legacy_row_id` | Primary upsert key for assets |
| port_count | `asset_switch.port_count` | |
| l3_switch | `asset_switch.l3_switch` | |

3. User confirms the mapping and clicks Submit → file is sent to `POST /upload/ingest`

---

## Step 2 — Backend: Parse

Backend parses the Excel file into 4 row objects.

---

## Step 3 — Backend: Project Resolution

### Rows 1, 2, 3

These rows carry `customer_name` and `org_name` as name-based hints, but no `project_id`, `org_id`, or `customer_id`.

The backend first resolves names to IDs, then applies the resolution rule:

```
customer_name "Enterprise Solutions Ltd"
  → DB lookup on customers.customer_name → customer_id = 1

org_name "Enterprise IT Division"
  → DB lookup on orgs WHERE customer_id = 1 AND org_name = "Enterprise IT Division"
  → org_id = 1
```

Resolution rule applied: **Rule 2** — row has `org_id`, no `project_id`

```
DB lookup: SELECT * FROM projects WHERE org_id = 1
→ Found: [{ project_id: 1, project_name: "Network Modernization 2026" }]
→ Only one result → auto-selected: project_id = 1
```

If multiple projects had existed, Streamlit would prompt the user to select one (or create new).

---

### Row 4

Row 4 has no `customer_name`, `org_name`, `customer_id`, `org_id`, or `project_id`.

Resolution rule applied: **Rule 5 — REJECT**

```
Row 4: Austin Office / wifi / Cisco Catalyst 9120
→ No project scope can be determined
→ Flagged as ERROR: "project_id cannot be resolved — no customer, org, or project reference provided"
```

Row 4 is excluded from all further processing.

---

## Step 4 — Backend: Target Table Determination (Rows 1, 2, 3)

The backend inspects which schema columns are present to determine which tables each row targets:

| Row | asset_type | Tables Targeted |
|---|---|---|
| 1 | switch | addresses, sites, site_locations, assets, asset_switch |
| 2 | router | addresses, sites, site_locations, assets *(no router-specific columns in file)* |
| 3 | switch | addresses, sites, site_locations, assets, asset_switch |

---

## Step 5 — Backend: Mandatory Column Validation

Each row is checked against the mandatory fields of each targeted table (see [03-table-reference.md](03-table-reference.md)):

| Table | Mandatory Column(s) | Rows 1–3 Status |
|---|---|---|
| addresses | none (no NOT NULL in DDL) | Pass |
| sites | facility_name | Pass — all rows have it |
| site_locations | location_key | Pass — computed from address |
| assets | none beyond PK (project_id logically required) | Pass — project_id resolved in Step 3 |
| asset_switch | asset_id (PK+FK only) | Pass |

All 3 rows pass mandatory column checks.

---

## Step 6 — Backend: Batch Processing (Dependency Order)

Rows are processed in the order defined in [05-ingestion-validation.md](05-ingestion-validation.md):

```
① addresses
   Compute normalized_key deterministically:
   → "123 Main St, Chicago, USA"  → normalized_key = "123-main-st-chicago-usa"
   → "456 Oak Ave, Dallas, USA"   → normalized_key = "456-oak-ave-dallas-usa"

   UPSERT on normalized_key (UNIQUE constraint in DDL):
   → "123-main-st-chicago-usa" → new → address_id = 10
   → "456-oak-ave-dallas-usa"  → new → address_id = 11

② sites
   UPSERT on (project_id, facility_name):
   → (1, "Chicago HQ") → already exists → site_id = 5, no change
   → (1, "Dallas DC")  → new → site_id = 6 inserted

③ site_locations
   Compute location_key from (site_id, address_id):
   → (site_id=5, address_id=10) → location_key = "site-5-addr-10" → new → site_location_id = 20
   → (site_id=6, address_id=11) → location_key = "site-6-addr-11" → new → site_location_id = 21

④ assets
   UPSERT on (project_id, legacy_row_id) — preferred key:
   → (1, "ROW-001") → new → asset_id = 101
   → (1, "ROW-002") → new → asset_id = 102
   → (1, "ROW-003") → new → asset_id = 103

⑤ asset_switch
   Only for rows where asset_type = "switch" AND switch-specific columns are present:
   → asset_id = 101: INSERT (port_count=48, l3_switch=true)
   → asset_id = 103: INSERT (port_count=24, l3_switch=false)

   Row 2 (asset_type = "router"): no router-specific columns in file
   → asset_router row is NOT inserted
```

---

## Step 7 — Backend: Response

```json
{
  "run_id": "run-20260318-001",
  "status": "partial",
  "total_rows": 4,
  "inserted": 7,
  "upserted": 1,
  "skipped": 1,
  "errors": [
    {
      "row": 4,
      "reason": "project_id cannot be resolved — no customer, org, or project reference provided"
    }
  ]
}
```

Breakdown of counts:
- inserted = 7: address×2, site×1 (Dallas DC), site_location×2, asset×3, asset_switch×2 — minus the Chicago site which was upserted
- upserted = 1: Chicago HQ site already existed → updated in place
- skipped = 1: Row 4 rejected at project resolution

---

## Step 8 — Streamlit Displays Results

- Summary banner: 7 inserted, 1 upserted, 1 skipped, 5 tables affected
- **Visual table impact breakdown** grouped by domain — each touched table shown as a card with insert/upsert counts and sample data:
  - 📍 Physical Infrastructure: Addresses (2 new), Sites (1 new, 1 updated), Site Locations (2 new)
  - 💻 Assets: Assets (3 new), Switch Details (2 new)
- Row-level error for Row 4 with reason
- Option to rollback the run

---

## Full Row Outcome Summary

| File Row | Project Resolution | Validation | Tables Written | Outcome |
|---|---|---|---|---|
| 1 — Chicago switch | Rule 2 → project_id = 1 | Pass | addresses, sites (upsert), site_locations, assets, asset_switch | Inserted |
| 2 — Chicago router | Rule 2 → project_id = 1 | Pass | addresses (upsert), sites (upsert), site_locations (upsert), assets | Inserted |
| 3 — Dallas switch | Rule 2 → project_id = 1 | Pass | addresses, sites, site_locations, assets, asset_switch | Inserted |
| 4 — Austin wifi | Rule 5 → REJECT | Not reached | None | Rejected |

---

## Key Takeaways

- A single file row can write to multiple tables simultaneously
- Project resolution happens before validation — rejected rows never reach the validation step
- Name-based hints (`customer_name`, `org_name`) are resolved to IDs before applying the resolution rules
- The preferred asset upsert key is `(project_id, legacy_row_id)` — always include `legacy_row_id` in uploads
- Extension tables are only written when the file contains columns specific to that asset type
- Re-uploading the same file is safe — existing records are upserted, not duplicated

---

---

# Scenario 2 — Adding a New Project

What happens when the uploaded file references an org that exists, but the project does not yet exist in the database.

---

## The File

The user uploads `new_project_assets.xlsx`:

| customer_name | org_name | project_name | facility_name | street_line1 | city | country | asset_type | make | model | serial_number | legacy_row_id |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Enterprise Solutions Ltd | Enterprise IT Division | Cloud Migration 2026 | Seattle HQ | 900 Pine St | Seattle | USA | router | Cisco | ASR 1001 | SN-010 | ROW-010 |
| Enterprise Solutions Ltd | Enterprise IT Division | Cloud Migration 2026 | Seattle HQ | 900 Pine St | Seattle | USA | switch | Arista | 7050X | SN-011 | ROW-011 |

Notes:
- Both rows reference `project_name = "Cloud Migration 2026"` — this project does not exist yet
- `org_name = "Enterprise IT Division"` exists (org_id = 1)
- `project_name` is included as a hint for project creation

---

## Step 1 — User Actions in Streamlit

Column mapping:

| File Column | Maps To | Notes |
|---|---|---|
| customer_name | *(resolution hint)* | Resolves to customer_id |
| org_name | *(resolution hint)* | Resolves to org_id |
| project_name | *(resolution hint)* | Used to find or create the project |
| facility_name | `sites.facility_name` | |
| street_line1 | `addresses.street_line1` | |
| city | `addresses.city` | |
| country | `addresses.country` | |
| asset_type | `assets.asset_type` | |
| make | `assets.make` | |
| model | `assets.model` | |
| serial_number | `assets.serial_number` | |
| legacy_row_id | `assets.legacy_row_id` | Primary upsert key for assets |

---

## Step 2 — Backend: Project Resolution

Resolution rule applied: **Rule 2** — rows have `org_id`, no `project_id`

```
customer_name "Enterprise Solutions Ltd"
  → DB lookup → customer_id = 1

org_name "Enterprise IT Division"
  → DB lookup on orgs WHERE customer_id = 1 → org_id = 1

project_name "Cloud Migration 2026"
  → DB lookup: SELECT * FROM projects WHERE org_id = 1 AND project_name = "Cloud Migration 2026"
  → NOT FOUND
```

Since the project does not exist, Streamlit prompts the user:

```
┌─────────────────────────────────────────────────────────┐
│  Project not found: "Cloud Migration 2026"              │
│  Org: Enterprise IT Division                            │
│                                                         │
│  Would you like to create this project?                 │
│                                                         │
│  Project Name:  [Cloud Migration 2026        ]          │
│  Status:        [active                      ]          │
│  Created By:    [user@example.com            ]          │
│                                                         │
│  [ Cancel ]                    [ Create Project ]       │
└─────────────────────────────────────────────────────────┘
```

User clicks **Create Project**.

---

## Step 3 — Backend: Project Staged for Atomic Creation

Because `projects` must exist before any project-scoped table can be written, the project is staged in session state when the user confirms it in Step 3b. It is inserted into the database as the first operation inside the ingest transaction — before addresses, sites, or assets:

```
-- First operation inside the ingest transaction:
INSERT INTO projects (org_id, customer_id, project_name, status)
VALUES (1, 1, 'Cloud Migration 2026', 'active')
→ project_id = 3
```

All subsequent rows in this batch now use `project_id = 3`. If the ingest fails for any reason, this insert is rolled back along with everything else.

---

## Step 4 — Target Table Determination

| Row | asset_type | Tables Targeted |
|---|---|---|
| 1 | router | addresses, sites, site_locations, assets *(no router-specific columns in file)* |
| 2 | switch | addresses, sites, site_locations, assets *(no switch-specific columns in file)* |

---

## Step 5 — Mandatory Column Validation

| Table | Mandatory Column(s) | Status |
|---|---|---|
| addresses | none (no NOT NULL in DDL) | Pass |
| sites | facility_name | Pass |
| site_locations | location_key | Pass — computed |
| assets | none beyond PK (project_id logically required) | Pass — project_id = 3 |

---

## Step 6 — Batch Processing (Dependency Order)

```
① projects  ← inserted first (Step 3 above)
   → project_id = 3

② addresses
   → "900 Pine St, Seattle, USA" → normalized_key = "900-pine-st-seattle-usa"
   → new → address_id = 12

③ sites
   → UPSERT on (project_id=3, facility_name="Seattle HQ")
   → new → site_id = 7

④ site_locations
   → (site_id=7, address_id=12) → location_key = "site-7-addr-12"
   → new → site_location_id = 22

⑤ assets
   → (project_id=3, legacy_row_id="ROW-010") → new → asset_id = 104
   → (project_id=3, legacy_row_id="ROW-011") → new → asset_id = 105

⑥ asset extension tables
   → No router-specific or switch-specific columns in file
   → No extension rows inserted
```

---

## Step 7 — Backend: Response

```json
{
  "run_id": "run-20260318-002",
  "status": "completed",
  "total_rows": 2,
  "inserted": 6,
  "upserted": 0,
  "skipped": 0,
  "errors": []
}
```

Breakdown:
- inserted = 6: project×1, address×1, site×1, site_location×1, asset×2

---

## Full Row Outcome Summary

| File Row | Project Resolution | Validation | Tables Written | Outcome |
|---|---|---|---|---|
| 1 — Seattle router | Rule 2 → project created (id=3) | Pass | projects (new), addresses, sites, site_locations, assets | Inserted |
| 2 — Seattle switch | Rule 2 → project_id = 3 (reused) | Pass | addresses (upsert), sites (upsert), site_locations (upsert), assets | Inserted |

---

## Key Difference vs Scenario 1

| Aspect | Scenario 1 | Scenario 2 |
|---|---|---|
| Project exists? | Yes — auto-selected | No — user prompted to create |
| Project insert timing | Not needed | Before all other inserts |
| User interaction required? | Only if multiple projects found | Always — to confirm project creation |
| Batch order change? | Standard order | `projects` inserted first, then standard order |
