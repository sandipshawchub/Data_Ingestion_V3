"""
Generate sample Excel files covering extreme test scenarios.
Run: python sample_data/generate_samples.py
"""
import os
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter

OUT = os.path.dirname(os.path.abspath(__file__))


def save(wb: Workbook, name: str):
    path = os.path.join(OUT, name)
    wb.save(path)
    print(f"  Created: {name}")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 1 — Happy path: clean full-hierarchy asset upload (Mode A)
# ─────────────────────────────────────────────────────────────────────────────
def file_01_happy_path():
    wb = Workbook()
    ws = wb.active
    ws.title = "Asset Inventory"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "make", "model",
        "facility_name", "site_type", "street_line1", "city", "state", "zip_code", "country",
        "building_label", "floor_number", "rack_label",
        "lifecycle_state", "support_status", "port_count", "l3_switch", "firmware_version",
    ]
    ws.append(headers)

    rows = [
        ["LR-001", "SN-CAT-001", "switch", "Cisco", "Cisco", "Catalyst 9300",
         "HQ Data Centre", "Data Centre", "100 Main St", "New York", "NY", "10001", "USA",
         "Building A", 1, "Rack-01", "active", "supported", 48, "yes", "16.12.4"],
        ["LR-002", "SN-ASR-001", "router", "Cisco", "Cisco", "ASR 1001-X",
         "HQ Data Centre", "Data Centre", "100 Main St", "New York", "NY", "10001", "USA",
         "Building A", 1, "Rack-02", "active", "supported", None, None, "16.9.1"],
        ["LR-003", "SN-MR-001", "wifi", "Cisco", "Meraki", "MR46",
         "Branch Office", "Branch Office", "200 Park Ave", "Boston", "MA", "02101", "USA",
         "Building B", 2, None, "active", "supported", None, None, "28.7.1"],
        ["LR-004", "SN-PA-001", "security", "Palo Alto", "Palo Alto Networks", "PA-820",
         "HQ Data Centre", "Data Centre", "100 Main St", "New York", "NY", "10001", "USA",
         "Building A", 1, "Rack-03", "active", "supported", None, None, "10.2.3"],
        ["LR-005", "SN-IBR-001", "fwa", "Cradlepoint", "Cradlepoint", "IBR900",
         "Remote Site", "Remote Office", "50 Oak Rd", "Austin", "TX", "78701", "USA",
         None, None, None, "active", "supported", None, None, "7.22.60"],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "01_happy_path_clean.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 2 — Mode B: scope hint columns in file (no pre-selection)
# ─────────────────────────────────────────────────────────────────────────────
def file_02_mode_b_scope_hints():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "holding_company_name", "customer_name", "org_name", "project_name",
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "street_line1", "city", "country",
    ]
    ws.append(headers)

    rows = [
        ["Acme Holdings", "Acme Corp", "IT Operations", "Network Refresh 2026",
         "LR-101", "SN-EX-101", "switch", "Juniper", "EX4300",
         "London DC", "1 Canary Wharf", "London", "UK"],
        ["Acme Holdings", "Acme Corp", "IT Operations", "Network Refresh 2026",
         "LR-102", "SN-MX-101", "router", "Juniper", "MX204",
         "London DC", "1 Canary Wharf", "London", "UK"],
        ["Acme Holdings", "Acme Corp", "IT Operations", "Network Refresh 2026",
         "LR-103", "SN-SRX-101", "security", "Juniper", "SRX345",
         "Manchester Branch", "5 Deansgate", "Manchester", "UK"],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "02_mode_b_scope_hints.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 3 — Missing mandatory fields (no legacy_row_id AND no serial_number)
# ─────────────────────────────────────────────────────────────────────────────
def file_03_missing_upsert_keys():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "street_line1", "city", "country",
    ]
    ws.append(headers)

    rows = [
        ["LR-201", "SN-GOOD-01", "switch", "Cisco", "Catalyst 3850",
         "Site A", "10 Test St", "Chicago", "USA"],                          # good
        [None, None, "router", "Cisco", "ASR 1002",
         "Site A", "10 Test St", "Chicago", "USA"],                          # ERROR: no upsert key
        ["LR-203", "", "wifi", "Aruba", "AP-515",
         "Site B", "20 Oak Ave", "Dallas", "USA"],                           # ERROR: serial empty string
        ["LR-204", "SN-GOOD-04", None, None, None,
         "Site A", "10 Test St", "Chicago", "USA"],                          # no asset_type → AI classify
        ["", "", "security", "Fortinet", "FortiGate 60F",
         "Site C", "30 Pine Rd", "Seattle", "USA"],                          # ERROR: both empty
    ]
    for r in rows:
        ws.append(r)

    save(wb, "03_missing_upsert_keys.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 4 — Type coercion extremes
# ─────────────────────────────────────────────────────────────────────────────
def file_04_coercion_extremes():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country",
        "port_count", "l3_switch", "firmware_version",
        "end_of_sale_date", "geo_latitude", "geo_longitude",
    ]
    ws.append(headers)

    rows = [
        # Integer with unit suffix
        ["LR-301", "SN-301", "switch", "Cisco", "Catalyst 9200",
         "Site A", "Miami", "USA", "48 ports", "yes", "17.3.1", "2025-06-01", "25.7617", "-80.1918"],
        # Integer with thousands comma
        ["LR-302", "SN-302", "switch", "Cisco", "Catalyst 9500",
         "Site A", "Miami", "USA", "1,024", "TRUE", "17.6.2", "June 1, 2025", "25.7617", "-80.1918"],
        # Float truncated to int
        ["LR-303", "SN-303", "switch", "Aruba", "CX 6300",
         "Site B", "Phoenix", "USA", "48.0", "1", "10.10.0010", "01-Jun-2025", "33.4484", "-112.0740"],
        # Boolean variants
        ["LR-304", "SN-304", "switch", "HP", "ProCurve 2920",
         "Site B", "Phoenix", "USA", "24", "on", "WB.16.10", "2025/06/01", "33.4484", "-112.0740"],
        # Excel serial date integer
        ["LR-305", "SN-305", "router", "Cisco", "ISR 4331",
         "Site C", "Denver", "USA", None, None, "16.9.6", 45474, "39.7392", "-104.9903"],
        # Unparseable integer — should warn
        ["LR-306", "SN-306", "switch", "Cisco", "Catalyst 2960",
         "Site C", "Denver", "USA", "48x ports", "maybe", "15.2.7", "99/99/9999", "39.7392", "-104.9903"],
        # Currency-formatted decimal
        ["LR-307", "SN-307", "router", "Juniper", "MX480",
         "Site D", "Atlanta", "USA", None, None, "20.4R1", "2026-12-31", "$1,500.00", "-84.3880"],
        # Serial number with leading zeros — must stay as string
        ["LR-308", "00000123456", "switch", "Cisco", "Catalyst 9300",
         "Site D", "Atlanta", "USA", "48", "false", "16.12.5", "2027-01-01", "33.7490", "-84.3880"],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "04_coercion_extremes.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 5 — Intra-batch duplicates
# ─────────────────────────────────────────────────────────────────────────────
def file_05_intra_batch_duplicates():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country",
    ]
    ws.append(headers)

    rows = [
        ["LR-401", "SN-401", "switch", "Cisco", "Catalyst 9300", "Site A", "NYC", "USA"],
        ["LR-402", "SN-402", "router", "Cisco", "ASR 1001", "Site A", "NYC", "USA"],
        ["LR-401", "SN-401", "switch", "Cisco", "Catalyst 9300", "Site A", "NYC", "USA"],  # DUP of row 1
        ["LR-403", "SN-403", "wifi", "Meraki", "MR46", "Site B", "LA", "USA"],
        ["LR-402", "SN-999", "router", "Cisco", "ASR 1001", "Site A", "NYC", "USA"],       # DUP legacy_row_id
        [None, "SN-402", "router", "Cisco", "ASR 1001", "Site A", "NYC", "USA"],           # DUP serial_number
    ]
    for r in rows:
        ws.append(r)

    save(wb, "05_intra_batch_duplicates.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 6 — asset_type conflict (declared type vs extension columns)
# ─────────────────────────────────────────────────────────────────────────────
def file_06_asset_type_conflict():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country",
        # switch columns
        "port_count", "l3_switch", "number_of_vlans",
        # router columns
        "bgp_session_count", "router_role", "protocols_configured",
        # security columns
        "appliance_type", "inspection_throughput_gbps",
    ]
    ws.append(headers)

    rows = [
        # asset_type=router but switch columns populated → conflict
        ["LR-501", "SN-501", "router", "Cisco", "Catalyst 9300",
         "Site A", "NYC", "USA", 48, "yes", 100, None, None, None, None, None],
        # asset_type=switch but security columns populated → conflict
        ["LR-502", "SN-502", "switch", "Palo Alto", "PA-3220",
         "Site A", "NYC", "USA", None, None, None, None, None, None, "firewall", 20.0],
        # asset_type=security but router columns populated → conflict
        ["LR-503", "SN-503", "security", "Cisco", "ASR 1002",
         "Site B", "LA", "USA", None, None, None, 50, "edge", "BGP,OSPF", None, None],
        # Clean row — no conflict
        ["LR-504", "SN-504", "switch", "Cisco", "Catalyst 3850",
         "Site B", "LA", "USA", 24, "no", 50, None, None, None, None, None],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "06_asset_type_conflict.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 7 — AI classification (no asset_type, only model names)
# ─────────────────────────────────────────────────────────────────────────────
def file_07_ai_classification():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "vendor_name", "make", "model",
        "facility_name", "city", "country",
        # No asset_type column at all
    ]
    ws.append(headers)

    rows = [
        # Well-known models — domain rules should classify without LLM
        ["LR-601", "SN-601", "Cisco", "Cisco", "Catalyst 9300-48P", "DC1", "NYC", "USA"],
        ["LR-602", "SN-602", "Cisco", "Cisco", "ASR 1001-HX", "DC1", "NYC", "USA"],
        ["LR-603", "SN-603", "Cisco", "Meraki", "MR46", "Office1", "Boston", "USA"],
        ["LR-604", "SN-604", "Palo Alto Networks", "Palo Alto", "PA-820", "DC1", "NYC", "USA"],
        ["LR-605", "SN-605", "Cradlepoint", "Cradlepoint", "IBR900-600M", "Remote1", "Austin", "USA"],
        ["LR-606", "SN-606", "Fortinet", "Fortinet", "FortiGate 100F", "DC1", "NYC", "USA"],
        ["LR-607", "SN-607", "Juniper", "Juniper", "EX4300-48T", "DC2", "Chicago", "USA"],
        ["LR-608", "SN-608", "Juniper", "Juniper", "MX204", "DC2", "Chicago", "USA"],
        # Ambiguous — should trigger LLM or device_generic
        ["LR-609", "SN-609", "Unknown Vendor", "Unknown", "XR-9000-48", "Site X", "Denver", "USA"],
        ["LR-610", "SN-610", None, None, None, "Site X", "Denver", "USA"],  # no identifying text
    ]
    for r in rows:
        ws.append(r)

    save(wb, "07_ai_classification_no_type.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 8 — Merged cells / forward-fill group columns
# ─────────────────────────────────────────────────────────────────────────────
def file_08_merged_cells_forward_fill():
    wb = Workbook()
    ws = wb.active
    ws.title = "Asset Inventory"

    headers = [
        "facility_name", "building_label", "floor_number",
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "city", "country",
    ]
    ws.append(headers)

    # Simulate merged cells: facility_name only on first row of each site group
    rows = [
        ["HQ Data Centre", "Building A", 1, "LR-701", "SN-701", "switch", "Cisco", "Catalyst 9300", "NYC", "USA"],
        [None, "Building A", 1, "LR-702", "SN-702", "router", "Cisco", "ASR 1001", "NYC", "USA"],
        [None, "Building A", 2, "LR-703", "SN-703", "wifi", "Meraki", "MR46", "NYC", "USA"],
        [None, "Building B", 1, "LR-704", "SN-704", "security", "Palo Alto", "PA-820", "NYC", "USA"],
        ["Branch Office", "Main", 1, "LR-705", "SN-705", "switch", "Aruba", "CX 6300", "Boston", "USA"],
        [None, "Main", 1, "LR-706", "SN-706", "wifi", "Aruba", "AP-515", "Boston", "USA"],
        [None, "Main", 2, "LR-707", "SN-707", "fwa", "Cradlepoint", "IBR900", "Boston", "USA"],
    ]
    for r in rows:
        ws.append(r)

    # Actually merge the cells to simulate real Excel merged cells
    ws.merge_cells("A2:A5")   # HQ Data Centre spans rows 2-5
    ws.merge_cells("A6:A8")   # Branch Office spans rows 6-8

    save(wb, "08_merged_cells_forward_fill.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 9 — Formula errors and colour-only cells
# ─────────────────────────────────────────────────────────────────────────────
def file_09_formula_errors_colour():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country", "port_count", "firmware_version",
    ]
    ws.append(headers)

    rows = [
        ["LR-801", "SN-801", "switch", "Cisco", "Catalyst 9300", "Site A", "NYC", "USA", 48, "16.12.4"],
        ["LR-802", "SN-802", "router", "#REF!", "ASR 1001", "Site A", "NYC", "USA", None, "#VALUE!"],
        ["LR-803", "SN-803", "#N/A", "Cisco", "#NAME?", "Site B", "LA", "USA", "#DIV/0!", "16.9.1"],
        ["LR-804", "SN-804", "wifi", "Meraki", "MR46", "Site B", "LA", "USA", None, "28.7"],
        ["LR-805", "SN-805", "security", "Palo Alto", "PA-820", "#NULL!", "Denver", "USA", None, "10.2"],
    ]
    for r in rows:
        ws.append(r)

    # Add colour-only cells (no text, just fill colour) to simulate colour-encoded data
    yellow = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
    red = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
    for row_idx in range(2, 7):
        ws.cell(row=row_idx, column=11).fill = yellow   # extra column with colour only
        ws.cell(row=row_idx, column=12).fill = red

    save(wb, "09_formula_errors_colour_cells.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 10 — Multi-sheet workbook (relevant + irrelevant sheets)
# ─────────────────────────────────────────────────────────────────────────────
def file_10_multi_sheet():
    wb = Workbook()

    # Sheet 1: Asset Inventory — HIGH relevance
    ws1 = wb.active
    ws1.title = "Asset Inventory"
    ws1.append(["legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
                "facility_name", "city", "country"])
    ws1.append(["LR-901", "SN-901", "switch", "Cisco", "Catalyst 9300", "DC1", "NYC", "USA"])
    ws1.append(["LR-902", "SN-902", "router", "Cisco", "ASR 1001", "DC1", "NYC", "USA"])

    # Sheet 2: Circuits — HIGH relevance
    ws2 = wb.create_sheet("Circuits")
    ws2.append(["provider_name", "transport_type", "bandwidth_mbps", "sla_class", "status"])
    ws2.append(["AT&T", "MPLS", 1000, "gold", "active"])
    ws2.append(["Comcast", "DIA", 500, "silver", "active"])

    # Sheet 3: Change Log — UNCERTAIN/NO MATCH
    ws3 = wb.create_sheet("Change Log")
    ws3.append(["Date", "Changed By", "Description", "Ticket"])
    ws3.append(["2026-01-15", "jsmith", "Updated firmware on Rack-01 switches", "CHG-001"])
    ws3.append(["2026-02-01", "mjones", "Added new rack in Building B", "CHG-002"])

    # Sheet 4: Instructions — NO MATCH
    ws4 = wb.create_sheet("Instructions")
    ws4.append(["How to use this file"])
    ws4.append(["1. Fill in the Asset Inventory sheet"])
    ws4.append(["2. Do not modify column headers"])
    ws4.append(["3. Submit to IT team"])

    save(wb, "10_multi_sheet_workbook.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 11 — Compound / merged headers (two-row header)
# ─────────────────────────────────────────────────────────────────────────────
def file_11_compound_headers():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    # Row 1: group labels (merged across sub-columns)
    ws.append(["", "", "Asset Details", "", "", "", "Physical Location", "", "", "", ""])
    # Row 2: sub-column names
    ws.append([
        "legacy_row_id", "serial_number",
        "asset_type", "vendor_name", "make", "model",
        "facility_name", "building_label", "floor_number", "city", "country",
    ])
    # Merge group header cells
    ws.merge_cells("C1:F1")   # Asset Details
    ws.merge_cells("G1:K1")   # Physical Location

    ws.append(["LR-A01", "SN-A01", "switch", "Cisco", "Cisco", "Catalyst 9300",
               "HQ", "Bldg A", 1, "NYC", "USA"])
    ws.append(["LR-A02", "SN-A02", "router", "Juniper", "Juniper", "MX204",
               "HQ", "Bldg A", 2, "NYC", "USA"])

    save(wb, "11_compound_merged_headers.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 12 — Repeated header rows (print pagination artifact)
# ─────────────────────────────────────────────────────────────────────────────
def file_12_repeated_headers():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    header = ["legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
              "facility_name", "city", "country"]
    ws.append(header)
    ws.append(["LR-B01", "SN-B01", "switch", "Cisco", "Catalyst 9300", "Site A", "NYC", "USA"])
    ws.append(["LR-B02", "SN-B02", "router", "Cisco", "ASR 1001", "Site A", "NYC", "USA"])
    ws.append(header)   # repeated header — should be stripped
    ws.append(["LR-B03", "SN-B03", "wifi", "Meraki", "MR46", "Site B", "Boston", "USA"])
    ws.append(["LR-B04", "SN-B04", "security", "Palo Alto", "PA-820", "Site B", "Boston", "USA"])
    ws.append(header)   # repeated header again
    ws.append(["LR-B05", "SN-B05", "fwa", "Cradlepoint", "IBR900", "Site C", "Austin", "USA"])

    save(wb, "12_repeated_header_rows.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 13 — Fuzzy column names (non-standard headers)
# ─────────────────────────────────────────────────────────────────────────────
def file_13_fuzzy_column_names():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    # Deliberately non-standard column names that should fuzzy-match schema columns
    headers = [
        "Row ID",           # → legacy_row_id
        "Serial No",        # → serial_number
        "Device Type",      # → asset_type
        "Manufacturer",     # → vendor_name
        "Model Number",     # → model
        "Site Name",        # → facility_name
        "City",             # → city (exact)
        "Country",          # → country (exact)
        "Port Count",       # → port_count
        "Layer 3",          # → l3_switch
        "SW Version",       # → firmware_version
        "BGP Sessions",     # → unmapped (no close match)
        "Notes",            # → unmapped
    ]
    ws.append(headers)

    rows = [
        ["LR-C01", "SN-C01", "switch", "Cisco", "Catalyst 9300", "DC1", "NYC", "USA", 48, "yes", "16.12.4", 5, "Core switch"],
        ["LR-C02", "SN-C02", "router", "Cisco", "ASR 1001", "DC1", "NYC", "USA", None, None, "16.9.1", 12, "Edge router"],
        ["LR-C03", "SN-C03", "wifi", "Aruba", "AP-515", "Office1", "Boston", "USA", None, None, "8.10.0", 0, "Floor 2 AP"],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "13_fuzzy_column_names.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 14 — All 10 asset extension types in one file
# ─────────────────────────────────────────────────────────────────────────────
def file_14_all_extension_types():
    wb = Workbook()
    ws = wb.active
    ws.title = "All Asset Types"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country",
        # switch
        "port_count", "l3_switch", "managed_switch", "number_of_vlans", "switch_placement", "switching_capacity_gbps",
        # router
        "protocols_configured", "bgp_session_count", "sdwan_support_flag", "router_role", "tunnels",
        # wifi
        "ssid", "wifi_technology", "wifi_type", "max_clients_supported", "wips_enabled",
        # fwa
        "carrier_name", "radio_sim_type", "antenna_placement", "throughput_mbps",
        # security
        "appliance_type", "inspection_throughput_gbps", "license_expiry_date",
        # mobile
        "imei", "os_type", "phone_no", "mdm_enrollment_flag",
        # iot
        "connectivity_type", "telemetry_frequency", "edge_processing_flag",
        # edge_compute
        "gpu_enabled_flag", "workload_type", "cpu_type", "cloud_provider",
        # das
        "number_of_radios", "mocn_radio", "neutral_host", "number_of_providers",
    ]
    ws.append(headers)

    rows = [
        ["LR-D01","SN-D01","switch","Cisco","Catalyst 9500","DC1","NYC","USA",
         48,"yes","yes",100,"core",3200,None,None,None,None,None,None,None,None,None,None,
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],
        ["LR-D02","SN-D02","router","Cisco","ASR 1001-X","DC1","NYC","USA",
         None,None,None,None,None,None,"BGP,OSPF,MPLS",25,"yes","edge",10,None,None,None,None,None,
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],
        ["LR-D03","SN-D03","wifi","Meraki","MR46","Office1","Boston","USA",
         None,None,None,None,None,None,None,None,None,None,None,"CorpWifi","802.11ax","indoor",200,"yes",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],
        ["LR-D04","SN-D04","fwa","Cradlepoint","IBR900","Remote1","Austin","USA",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,
         "Verizon","SIM","outdoor",150,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],
        ["LR-D05","SN-D05","security","Palo Alto","PA-820","DC1","NYC","USA",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,
         None,None,None,None,"firewall",20.0,"2027-12-31",None,None,None,None,None,None,None,None,None,None,None,None,None],
        ["LR-D06","358240051111110","mobile","Apple","iPhone 14 Pro","Office1","Boston","USA",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,
         None,None,None,None,None,None,None,"358240051111110","iOS","+16175551234","yes",None,None,None,None,None,None,None,None,None],
        ["LR-D07","SN-D07","iot","Cisco","IR1101","Warehouse1","Chicago","USA",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,
         None,None,None,None,None,None,None,None,None,None,None,"Cellular","every 5 min","yes",None,None,None,None,None,None,None],
        ["LR-D08","SN-D08","edge_compute","NVIDIA","Jetson AGX Orin","Factory1","Detroit","USA",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,"yes","inference","ARM Cortex-A78","on-premise",None,None,None,None],
        ["LR-D09","SN-D09","das","CommScope","ION-E","Stadium1","Dallas","USA",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,12,"yes","yes",3],
        ["LR-D10","SN-D10","device_generic","Unknown","Unknown Device","Site X","Denver","USA",
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,
         None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "14_all_extension_types.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 15 — Re-upload / upsert test (same legacy_row_ids, updated values)
# ─────────────────────────────────────────────────────────────────────────────
def file_15_reupsert_update():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country",
        "port_count", "firmware_version", "lifecycle_state", "support_status",
    ]
    ws.append(headers)

    # Same legacy_row_ids as file 01 — should upsert (update) not insert
    rows = [
        ["LR-001", "SN-CAT-001", "switch", "Cisco", "Catalyst 9300",
         "HQ Data Centre", "New York", "USA", 48, "17.3.5", "active", "supported"],
        ["LR-002", "SN-ASR-001", "router", "Cisco", "ASR 1001-X",
         "HQ Data Centre", "New York", "USA", None, "17.1.1", "end-of-life", "end-of-support"],
        ["LR-003", "SN-MR-001", "wifi", "Cisco", "Meraki MR46",
         "Branch Office", "Boston", "USA", None, "29.1.0", "active", "supported"],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "15_reupsert_update.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 16 — asset_type change on re-upload (triggers user confirmation)
# ─────────────────────────────────────────────────────────────────────────────
def file_16_asset_type_change():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country",
        "port_count", "l3_switch",
        "protocols_configured", "bgp_session_count",
    ]
    ws.append(headers)

    # LR-001 was a switch — now uploaded as router (type change)
    # LR-002 was a router — now uploaded as switch (type change)
    rows = [
        ["LR-001", "SN-CAT-001", "router", "Cisco", "Catalyst 9300",
         "HQ Data Centre", "New York", "USA", None, None, "BGP,OSPF", 5],
        ["LR-002", "SN-ASR-001", "switch", "Cisco", "ASR 1001-X",
         "HQ Data Centre", "New York", "USA", 48, "yes", None, None],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "16_asset_type_change_reclassify.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 17 — Connectivity: circuits, interfaces, network links
# ─────────────────────────────────────────────────────────────────────────────
def file_17_connectivity():
    wb = Workbook()

    # Sheet 1: Assets with interfaces
    ws1 = wb.active
    ws1.title = "Assets"
    ws1.append(["legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
                "facility_name", "city", "country",
                "port_name", "mac_address", "speed_mbps", "admin_state", "oper_state"])
    ws1.append(["LR-E01", "SN-E01", "switch", "Cisco", "Catalyst 9300",
                "DC1", "NYC", "USA",
                "GigabitEthernet0/1", "AA:BB:CC:DD:EE:01", 1000, "up", "up"])
    ws1.append(["LR-E02", "SN-E02", "router", "Cisco", "ASR 1001",
                "DC1", "NYC", "USA",
                "GigabitEthernet0/0/0", "AA:BB:CC:DD:EE:02", 10000, "up", "up"])

    # Sheet 2: Circuits
    ws2 = wb.create_sheet("Circuits")
    ws2.append(["provider_name", "transport_type", "bandwidth_mbps", "upload_mbps",
                "download_mbps", "sla_class", "status"])
    ws2.append(["AT&T", "MPLS", 1000, 1000, 1000, "gold", "active"])
    ws2.append(["Comcast", "DIA", 500, 100, 500, "silver", "active"])
    ws2.append(["Zayo", "Dark Fibre", 10000, 10000, 10000, "gold", "active"])
    # Circuit with upload > bandwidth — should warn
    ws2.append(["Verizon", "LTE", 100, 200, 100, "bronze", "active"])

    save(wb, "17_connectivity_circuits_interfaces.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 18 — Extreme string preservation (leading zeros, special chars)
# ─────────────────────────────────────────────────────────────────────────────
def file_18_string_preservation():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "city", "country",
        "imei", "phone_no", "zip_code", "firmware_version", "slot_id", "mac_address",
    ]
    ws.append(headers)

    rows = [
        # All preserve-as-string columns with leading zeros / special formats
        ["LR-F01", "00123456789", "mobile", "Apple", "iPhone 14",
         "Office1", "Boston", "USA",
         "358240051111110", "+16175550001", "02134", "16.7.1", "0/1", "00:1A:2B:3C:4D:5E"],
        # IMEI that looks like a large integer — must not be coerced
        ["LR-F02", "000000000001", "mobile", "Samsung", "Galaxy S23",
         "Office1", "Boston", "USA",
         "490154203237518", "+447911123456", "SW1A 1AA", "One UI 5.1", "Slot-0", "FF:EE:DD:CC:BB:AA"],
        # Model that is purely numeric — must stay as string
        ["LR-F03", "SN-3750", "switch", "Cisco", "3750",
         "DC1", "NYC", "USA",
         None, None, "10001", "12.2.55", "0/0", "DE:AD:BE:EF:00:01"],
        # zip_code with leading zero
        ["LR-F04", "SN-F04", "router", "Cisco", "ISR 4331",
         "Site NE", "Providence", "USA",
         None, None, "02903", "16.9.6", None, None],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "18_string_preservation_leading_zeros.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 19 — Full hierarchy creation (new holding co → customer → org → project)
# ─────────────────────────────────────────────────────────────────────────────
def file_19_full_hierarchy_new():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "holding_company_name", "customer_name", "org_name", "project_name",
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "facility_name", "street_line1", "city", "state", "zip_code", "country",
        "building_label", "floor_number", "rack_label",
        "lifecycle_state", "port_count", "firmware_version",
    ]
    ws.append(headers)

    rows = [
        ["Global Tech Holdings", "GlobalTech Inc", "Network Engineering", "APAC Expansion 2026",
         "LR-G01", "SN-G01", "switch", "Cisco", "Catalyst 9300",
         "Singapore DC", "1 Marina Blvd", "Singapore", None, "018989", "Singapore",
         "Tower A", 3, "Rack-01", "active", 48, "17.3.1"],
        ["Global Tech Holdings", "GlobalTech Inc", "Network Engineering", "APAC Expansion 2026",
         "LR-G02", "SN-G02", "router", "Juniper", "MX204",
         "Singapore DC", "1 Marina Blvd", "Singapore", None, "018989", "Singapore",
         "Tower A", 3, "Rack-02", "active", None, "20.4R1"],
        ["Global Tech Holdings", "GlobalTech Inc", "Network Engineering", "APAC Expansion 2026",
         "LR-G03", "SN-G03", "security", "Palo Alto", "PA-3220",
         "Tokyo Office", "2-1 Marunouchi", "Tokyo", None, "100-0005", "Japan",
         "Server Room", 1, None, "active", None, "10.2.3"],
    ]
    for r in rows:
        ws.append(r)

    save(wb, "19_full_hierarchy_new_entities.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# FILE 20 — Blank rows, blank columns, mixed blank/data
# ─────────────────────────────────────────────────────────────────────────────
def file_20_blank_rows_columns():
    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"

    headers = [
        "legacy_row_id", "serial_number", "asset_type", "vendor_name", "model",
        "", "facility_name", "city", "country", "",   # blank column headers
    ]
    ws.append(headers)

    ws.append(["LR-H01", "SN-H01", "switch", "Cisco", "Catalyst 9300", None, "Site A", "NYC", "USA", None])
    ws.append([None, None, None, None, None, None, None, None, None, None])   # fully blank row
    ws.append(["LR-H02", "SN-H02", "router", "Cisco", "ASR 1001", None, "Site A", "NYC", "USA", None])
    ws.append([None, None, None, None, None, None, None, None, None, None])   # fully blank row
    ws.append([None, None, None, None, None, None, None, None, None, None])   # fully blank row
    ws.append(["LR-H03", "SN-H03", "wifi", "Meraki", "MR46", None, "Site B", "Boston", "USA", None])
    ws.append(["LR-H04", "SN-H04", "security", "Palo Alto", "PA-820", None, "Site B", "Boston", "USA", None])

    save(wb, "20_blank_rows_blank_columns.xlsx")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Generating sample data files...")
    file_01_happy_path()
    file_02_mode_b_scope_hints()
    file_03_missing_upsert_keys()
    file_04_coercion_extremes()
    file_05_intra_batch_duplicates()
    file_06_asset_type_conflict()
    file_07_ai_classification()
    file_08_merged_cells_forward_fill()
    file_09_formula_errors_colour()
    file_10_multi_sheet()
    file_11_compound_headers()
    file_12_repeated_headers()
    file_13_fuzzy_column_names()
    file_14_all_extension_types()
    file_15_reupsert_update()
    file_16_asset_type_change()
    file_17_connectivity()
    file_18_string_preservation()
    file_19_full_hierarchy_new()
    file_20_blank_rows_columns()
    print(f"\nDone — 20 files written to: {OUT}")
