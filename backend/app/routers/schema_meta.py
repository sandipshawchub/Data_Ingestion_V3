from fastapi import APIRouter
from backend.app.config.column_type_profiles import COLUMN_PROFILES, PRESERVE_AS_STRING

router = APIRouter()

# Static table→column map derived from models — used by the frontend column mapper
TABLE_COLUMNS: dict[str, list[dict]] = {
    "holding_companies": [
        "holding_company_name", "holding_company_type", "type", "region"
    ],
    "billing_profiles": ["default_currency", "payment_terms"],
    "customers": [
        "customer_name", "industry", "customer_segment",
        "vertical_classification", "revenue_band",
    ],
    "orgs": ["org_name", "org_type", "fcc_frn", "regulatory_id", "country", "region"],
    "projects": ["project_name", "status", "created_by"],
    "project_plan": [
        "project_task", "task_start_date", "task_end_date",
        "task_complete_percentage", "rag_status", "task_owner",
    ],
    "projects_ai": ["project_objectives", "project_manager_name", "created_by"],
    "addresses": [
        "street_line1", "street_line2", "city", "state", "zip_code",
        "country", "geo_latitude", "geo_longitude", "validation_score",
    ],
    "sites": [
        "external_site_id", "facility_name", "site_name", "site_type",
        "ownership_type", "transformation_state", "updated_by", "validated_by",
    ],
    "site_locations": ["location_key", "address_validated", "updated_by"],
    "buildings": ["building_label", "floor_count", "total_area_sqft"],
    "floors": ["floor_number", "usable_area_sqft"],
    "racks": ["rack_label", "rack_type", "power_capacity_kw", "cooling_system_type"],
    "product_models": [
        "model_key", "vendor", "product_family", "model", "canonical_name",
        "os_family", "end_of_sale_date", "end_of_support_date",
    ],
    "taxonomy_towers": ["tower_name"],
    "taxonomy_categories": ["category_name"],
    "taxonomy_sub_categories": ["sub_category_name"],
    "name_mappings": ["raw_asset_text", "normalized_text", "confidence", "notes"],
    "assets": [
        "legacy_row_id", "asset_type", "vendor_name", "make", "model",
        "serial_number", "lifecycle_state", "support_status",
        "transformation_flag", "updated_by",
    ],
    "asset_switch": [
        "port_count", "number_of_ports", "l3_switch", "managed_switch",
        "slot_id", "number_of_vlans", "switch_placement",
        "switching_capacity_gbps", "firmware_version",
    ],
    "asset_router": [
        "slot_id", "protocols_configured", "routing_capacity_gbps",
        "bgp_session_count", "sdwan_support_flag", "router_role",
        "number_of_vrf", "firmware_version", "tunnels",
    ],
    "asset_wifi": [
        "ssid", "coverage_area_sqft", "max_clients_supported",
        "wifi_technology", "wifi_type", "mac_id", "wips_enabled",
        "coverage_area", "firmware_version",
    ],
    "asset_fwa": [
        "carrier_name", "radio_sim_type", "antenna_placement", "antenna_type",
        "frequency_band", "radio_tower_id", "number_of_wan_ports",
        "number_lan_ports", "wan_bandwidth", "provider_managed",
        "throughput_mbps", "firmware_version",
    ],
    "asset_security": [
        "appliance_type", "appliance_category", "inspection_throughput_gbps",
        "license_expiry_date", "firmware_version",
    ],
    "asset_mobile": [
        "imei", "meid", "os_type", "phone_no", "sim_type", "rate_plan",
        "plan_billing_type", "mdm_enrollment_flag", "last_mdm_sync_date",
    ],
    "asset_iot": [
        "connectivity_type", "telemetry_frequency", "edge_processing_flag",
        "imei", "meid", "os_type", "phone_no", "sim_type", "rate_plan",
        "plan_billing_type", "mdm_enrollment_flag", "last_mdm_sync_date",
    ],
    "asset_edge_compute": [
        "gpu_enabled_flag", "inference_capacity", "workload_type",
        "cpu_type", "memory_type", "os_type", "cloud_provider",
    ],
    "das": [
        "number_of_radios", "inference_capacity", "mocn_radio",
        "neutral_host", "number_of_providers", "provider_names",
    ],
    "device_generic": [],
    "asset_interfaces": [
        "port_name", "mac_address", "mtu_size", "admin_state",
        "oper_state", "speed_mbps",
    ],
    "circuits": [
        "provider_name", "transport_type", "bandwidth_mbps",
        "upload_mbps", "download_mbps", "sla_class", "status",
    ],
    "circuit_endpoints": ["endpoint_role"],
    "network_links": ["link_capacity_mbps", "protocol_type"],
}

# FK columns — never mappable by user
FK_COLUMNS = {
    "holding_company_id", "customer_id", "org_id", "project_id",
    "billing_profile_id", "site_id", "site_location_id", "building_id",
    "floor_id", "rack_id", "tower_id", "category_id", "sub_category_id",
    "model_key", "asset_id", "circuit_id", "interface_id",
    "a_interface_id", "b_interface_id", "address_id",
}


@router.get("/tables")
async def get_tables():
    """Returns all tables with their mappable columns and type profiles."""
    tables = []
    for table, columns in TABLE_COLUMNS.items():
        col_details = []
        for col in columns:
            profile = COLUMN_PROFILES.get(col, {"base_type": "string"})
            col_details.append({
                "column": col,
                "base_type": profile.get("base_type", "string"),
                "preserve_as_string": col in PRESERVE_AS_STRING,
                "constrained_values": list(profile.get("constrained_values", [])) or None,
                "valid_range": profile.get("valid_range"),
                "system_generated": profile.get("system_generated", False),
            })
        tables.append({"table": table, "columns": col_details})
    return {"tables": tables, "fk_columns": list(FK_COLUMNS)}
