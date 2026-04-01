# Table Reference

All 34 tables with columns, types, constraints, and foreign key dependencies.
Column names match the DDL in `database/init.sql` exactly (all lowercase).

> Mandatory = required for a row to be eligible for ingestion (NOT NULL in DDL or logically required).
> FK columns that are nullable in the DDL are marked as such.

---

## Domain 1 — Governance

### holding_companies

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| holding_company_id | SERIAL | PK | Yes | — |
| holding_company_name | VARCHAR(255) | NOT NULL, UNIQUE | Yes | — |
| holding_company_type | VARCHAR(100) | — | No | — |
| type | VARCHAR(100) | — | No | — |
| region | VARCHAR(100) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

---

### billing_profiles

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| billing_profile_id | SERIAL | PK | Yes | — |
| default_currency | VARCHAR(10) | DEFAULT 'USD' | No | — |
| payment_terms | VARCHAR(100) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

---

### customers

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| customer_id | SERIAL | PK | Yes | — |
| holding_company_id | INTEGER | FK, nullable | No | → holding_companies |
| customer_name | VARCHAR(255) | NOT NULL | Yes | — |
| industry | VARCHAR(100) | — | No | — |
| customer_segment | VARCHAR(100) | — | No | — |
| vertical_classification | VARCHAR(100) | — | No | — |
| revenue_band | VARCHAR(50) | — | No | — |
| billing_profile_id | INTEGER | FK, nullable | No | → billing_profiles |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

---

### orgs

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| org_id | SERIAL | PK | Yes | — |
| customer_id | INTEGER | FK, nullable | No* | → customers |
| org_name | VARCHAR(255) | NOT NULL | Yes | — |
| org_type | VARCHAR(100) | — | No | — |
| fcc_frn | VARCHAR(50) | — | No | — |
| regulatory_id | VARCHAR(100) | — | No | — |
| country | VARCHAR(100) | — | No | — |
| region | VARCHAR(100) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

*Nullable in DDL but logically required for org to be meaningful.

---

### projects

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| project_id | SERIAL | PK | Yes | — |
| org_id | INTEGER | FK, nullable | No* | → orgs |
| customer_id | INTEGER | FK, nullable | No* | → customers |
| project_name | VARCHAR(255) | NOT NULL | Yes | — |
| status | VARCHAR(50) | DEFAULT 'active' | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| created_by | VARCHAR(255) | — | No | — |

*Nullable in DDL but logically required for project scoping.

---

### project_plan

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| project_plan_id | SERIAL | PK | Yes | — |
| project_task | VARCHAR(500) | — | No | — |
| task_start_date | DATE | — | No | — |
| task_end_date | DATE | — | No | — |
| task_complete_percentage | INTEGER | DEFAULT 0 | No | — |
| rag_status | VARCHAR(20) | — | No | — |
| task_owner | VARCHAR(255) | — | No | — |

---

### projects_ai

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| project_ai_id | SERIAL | PK | Yes | — |
| project_id | INTEGER | FK, nullable | No | → projects |
| project_objectives | TEXT | — | No | — |
| project_manager_name | VARCHAR(255) | — | No | — |
| project_plan_id | INTEGER | FK, nullable | No | → project_plan |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| created_by | VARCHAR(255) | — | No | — |

---

## Domain 2 — Physical Infrastructure

### addresses

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| address_id | SERIAL | PK | Yes | — |
| street_line1 | VARCHAR(255) | — | No | — |
| street_line2 | VARCHAR(255) | — | No | — |
| city | VARCHAR(100) | — | No | — |
| state | VARCHAR(100) | — | No | — |
| zip_code | VARCHAR(20) | — | No | — |
| country | VARCHAR(100) | — | No | — |
| geo_latitude | DECIMAL(10,8) | — | No | — |
| geo_longitude | DECIMAL(11,8) | — | No | — |
| normalized_key | VARCHAR(500) | UNIQUE | No* | — |
| validation_score | DECIMAL(3,2) | — | No | — |
| validated_at | TIMESTAMP | — | No | — |
| validated_by | VARCHAR(255) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

*No columns are NOT NULL in DDL. `normalized_key` is the deduplication key via UNIQUE constraint.

---

### sites

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| site_id | SERIAL | PK | Yes | — |
| project_id | INTEGER | FK, nullable | No* | → projects |
| external_site_id | VARCHAR(100) | — | No | — |
| facility_name | VARCHAR(255) | NOT NULL | Yes | — |
| site_name | VARCHAR(255) | — | No | — |
| site_type | VARCHAR(100) | — | No | — |
| ownership_type | VARCHAR(100) | — | No | — |
| transformation_state | VARCHAR(100) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| updated_by | VARCHAR(255) | — | No | — |
| validated_by | VARCHAR(255) | — | No | — |

*Nullable in DDL but logically required — project_id must be resolved before inserting.

---

### site_locations

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| site_location_id | SERIAL | PK | Yes | — |
| site_id | INTEGER | FK, nullable | No* | → sites |
| address_id | INTEGER | FK, nullable | No* | → addresses |
| location_key | VARCHAR(255) | NOT NULL | Yes | — |
| address_validated | BOOLEAN | DEFAULT FALSE | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| updated_by | VARCHAR(255) | — | No | — |

*Nullable in DDL but logically required.

> Note: `is_primary` was removed from this table. A site can have multiple addresses — all are treated equally via separate `site_locations` rows.

---

### buildings

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| building_id | SERIAL | PK | Yes | — |
| site_location_id | INTEGER | FK, nullable | No* | → site_locations |
| building_label | VARCHAR(100) | — | No | — |
| floor_count | INTEGER | — | No | — |
| total_area_sqft | DECIMAL(10,2) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

---

### floors

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| floor_id | SERIAL | PK | Yes | — |
| building_id | INTEGER | FK, nullable | No* | → buildings |
| floor_number | INTEGER | — | No | — |
| usable_area_sqft | DECIMAL(10,2) | — | No | — |

---

### racks

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| rack_id | SERIAL | PK | Yes | — |
| floor_id | INTEGER | FK, nullable | No* | → floors |
| rack_label | VARCHAR(100) | — | No | — |
| rack_type | VARCHAR(100) | — | No | — |
| power_capacity_kw | DECIMAL(8,2) | — | No | — |
| cooling_system_type | VARCHAR(100) | — | No | — |

---

## Domain 3 — Product Catalog & Taxonomy

### product_models

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| model_key | VARCHAR(255) | PK (natural key, not SERIAL) | Yes | — |
| vendor | VARCHAR(100) | — | No | — |
| product_family | VARCHAR(100) | — | No | — |
| model | VARCHAR(100) | — | No | — |
| canonical_name | VARCHAR(255) | — | No | — |
| os_family | VARCHAR(100) | — | No | — |
| end_of_sale_date | DATE | — | No | — |
| end_of_support_date | DATE | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

---

### taxonomy_towers

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| tower_id | SERIAL | PK | Yes | — |
| project_id | INTEGER | FK, nullable | No* | → projects |
| tower_name | VARCHAR(255) | NOT NULL | Yes | — |

---

### taxonomy_categories

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| category_id | SERIAL | PK | Yes | — |
| tower_id | INTEGER | FK, nullable | No* | → taxonomy_towers |
| category_name | VARCHAR(255) | NOT NULL | Yes | — |

---

### taxonomy_sub_categories

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| sub_category_id | SERIAL | PK | Yes | — |
| category_id | INTEGER | FK, nullable | No* | → taxonomy_categories |
| sub_category_name | VARCHAR(255) | NOT NULL | Yes | — |

---

### name_mappings

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| project_id | INTEGER | PK (composite), FK | Yes | → projects |
| raw_asset_text | VARCHAR(500) | PK (composite) | Yes | — |
| normalized_text | VARCHAR(500) | — | No | — |
| model_key | VARCHAR(255) | FK, nullable | No | → product_models |
| confidence | DECIMAL(3,2) | — | No | — |
| notes | TEXT | — | No | — |

---

## Domain 4 — Assets (Core)

### assets

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | SERIAL | PK | Yes | — |
| project_id | INTEGER | FK, nullable | No* | → projects |
| site_id | INTEGER | FK, nullable | No | → sites |
| site_location_id | INTEGER | FK, nullable | No | → site_locations |
| rack_id | INTEGER | FK, nullable | No | → racks |
| legacy_row_id | VARCHAR(100) | — | No | — |
| tower_id | INTEGER | FK, nullable | No | → taxonomy_towers |
| category_id | INTEGER | FK, nullable | No | → taxonomy_categories |
| sub_category_id | INTEGER | FK, nullable | No | → taxonomy_sub_categories |
| asset_type | VARCHAR(100) | — | No* | — |
| vendor_name | VARCHAR(100) | — | No | — |
| make | VARCHAR(100) | — | No | — |
| model | VARCHAR(100) | — | No | — |
| model_key | VARCHAR(255) | FK, nullable | No | → product_models |
| serial_number | VARCHAR(100) | — | No | — |
| lifecycle_state | VARCHAR(50) | — | No | — |
| support_status | VARCHAR(50) | — | No | — |
| transformation_flag | BOOLEAN | DEFAULT FALSE | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| updated_by | VARCHAR(255) | — | No | — |

*No columns are NOT NULL in DDL beyond the PK. `project_id` and `asset_type` are logically required.

---

## Domain 5 — Asset Extensions

All extension tables: `asset_id` is both PK and FK → `assets`. All domain-specific columns are optional (no NOT NULL constraints beyond the PK).

### asset_switch

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| port_count | INTEGER | — | No | — |
| number_of_ports | INTEGER | — | No | — |
| l3_switch | BOOLEAN | — | No | — |
| managed_switch | BOOLEAN | — | No | — |
| slot_id | VARCHAR(50) | — | No | — |
| number_of_vlans | INTEGER | — | No | — |
| switch_placement | VARCHAR(100) | — | No | — |
| switching_capacity_gbps | DECIMAL(8,2) | — | No | — |
| firmware_version | VARCHAR(100) | — | No | — |

---

### asset_router

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| slot_id | VARCHAR(50) | — | No | — |
| protocols_configured | TEXT | — | No | — |
| routing_capacity_gbps | DECIMAL(8,2) | — | No | — |
| bgp_session_count | INTEGER | — | No | — |
| sdwan_support_flag | BOOLEAN | — | No | — |
| router_role | VARCHAR(100) | — | No | — |
| number_of_vrf | INTEGER | — | No | — |
| firmware_version | VARCHAR(100) | — | No | — |
| tunnels | INTEGER | — | No | — |

---

### asset_wifi

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| ssid | VARCHAR(100) | — | No | — |
| coverage_area_sqft | DECIMAL(10,2) | — | No | — |
| max_clients_supported | INTEGER | — | No | — |
| wifi_technology | VARCHAR(50) | — | No | — |
| wifi_type | VARCHAR(50) | — | No | — |
| mac_id | VARCHAR(50) | — | No | — |
| wips_enabled | BOOLEAN | — | No | — |
| coverage_area | VARCHAR(100) | — | No | — |
| firmware_version | VARCHAR(100) | — | No | — |

---

### asset_fwa

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| carrier_name | VARCHAR(100) | — | No | — |
| radio_sim_type | VARCHAR(50) | — | No | — |
| antenna_placement | VARCHAR(100) | — | No | — |
| antenna_type | VARCHAR(100) | — | No | — |
| frequency_band | VARCHAR(50) | — | No | — |
| radio_tower_id | VARCHAR(100) | — | No | — |
| number_of_wan_ports | INTEGER | — | No | — |
| number_lan_ports | INTEGER | — | No | — |
| wan_bandwidth | VARCHAR(50) | — | No | — |
| provider_managed | BOOLEAN | — | No | — |
| throughput_mbps | DECIMAL(8,2) | — | No | — |
| firmware_version | VARCHAR(100) | — | No | — |

---

### asset_security

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| appliance_type | VARCHAR(100) | — | No | — |
| appliance_category | VARCHAR(100) | — | No | — |
| inspection_throughput_gbps | DECIMAL(8,2) | — | No | — |
| license_expiry_date | DATE | — | No | — |
| firmware_version | VARCHAR(100) | — | No | — |

---

### asset_mobile

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| imei | VARCHAR(50) | — | No | — |
| meid | VARCHAR(50) | — | No | — |
| os_type | VARCHAR(50) | — | No | — |
| phone_no | VARCHAR(20) | — | No | — |
| sim_type | VARCHAR(50) | — | No | — |
| rate_plan | VARCHAR(100) | — | No | — |
| plan_billing_type | VARCHAR(50) | — | No | — |
| mdm_enrollment_flag | BOOLEAN | — | No | — |
| last_mdm_sync_date | DATE | — | No | — |

---

### asset_iot

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| connectivity_type | VARCHAR(100) | — | No | — |
| telemetry_frequency | VARCHAR(50) | — | No | — |
| edge_processing_flag | BOOLEAN | — | No | — |
| imei | VARCHAR(50) | — | No | — |
| meid | VARCHAR(50) | — | No | — |
| os_type | VARCHAR(50) | — | No | — |
| phone_no | VARCHAR(20) | — | No | — |
| sim_type | VARCHAR(50) | — | No | — |
| rate_plan | VARCHAR(100) | — | No | — |
| plan_billing_type | VARCHAR(50) | — | No | — |
| mdm_enrollment_flag | BOOLEAN | — | No | — |
| last_mdm_sync_date | DATE | — | No | — |

---

### asset_edge_compute

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| gpu_enabled_flag | BOOLEAN | — | No | — |
| inference_capacity | VARCHAR(100) | — | No | — |
| workload_type | VARCHAR(100) | — | No | — |
| cpu_type | VARCHAR(100) | — | No | — |
| memory_type | VARCHAR(100) | — | No | — |
| os_type | VARCHAR(50) | — | No | — |
| cloud_provider | VARCHAR(100) | — | No | — |

---

### das

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |
| number_of_radios | INTEGER | — | No | — |
| inference_capacity | VARCHAR(100) | — | No | — |
| mocn_radio | BOOLEAN | — | No | — |
| neutral_host | BOOLEAN | — | No | — |
| number_of_providers | INTEGER | — | No | — |
| provider_names | TEXT | — | No | — |

---

### device_generic

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| asset_id | INTEGER | PK + FK | Yes | → assets |

No additional columns — used as a catch-all for unclassified assets.

---

## Domain 6 — Connectivity

### asset_interfaces

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| interface_id | SERIAL | PK | Yes | — |
| asset_id | INTEGER | FK, nullable | No* | → assets |
| port_name | VARCHAR(100) | — | No | — |
| mac_address | VARCHAR(50) | — | No | — |
| mtu_size | INTEGER | — | No | — |
| admin_state | VARCHAR(20) | — | No | — |
| oper_state | VARCHAR(20) | — | No | — |
| speed_mbps | DECIMAL(8,2) | — | No | — |

---

### circuits

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| circuit_id | SERIAL | PK | Yes | — |
| project_id | INTEGER | FK, nullable | No* | → projects |
| provider_name | VARCHAR(100) | — | No | — |
| transport_type | VARCHAR(100) | — | No | — |
| bandwidth_mbps | DECIMAL(8,2) | — | No | — |
| upload_mbps | DECIMAL(8,2) | — | No | — |
| download_mbps | DECIMAL(8,2) | — | No | — |
| sla_class | VARCHAR(50) | — | No | — |
| status | VARCHAR(50) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

---

### circuit_endpoints

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| circuit_endpoint_id | SERIAL | PK | Yes | — |
| circuit_id | INTEGER | FK, nullable | No* | → circuits |
| site_location_id | INTEGER | FK, nullable | No | → site_locations |
| asset_id | INTEGER | FK, nullable | No | → assets |
| endpoint_role | VARCHAR(50) | — | No | — |

---

### network_links

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| link_id | SERIAL | PK | Yes | — |
| a_interface_id | INTEGER | FK, nullable | No* | → asset_interfaces |
| b_interface_id | INTEGER | FK, nullable | No* | → asset_interfaces |
| link_capacity_mbps | DECIMAL(8,2) | — | No | — |
| protocol_type | VARCHAR(50) | — | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

---

## Domain 7 — Ingestion Audit

### ingestion_runs

Tracks every upload run. Written at the start of `POST /upload/ingest` and updated when the async job completes. Not project-scoped — no FK dependencies.

| Column | Type | Constraint / Default | Mandatory | Dependency |
|---|---|---|---|---|
| run_id | VARCHAR(36) | PK (UUID) | Yes | — |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'processing' | Yes | — |
| total_rows | INTEGER | DEFAULT 0 | No | — |
| inserted | INTEGER | DEFAULT 0 | No | — |
| upserted | INTEGER | DEFAULT 0 | No | — |
| skipped | INTEGER | DEFAULT 0 | No | — |
| errors | JSONB | — | No | — |
| table_impact | JSONB | — | No | — |
| rollback_available | BOOLEAN | DEFAULT TRUE | No | — |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | No | — |

**`status` values:** `processing` → `completed` / `partial` / `failed` / `rolled_back`

**`errors`** — JSON array of row-level error objects:
```json
[{ "row": 3, "legacy_row_id": "ROW-001", "serial_number": null, "facility_name": "Chicago HQ", "reason": "..." }]
```

**`table_impact`** — JSON object keyed by table name, recording how many records were inserted/upserted per table and up to 5 sample records (ID fields stripped):
```json
{
  "assets":  { "icon": "💻", "inserted": 3, "upserted": 1, "samples": [...] },
  "sites":   { "icon": "🏭", "inserted": 2, "upserted": 0, "samples": [...] }
}
```
This powers the visual table impact breakdown shown on the Results page (Step 7).
