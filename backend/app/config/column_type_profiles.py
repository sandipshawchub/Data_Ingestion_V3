# Column type profiles — derived from docs/09-column-type-profiles.md
# Used by the batch processor to validate cell values before ingestion.
# Each entry: column_name -> profile dict

PRESERVE_AS_STRING = {
    "zip_code", "fcc_frn", "regulatory_id", "external_site_id",
    "legacy_row_id", "serial_number", "model", "model_key",
    "raw_asset_text", "imei", "meid", "phone_no", "mac_address",
    "mac_id", "radio_tower_id", "slot_id", "firmware_version",
}

COLUMN_PROFILES: dict[str, dict] = {
    # --- Governance ---
    "holding_company_name": {"base_type": "string"},
    "holding_company_type": {"base_type": "string"},
    "default_currency": {"base_type": "string", "warn_pattern": r"^[A-Z]{3}$"},
    "payment_terms": {"base_type": "string"},
    "customer_name": {"base_type": "string"},
    "industry": {"base_type": "string"},
    "customer_segment": {"base_type": "string"},
    "org_name": {"base_type": "string"},
    "org_type": {"base_type": "string"},
    "fcc_frn": {"base_type": "string", "preserve_as_string": True, "warn_pattern": r"^\d{10}$"},
    "regulatory_id": {"base_type": "string", "preserve_as_string": True},
    "project_name": {"base_type": "string"},
    "status": {
        "base_type": "string",
        "constrained_values": {"active", "inactive", "archived", "draft"},
    },
    "project_task": {"base_type": "string"},
    "task_start_date": {"base_type": "date"},
    "task_end_date": {"base_type": "date"},
    "task_complete_percentage": {"base_type": "integer", "valid_range": (0, 100)},
    "rag_status": {
        "base_type": "string",
        "constrained_values": {"red", "amber", "green", "r", "a", "g"},
    },
    "project_objectives": {"base_type": "string"},
    "project_manager_name": {"base_type": "string"},

    # --- Infrastructure ---
    "street_line1": {"base_type": "string"},
    "street_line2": {"base_type": "string"},
    "city": {"base_type": "string"},
    "state": {"base_type": "string"},
    "zip_code": {"base_type": "string", "preserve_as_string": True},
    "country": {"base_type": "string"},
    "geo_latitude": {"base_type": "decimal", "valid_range": (-90.0, 90.0)},
    "geo_longitude": {"base_type": "decimal", "valid_range": (-180.0, 180.0)},
    "validation_score": {"base_type": "decimal", "valid_range": (0.0, 1.0)},
    "external_site_id": {"base_type": "string", "preserve_as_string": True},
    "facility_name": {"base_type": "string"},
    "site_name": {"base_type": "string"},
    "site_type": {"base_type": "string"},
    "ownership_type": {"base_type": "string"},
    "transformation_state": {"base_type": "string"},
    "location_key": {"base_type": "string", "system_generated": True},
    "address_validated": {"base_type": "boolean"},
    "building_label": {"base_type": "string"},
    "floor_count": {"base_type": "integer", "valid_range": (1, 200)},
    "total_area_sqft": {"base_type": "decimal", "valid_range": (0, 10_000_000)},
    "floor_number": {"base_type": "integer", "valid_range": (-10, 200)},
    "usable_area_sqft": {"base_type": "decimal", "valid_range": (0, 1_000_000)},
    "rack_label": {"base_type": "string"},
    "rack_type": {"base_type": "string"},
    "power_capacity_kw": {"base_type": "decimal", "valid_range": (0, 100)},
    "cooling_system_type": {"base_type": "string"},

    # --- Catalog ---
    "model_key": {"base_type": "string", "preserve_as_string": True},
    "vendor": {"base_type": "string"},
    "product_family": {"base_type": "string"},
    "model": {"base_type": "string", "preserve_as_string": True},
    "canonical_name": {"base_type": "string"},
    "os_family": {"base_type": "string"},
    "end_of_sale_date": {"base_type": "date"},
    "end_of_support_date": {"base_type": "date"},
    "tower_name": {"base_type": "string"},
    "category_name": {"base_type": "string"},
    "sub_category_name": {"base_type": "string"},
    "raw_asset_text": {"base_type": "string", "preserve_as_string": True},
    "normalized_text": {"base_type": "string"},
    "confidence": {"base_type": "decimal", "valid_range": (0.0, 1.0)},

    # --- Assets ---
    "legacy_row_id": {"base_type": "string", "preserve_as_string": True},
    "asset_type": {
        "base_type": "string",
        "constrained_values": {
            "switch", "router", "wifi", "fwa", "security",
            "mobile", "iot", "edge_compute", "das", "device_generic",
        },
    },
    "vendor_name": {"base_type": "string"},
    "make": {"base_type": "string"},
    "serial_number": {"base_type": "string", "preserve_as_string": True},
    "lifecycle_state": {
        "base_type": "string",
        "constrained_values": {"active", "end-of-life", "decommissioned", "planned", "in-deployment"},
    },
    "support_status": {
        "base_type": "string",
        "constrained_values": {"supported", "end-of-support", "unknown"},
    },
    "transformation_flag": {"base_type": "boolean"},

    # --- Extensions: switch ---
    "port_count": {"base_type": "integer", "valid_range": (1, 1024)},
    "number_of_ports": {"base_type": "integer", "valid_range": (1, 1024)},
    "l3_switch": {"base_type": "boolean"},
    "managed_switch": {"base_type": "boolean"},
    "slot_id": {"base_type": "string", "preserve_as_string": True},
    "number_of_vlans": {"base_type": "integer", "valid_range": (1, 4094)},
    "switch_placement": {
        "base_type": "string",
        "constrained_values": {"access", "distribution", "core"},
    },
    "switching_capacity_gbps": {"base_type": "decimal", "valid_range": (0, 100_000)},
    "firmware_version": {"base_type": "string", "preserve_as_string": True},

    # --- Extensions: router ---
    "protocols_configured": {"base_type": "string"},
    "routing_capacity_gbps": {"base_type": "decimal", "valid_range": (0, 100_000)},
    "bgp_session_count": {"base_type": "integer", "valid_range": (0, 10_000)},
    "sdwan_support_flag": {"base_type": "boolean"},
    "router_role": {
        "base_type": "string",
        "constrained_values": {"edge", "core", "distribution", "branch", "hub", "spoke"},
    },
    "number_of_vrf": {"base_type": "integer", "valid_range": (0, 10_000)},
    "tunnels": {"base_type": "integer", "valid_range": (0, 100_000)},

    # --- Extensions: wifi ---
    "ssid": {"base_type": "string", "max_length": 32},
    "coverage_area_sqft": {"base_type": "decimal", "valid_range": (0, 100_000)},
    "max_clients_supported": {"base_type": "integer", "valid_range": (1, 2000)},
    "wifi_technology": {
        "base_type": "string",
        "constrained_values": {
            "802.11a", "802.11b", "802.11g", "802.11n",
            "802.11ac", "802.11ax", "wi-fi 6", "wi-fi 6e",
        },
    },
    "wifi_type": {"base_type": "string", "constrained_values": {"indoor", "outdoor", "mesh"}},
    "mac_id": {"base_type": "string", "preserve_as_string": True},
    "wips_enabled": {"base_type": "boolean"},
    "coverage_area": {"base_type": "string"},

    # --- Extensions: fwa ---
    "carrier_name": {"base_type": "string"},
    "radio_sim_type": {"base_type": "string", "constrained_values": {"sim", "esim", "multi-sim"}},
    "antenna_placement": {
        "base_type": "string",
        "constrained_values": {"indoor", "outdoor", "rooftop", "pole"},
    },
    "antenna_type": {"base_type": "string", "constrained_values": {"omni", "directional", "mimo"}},
    "frequency_band": {"base_type": "string"},
    "radio_tower_id": {"base_type": "string", "preserve_as_string": True},
    "number_of_wan_ports": {"base_type": "integer", "valid_range": (1, 32)},
    "number_lan_ports": {"base_type": "integer", "valid_range": (0, 32)},
    "wan_bandwidth": {"base_type": "string"},
    "provider_managed": {"base_type": "boolean"},
    "throughput_mbps": {"base_type": "decimal", "valid_range": (0, 100_000)},

    # --- Extensions: security ---
    "appliance_type": {
        "base_type": "string",
        "constrained_values": {"firewall", "ids", "ips", "waf", "utm", "ngfw"},
    },
    "appliance_category": {
        "base_type": "string",
        "constrained_values": {"network", "endpoint", "cloud"},
    },
    "inspection_throughput_gbps": {"base_type": "decimal", "valid_range": (0, 10_000)},
    "license_expiry_date": {"base_type": "date"},

    # --- Extensions: mobile / iot ---
    "imei": {"base_type": "string", "preserve_as_string": True},
    "meid": {"base_type": "string", "preserve_as_string": True},
    "os_type": {"base_type": "string"},
    "phone_no": {"base_type": "string", "preserve_as_string": True},
    "sim_type": {"base_type": "string"},
    "rate_plan": {"base_type": "string"},
    "plan_billing_type": {
        "base_type": "string",
        "constrained_values": {"monthly", "annual", "prepaid"},
    },
    "mdm_enrollment_flag": {"base_type": "boolean"},
    "last_mdm_sync_date": {"base_type": "date"},
    "connectivity_type": {"base_type": "string"},
    "telemetry_frequency": {"base_type": "string"},
    "edge_processing_flag": {"base_type": "boolean"},

    # --- Extensions: edge_compute ---
    "gpu_enabled_flag": {"base_type": "boolean"},
    "inference_capacity": {"base_type": "string"},
    "workload_type": {
        "base_type": "string",
        "constrained_values": {"inference", "training", "general compute"},
    },
    "cpu_type": {"base_type": "string"},
    "memory_type": {"base_type": "string", "constrained_values": {"ddr4", "ddr5", "lpddr5"}},
    "cloud_provider": {"base_type": "string"},

    # --- Extensions: das ---
    "number_of_radios": {"base_type": "integer", "valid_range": (1, 1000)},
    "mocn_radio": {"base_type": "boolean"},
    "neutral_host": {"base_type": "boolean"},
    "number_of_providers": {"base_type": "integer", "valid_range": (1, 20)},
    "provider_names": {"base_type": "string"},

    # --- Connectivity ---
    "port_name": {"base_type": "string"},
    "mac_address": {"base_type": "string", "preserve_as_string": True},
    "mtu_size": {"base_type": "integer", "valid_range": (68, 65535)},
    "admin_state": {
        "base_type": "string",
        "constrained_values": {"up", "down", "admin-down"},
    },
    "oper_state": {
        "base_type": "string",
        "constrained_values": {"up", "down", "testing", "unknown"},
    },
    "speed_mbps": {"base_type": "decimal", "valid_range": (0, 1_000_000)},
    "provider_name": {"base_type": "string"},
    "transport_type": {
        "base_type": "string",
        "constrained_values": {
            "mpls", "sd-wan", "dia", "broadband",
            "dark fibre", "ethernet", "lte", "5g",
        },
    },
    "bandwidth_mbps": {"base_type": "decimal", "valid_range": (0, 1_000_000)},
    "upload_mbps": {"base_type": "decimal", "valid_range": (0, 1_000_000)},
    "download_mbps": {"base_type": "decimal", "valid_range": (0, 1_000_000)},
    "sla_class": {
        "base_type": "string",
        "constrained_values": {"gold", "silver", "bronze", "best-effort"},
    },
    "endpoint_role": {
        "base_type": "string",
        "constrained_values": {"a-end", "b-end", "primary", "secondary", "hub", "spoke"},
    },
    "link_capacity_mbps": {"base_type": "decimal", "valid_range": (0, 1_000_000)},
    "protocol_type": {
        "base_type": "string",
        "constrained_values": {
            "ethernet", "mpls", "ip", "fibre channel", "infiniband",
        },
    },
}
