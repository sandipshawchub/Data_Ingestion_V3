# Column Type Profiles

Per-column validation profiles for all 33 tables. Used by the batch processor at parse time to detect suspicious values before ingestion — wrong column pastes, column shifts, unit mismatches, and format errors.

## How Profiles Are Used

After column mapping, every cell value is checked against its column's profile. A mismatch produces a **warning** (not a rejection) in the validation report:

```
Row N: value 'Rack-02' in column 'floor_number' looks unexpected
       (expected: integer 1–200) — possible column shift or data error
```

The user reviews warnings in the preview panel and decides whether to correct the file or proceed. Profile mismatches never block ingest on their own — they surface information.

## Profile Fields

| Field | Meaning |
|---|---|
| Base type | The fundamental data type expected |
| Format / pattern | Regex or description of expected format |
| Valid range | Min/max for numeric fields |
| Constrained values | Explicit allowed set, if applicable |
| Preserve as string | Never coerce to integer even if numeric-looking |
| Notes | Extra context |

---

## Domain 1 — Governance

### holding_companies

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| holding_company_name | string | free text | — | — | — | Required, unique |
| holding_company_type | string | free text | — | — | — | e.g. "Technology", "Telecommunications" |
| type | string | free text | — | — | — | Secondary type classifier |
| region | string | free text | — | — | — | e.g. "North America", "Global", "EMEA" |

---

### billing_profiles

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| default_currency | string | 3-letter ISO 4217 code | — | USD, EUR, GBP, AUD, CAD, JPY, … | — | Warn if not 3 uppercase letters |
| payment_terms | string | free text | — | — | — | e.g. "Net 30", "Net 45", "Due on receipt" |

---

### customers

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| customer_name | string | free text | — | — | — | Required |
| industry | string | free text | — | — | — | e.g. "Technology", "Healthcare" |
| customer_segment | string | free text | — | — | — | e.g. "Enterprise", "SMB", "Service Provider" |
| vertical_classification | string | free text | — | — | — | |
| revenue_band | string | free text | — | — | — | e.g. "< $1M", "$1M–$10M", "> $100M" |

---

### orgs

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| org_name | string | free text | — | — | — | Required |
| org_type | string | free text | — | — | — | e.g. "Business Unit", "Operations", "Subsidiary" |
| fcc_frn | string | `^\d{10}$` | — | — | Yes | 10-digit FCC Registration Number; preserve leading zeros |
| regulatory_id | string | free text | — | — | Yes | Preserve as string — may have leading zeros or dashes |
| country | string | free text or ISO 3166-1 alpha-2/3 | — | — | — | Warn if > 3 chars and not a recognisable country name |
| region | string | free text | — | — | — | |

---

### projects

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| project_name | string | free text | — | — | — | Required |
| status | string | lowercase | — | active, inactive, archived, draft | — | Warn if value not in constrained set |
| created_by | string | free text | — | — | — | Username or email |

---

### project_plan

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| project_task | string | free text | — | — | — | |
| task_start_date | date | ISO 8601 preferred | — | — | — | Warn on ambiguous formats |
| task_end_date | date | ISO 8601 preferred | — | — | — | Warn if end_date < start_date |
| task_complete_percentage | integer | numeric | 0–100 | — | — | Warn if outside 0–100 |
| rag_status | string | single letter or word | — | red, amber, green, R, A, G | — | Warn if not recognisable RAG value |
| task_owner | string | free text | — | — | — | |

---

### projects_ai

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| project_objectives | string | free text (long) | — | — | — | TEXT field — no length warning |
| project_manager_name | string | free text | — | — | — | |
| created_by | string | free text | — | — | — | |

---

## Domain 2 — Physical Infrastructure

### addresses

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| street_line1 | string | free text | — | — | — | |
| street_line2 | string | free text | — | — | — | |
| city | string | free text | — | — | — | |
| state | string | free text or 2-letter code | — | — | — | |
| zip_code | string | alphanumeric, may contain spaces/dashes | — | — | Yes | Preserve as string — leading zeros common (e.g. "01234") |
| country | string | free text or ISO 3166 | — | — | — | |
| geo_latitude | decimal | numeric | -90.0 to 90.0 | — | — | Warn if outside valid lat range |
| geo_longitude | decimal | numeric | -180.0 to 180.0 | — | — | Warn if outside valid lon range |
| validation_score | decimal | numeric | 0.00–1.00 | — | — | Warn if outside 0–1 |

---

### sites

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| external_site_id | string | free text | — | — | Yes | External system ID — preserve as string |
| facility_name | string | free text | — | — | — | Required |
| site_name | string | free text | — | — | — | |
| site_type | string | free text | — | — | — | e.g. "Data Centre", "Branch Office", "Warehouse" |
| ownership_type | string | free text | — | — | — | e.g. "Owned", "Leased", "Co-located" |
| transformation_state | string | free text | — | — | — | e.g. "Planned", "In Progress", "Complete" |
| updated_by | string | free text | — | — | — | |
| validated_by | string | free text | — | — | — | |

---

### site_locations

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| location_key | string | `^site-\d+-addr-(\d+\|null)$` | — | — | — | System-generated — warn if present in upload |
| is_primary | boolean | true/false, yes/no, 1/0 | — | — | — | |
| address_validated | boolean | true/false, yes/no, 1/0 | — | — | — | |
| updated_by | string | free text | — | — | — | |

---

### buildings

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| building_label | string | free text | — | — | — | e.g. "Building A", "HQ Main", "Block 3" |
| floor_count | integer | numeric | 1–200 | — | — | Warn if 0 or negative or > 200 |
| total_area_sqft | decimal | numeric, positive | 0–10,000,000 | — | — | Warn if negative |

---

### floors

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| floor_number | integer | numeric | -10 to 200 | — | — | Negative values valid for basement floors |
| usable_area_sqft | decimal | numeric, positive | 0–1,000,000 | — | — | Warn if negative |

---

### racks

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| rack_label | string | typically `[A-Z0-9\-]+` | — | — | — | e.g. "Rack-01", "R12", "A-03" — warn if looks like a floor number |
| rack_type | string | free text | — | — | — | e.g. "Open Frame", "Enclosed", "Wall Mount" |
| power_capacity_kw | decimal | numeric, positive | 0–100 | — | — | Warn if > 100 kW (unusually high for a single rack) |
| cooling_system_type | string | free text | — | — | — | e.g. "Air", "Liquid", "None" |

---

## Domain 3 — Product Catalog & Taxonomy

### product_models

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| model_key | string | free text, typically `vendor-model` | — | — | Yes | Natural PK — preserve exactly as provided |
| vendor | string | free text | — | — | — | e.g. "Cisco", "Juniper", "Aruba" |
| product_family | string | free text | — | — | — | e.g. "Catalyst", "MX Series" |
| model | string | free text | — | — | Yes | Model numbers may contain leading zeros or special chars |
| canonical_name | string | free text | — | — | — | |
| os_family | string | free text | — | — | — | e.g. "IOS-XE", "JunOS", "ArubaOS" |
| end_of_sale_date | date | ISO 8601 preferred | — | — | — | Warn if in the future (unusual) |
| end_of_support_date | date | ISO 8601 preferred | — | — | — | Warn if end_of_support < end_of_sale |

---

### taxonomy_towers / taxonomy_categories / taxonomy_sub_categories

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| tower_name | string | free text | — | — | — | Required |
| category_name | string | free text | — | — | — | Required |
| sub_category_name | string | free text | — | — | — | Required |

---

### name_mappings

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| raw_asset_text | string | free text | — | — | Yes | Preserve exactly — used as PK component |
| normalized_text | string | free text | — | — | — | |
| confidence | decimal | numeric | 0.00–1.00 | — | — | Warn if outside 0–1 |
| notes | string | free text (long) | — | — | — | |

---

## Domain 4 — Assets (Core)

### assets

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| legacy_row_id | string | alphanumeric | — | — | Yes | Preserve as string — may have leading zeros |
| asset_type | string | lowercase | — | switch, router, wifi, fwa, security, mobile, iot, edge_compute, das, device_generic | — | Warn if not in constrained set; triggers AI classification |
| vendor_name | string | free text | — | — | — | e.g. "Cisco", "Juniper" |
| make | string | free text | — | — | — | Often same as vendor_name |
| model | string | free text | — | — | Yes | Preserve as string |
| serial_number | string | alphanumeric, 4–30 chars | — | — | Yes | Preserve as string — leading zeros, dashes common |
| lifecycle_state | string | free text | — | active, end-of-life, decommissioned, planned, in-deployment | — | Warn if not recognisable |
| support_status | string | free text | — | supported, end-of-support, unknown | — | Warn if not recognisable |
| transformation_flag | boolean | true/false, yes/no, 1/0 | — | — | — | |
| updated_by | string | free text | — | — | — | |

---

## Domain 5 — Asset Extensions

### asset_switch

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| port_count | integer | numeric, positive | 1–1024 | — | — | Warn if > 1024 |
| number_of_ports | integer | numeric, positive | 1–1024 | — | — | Often same as port_count |
| l3_switch | boolean | true/false, yes/no, 1/0 | — | — | — | |
| managed_switch | boolean | true/false, yes/no, 1/0 | — | — | — | |
| slot_id | string | alphanumeric | — | — | Yes | e.g. "0/1", "Slot-2" |
| number_of_vlans | integer | numeric, positive | 1–4094 | — | — | Max 4094 per 802.1Q standard |
| switch_placement | string | free text | — | access, distribution, core | — | Warn if not recognisable |
| switching_capacity_gbps | decimal | numeric, positive | 0–100,000 | — | — | |
| firmware_version | string | version string | — | — | Yes | e.g. "16.12.4", "8.10.0.0" — preserve as string |

---

### asset_router

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| slot_id | string | alphanumeric | — | — | Yes | |
| protocols_configured | string | free text (long) | — | — | — | Comma-separated list e.g. "BGP, OSPF, MPLS" |
| routing_capacity_gbps | decimal | numeric, positive | 0–100,000 | — | — | |
| bgp_session_count | integer | numeric, positive | 0–10,000 | — | — | |
| sdwan_support_flag | boolean | true/false, yes/no, 1/0 | — | — | — | |
| router_role | string | free text | — | edge, core, distribution, branch, hub, spoke | — | Warn if not recognisable |
| number_of_vrf | integer | numeric, positive | 0–10,000 | — | — | |
| firmware_version | string | version string | — | — | Yes | |
| tunnels | integer | numeric, positive | 0–100,000 | — | — | |

---

### asset_wifi

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| ssid | string | free text, max 32 chars | — | — | — | Warn if > 32 chars (802.11 limit) |
| coverage_area_sqft | decimal | numeric, positive | 0–100,000 | — | — | |
| max_clients_supported | integer | numeric, positive | 1–2000 | — | — | |
| wifi_technology | string | free text | — | 802.11a, 802.11b, 802.11g, 802.11n, 802.11ac, 802.11ax, Wi-Fi 6, Wi-Fi 6E | — | Warn if not recognisable |
| wifi_type | string | free text | — | indoor, outdoor, mesh | — | |
| mac_id | string | MAC address format | — | — | Yes | `^([0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}$` |
| wips_enabled | boolean | true/false, yes/no, 1/0 | — | — | — | |
| coverage_area | string | free text | — | — | — | Descriptive e.g. "Floor 2 East Wing" |
| firmware_version | string | version string | — | — | Yes | |

---

### asset_fwa

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| carrier_name | string | free text | — | — | — | e.g. "Verizon", "AT&T", "T-Mobile" |
| radio_sim_type | string | free text | — | SIM, eSIM, multi-SIM | — | |
| antenna_placement | string | free text | — | indoor, outdoor, rooftop, pole | — | |
| antenna_type | string | free text | — | omni, directional, MIMO | — | |
| frequency_band | string | free text | — | — | — | e.g. "Sub-6 GHz", "mmWave", "Band 48" |
| radio_tower_id | string | free text | — | — | Yes | External tower ID — preserve as string |
| number_of_wan_ports | integer | numeric, positive | 1–32 | — | — | |
| number_lan_ports | integer | numeric, positive | 0–32 | — | — | |
| wan_bandwidth | string | free text | — | — | — | e.g. "100 Mbps", "1 Gbps" |
| provider_managed | boolean | true/false, yes/no, 1/0 | — | — | — | |
| throughput_mbps | decimal | numeric, positive | 0–100,000 | — | — | |
| firmware_version | string | version string | — | — | Yes | |

---

### asset_security

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| appliance_type | string | free text | — | firewall, IDS, IPS, WAF, UTM, NGFW | — | Warn if not recognisable |
| appliance_category | string | free text | — | network, endpoint, cloud | — | |
| inspection_throughput_gbps | decimal | numeric, positive | 0–10,000 | — | — | |
| license_expiry_date | date | ISO 8601 preferred | — | — | — | Warn if already expired |
| firmware_version | string | version string | — | — | Yes | |

---

### asset_mobile

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| imei | string | `^\d{15}$` | — | — | Yes | 15-digit numeric string — preserve as string |
| meid | string | `^[0-9A-Fa-f]{14}$` | — | — | Yes | 14-char hex string |
| os_type | string | free text | — | iOS, Android, Windows Mobile, HarmonyOS | — | |
| phone_no | string | E.164 or local format | — | — | Yes | Preserve as string |
| sim_type | string | free text | — | SIM, eSIM, dual-SIM | — | |
| rate_plan | string | free text | — | — | — | |
| plan_billing_type | string | free text | — | monthly, annual, prepaid | — | |
| mdm_enrollment_flag | boolean | true/false, yes/no, 1/0 | — | — | — | |
| last_mdm_sync_date | date | ISO 8601 preferred | — | — | — | Warn if in the future |

---

### asset_iot

Same profiles as asset_mobile for shared columns, plus:

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| connectivity_type | string | free text | — | WiFi, Cellular, Zigbee, Z-Wave, LoRa, BLE, Ethernet | — | |
| telemetry_frequency | string | free text | — | — | — | e.g. "every 5 min", "hourly", "real-time" |
| edge_processing_flag | boolean | true/false, yes/no, 1/0 | — | — | — | |

---

### asset_edge_compute

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| gpu_enabled_flag | boolean | true/false, yes/no, 1/0 | — | — | — | |
| inference_capacity | string | free text | — | — | — | e.g. "100 TOPS", "low", "high" |
| workload_type | string | free text | — | inference, training, general compute | — | |
| cpu_type | string | free text | — | — | — | e.g. "Intel Xeon", "ARM Cortex-A72" |
| memory_type | string | free text | — | DDR4, DDR5, LPDDR5 | — | |
| os_type | string | free text | — | Linux, Windows, RTOS | — | |
| cloud_provider | string | free text | — | AWS, Azure, GCP, on-premise | — | |

---

### das

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| number_of_radios | integer | numeric, positive | 1–1000 | — | — | |
| inference_capacity | string | free text | — | — | — | |
| mocn_radio | boolean | true/false, yes/no, 1/0 | — | — | — | Multi-Operator Core Network |
| neutral_host | boolean | true/false, yes/no, 1/0 | — | — | — | |
| number_of_providers | integer | numeric, positive | 1–20 | — | — | |
| provider_names | string | free text (long) | — | — | — | Comma-separated list of carrier names |

---

## Domain 6 — Connectivity

### asset_interfaces

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| port_name | string | free text | — | — | — | e.g. "GigabitEthernet0/1", "eth0", "Fa0/0" |
| mac_address | string | MAC format | — | — | Yes | `^([0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}$` |
| mtu_size | integer | numeric, positive | 68–65535 | — | — | Standard range; warn outside 1280–9216 (common operational range) |
| admin_state | string | free text | — | up, down, admin-down | — | Warn if not recognisable |
| oper_state | string | free text | — | up, down, testing, unknown | — | Warn if not recognisable |
| speed_mbps | decimal | numeric, positive | 0–1,000,000 | — | — | Warn if > 1,000,000 Mbps (1 Tbps — unusually high) |

---

### circuits

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| provider_name | string | free text | — | — | — | e.g. "AT&T", "Comcast", "Zayo" |
| transport_type | string | free text | — | MPLS, SD-WAN, DIA, Broadband, Dark Fibre, Ethernet, LTE, 5G | — | Warn if not recognisable |
| bandwidth_mbps | decimal | numeric, positive | 0–1,000,000 | — | — | |
| upload_mbps | decimal | numeric, positive | 0–1,000,000 | — | — | Warn if upload > bandwidth |
| download_mbps | decimal | numeric, positive | 0–1,000,000 | — | — | Warn if download > bandwidth |
| sla_class | string | free text | — | gold, silver, bronze, best-effort | — | |
| status | string | free text | — | active, inactive, pending, cancelled | — | Warn if not recognisable |

---

### circuit_endpoints

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| endpoint_role | string | free text | — | a-end, b-end, primary, secondary, hub, spoke | — | Warn if not recognisable |

---

### network_links

| Column | Base Type | Format / Pattern | Valid Range | Constrained Values | Preserve as String | Notes |
|---|---|---|---|---|---|---|
| link_capacity_mbps | decimal | numeric, positive | 0–1,000,000 | — | — | |
| protocol_type | string | free text | — | Ethernet, MPLS, IP, Fibre Channel, InfiniBand | — | Warn if not recognisable |

---

## Boolean Normalisation

All boolean columns accept any of the following input values (case-insensitive):

| Treated as TRUE | Treated as FALSE |
|---|---|
| true, yes, y, 1, on | false, no, n, 0, off |

Any other value in a boolean column is flagged as a warning: `"Row N: value 'maybe' in column 'l3_switch' is not a valid boolean"`.

---

## Date Normalisation

All date columns follow this parse order:

1. ISO 8601: `YYYY-MM-DD` — accepted directly
2. Common unambiguous formats: `DD-Mon-YYYY`, `Month DD YYYY`
3. Numeric formats with unambiguous day/month: `MM/DD/YYYY` (US) or `DD/MM/YYYY` (EU) — user must confirm locale if ambiguous
4. Excel serial date integers (e.g. `45000`) — converted using Excel epoch (1900-01-01 base)
5. Anything else — flagged as a warning with the raw value shown

---

## Columns That Must Always Be Preserved as Strings

These columns must never be coerced to integer even if their value looks numeric:

`zip_code`, `fcc_frn`, `regulatory_id`, `external_site_id`, `legacy_row_id`, `serial_number`, `model`, `model_key`, `raw_asset_text`, `imei`, `meid`, `phone_no`, `mac_address`, `mac_id`, `radio_tower_id`, `slot_id`, `firmware_version`
