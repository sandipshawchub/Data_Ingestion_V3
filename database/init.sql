-- Master DB Schema for Data Ingestion Demo
-- Based on the 33 interconnected tables from schema_text.txt
--
-- HOW TO RUN:
--   psql -U postgres -f database/init.sql
--
-- This script creates the database and all tables in one shot.
-- Do NOT run this inside pgAdmin4 Query Tool — use psql from the terminal.

\c postgres
DROP DATABASE IF EXISTS asset_ingestion;
CREATE DATABASE asset_ingestion;
\c asset_ingestion

-- Domain 1: Governance
CREATE TABLE holding_companies (
    holding_company_id SERIAL PRIMARY KEY,
    holding_company_name VARCHAR(255) NOT NULL UNIQUE,
    holding_company_type VARCHAR(100),
    type VARCHAR(100),
    region VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE billing_profiles (
    billing_profile_id SERIAL PRIMARY KEY,
    default_currency VARCHAR(10) DEFAULT 'USD',
    payment_terms VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    holding_company_id INTEGER REFERENCES holding_companies(holding_company_id),
    customer_name VARCHAR(255) NOT NULL,
    industry VARCHAR(100),
    customer_segment VARCHAR(100),
    vertical_classification VARCHAR(100),
    revenue_band VARCHAR(50),
    billing_profile_id INTEGER REFERENCES billing_profiles(billing_profile_id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orgs (
    org_id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(customer_id),
    org_name VARCHAR(255) NOT NULL,
    org_type VARCHAR(100),
    fcc_frn VARCHAR(50),
    regulatory_id VARCHAR(100),
    country VARCHAR(100),
    region VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE projects (
    project_id SERIAL PRIMARY KEY,
    org_id INTEGER REFERENCES orgs(org_id),
    customer_id INTEGER REFERENCES customers(customer_id),
    project_name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'archived', 'draft')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(255)
);

CREATE TABLE project_plan (
    project_plan_id SERIAL PRIMARY KEY,
    project_task VARCHAR(500),
    task_start_date DATE,
    task_end_date DATE,
    task_complete_percentage INTEGER DEFAULT 0,
    rag_status VARCHAR(20),
    task_owner VARCHAR(255)
);

CREATE TABLE projects_ai (
    project_ai_id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(project_id),
    project_objectives TEXT,
    project_manager_name VARCHAR(255),
    project_plan_id INTEGER REFERENCES project_plan(project_plan_id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(255)
);

-- Domain 2: Physical Infrastructure
CREATE TABLE addresses (
    address_id SERIAL PRIMARY KEY,
    street_line1 VARCHAR(255),
    street_line2 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(100),
    zip_code VARCHAR(20),
    country VARCHAR(100),
    geo_latitude DECIMAL(10, 8),
    geo_longitude DECIMAL(11, 8),
    normalized_key VARCHAR(500) UNIQUE,
    validation_score DECIMAL(3, 2),
    validated_at TIMESTAMP,
    validated_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sites (
    site_id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(project_id),
    external_site_id VARCHAR(100),
    facility_name VARCHAR(255) NOT NULL,
    site_name VARCHAR(255),
    site_type VARCHAR(100),
    ownership_type VARCHAR(100),
    transformation_state VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by VARCHAR(255),
    validated_by VARCHAR(255),
    UNIQUE (project_id, facility_name)
);

CREATE TABLE site_locations (
    site_location_id SERIAL PRIMARY KEY,
    site_id INTEGER REFERENCES sites(site_id),
    address_id INTEGER REFERENCES addresses(address_id),
    location_key VARCHAR(255) NOT NULL,
    address_validated BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by VARCHAR(255),
    UNIQUE (site_id, location_key)
);

CREATE TABLE buildings (
    building_id SERIAL PRIMARY KEY,
    site_location_id INTEGER REFERENCES site_locations(site_location_id),
    building_label VARCHAR(100),
    floor_count INTEGER,
    total_area_sqft DECIMAL(10, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE floors (
    floor_id SERIAL PRIMARY KEY,
    building_id INTEGER REFERENCES buildings(building_id),
    floor_number INTEGER,
    usable_area_sqft DECIMAL(10, 2)
);

CREATE TABLE racks (
    rack_id SERIAL PRIMARY KEY,
    floor_id INTEGER REFERENCES floors(floor_id),
    rack_label VARCHAR(100),
    rack_type VARCHAR(100),
    power_capacity_kw DECIMAL(8, 2),
    cooling_system_type VARCHAR(100)
);
-- Domain 3: Product Catalog & Taxonomy
CREATE TABLE product_models (
    model_key VARCHAR(255) PRIMARY KEY,
    vendor VARCHAR(100),
    product_family VARCHAR(100),
    model VARCHAR(100),
    canonical_name VARCHAR(255),
    os_family VARCHAR(100),
    end_of_sale_date DATE,
    end_of_support_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE taxonomy_towers (
    tower_id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(project_id),
    tower_name VARCHAR(255) NOT NULL
);

CREATE TABLE taxonomy_categories (
    category_id SERIAL PRIMARY KEY,
    tower_id INTEGER REFERENCES taxonomy_towers(tower_id),
    category_name VARCHAR(255) NOT NULL
);

CREATE TABLE taxonomy_sub_categories (
    sub_category_id SERIAL PRIMARY KEY,
    category_id INTEGER REFERENCES taxonomy_categories(category_id),
    sub_category_name VARCHAR(255) NOT NULL
);

CREATE TABLE name_mappings (
    project_id INTEGER REFERENCES projects(project_id),
    raw_asset_text VARCHAR(500),
    normalized_text VARCHAR(500),
    model_key VARCHAR(255) REFERENCES product_models(model_key),
    confidence DECIMAL(3, 2),
    notes TEXT,
    PRIMARY KEY (project_id, raw_asset_text)
);

-- Domain 4: Assets (Core)
CREATE TABLE assets (
    asset_id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(project_id),
    site_id INTEGER REFERENCES sites(site_id),
    site_location_id INTEGER REFERENCES site_locations(site_location_id),
    rack_id INTEGER REFERENCES racks(rack_id),
    legacy_row_id VARCHAR(100),
    tower_id INTEGER REFERENCES taxonomy_towers(tower_id),
    category_id INTEGER REFERENCES taxonomy_categories(category_id),
    sub_category_id INTEGER REFERENCES taxonomy_sub_categories(sub_category_id),
    asset_type VARCHAR(100) CHECK (asset_type IN (
        'switch', 'router', 'wifi', 'fwa', 'security',
        'mobile', 'iot', 'edge_compute', 'das', 'device_generic'
    )),
    vendor_name VARCHAR(100),
    make VARCHAR(100),
    model VARCHAR(100),
    model_key VARCHAR(255) REFERENCES product_models(model_key),
    serial_number VARCHAR(100),
    lifecycle_state VARCHAR(50),
    support_status VARCHAR(50),
    transformation_flag BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by VARCHAR(255)
);
-- Domain 5: Asset Extensions (Device-specific attributes)
CREATE TABLE asset_switch (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    port_count INTEGER,
    number_of_ports INTEGER,
    l3_switch BOOLEAN,
    managed_switch BOOLEAN,
    slot_id VARCHAR(50),
    number_of_vlans INTEGER,
    switch_placement VARCHAR(100),
    switching_capacity_gbps DECIMAL(8, 2),
    firmware_version VARCHAR(100)
);

CREATE TABLE asset_router (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    slot_id VARCHAR(50),
    protocols_configured TEXT,
    routing_capacity_gbps DECIMAL(8, 2),
    bgp_session_count INTEGER,
    sdwan_support_flag BOOLEAN,
    router_role VARCHAR(100),
    number_of_vrf INTEGER,
    firmware_version VARCHAR(100),
    tunnels INTEGER
);

CREATE TABLE asset_wifi (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    ssid VARCHAR(100),
    coverage_area_sqft DECIMAL(10, 2),
    max_clients_supported INTEGER,
    wifi_technology VARCHAR(50),
    wifi_type VARCHAR(50),
    mac_id VARCHAR(50),
    wips_enabled BOOLEAN,
    coverage_area VARCHAR(100),
    firmware_version VARCHAR(100)
);

CREATE TABLE asset_fwa (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    carrier_name VARCHAR(100),
    radio_sim_type VARCHAR(50),
    antenna_placement VARCHAR(100),
    antenna_type VARCHAR(100),
    frequency_band VARCHAR(50),
    radio_tower_id VARCHAR(100),
    number_of_wan_ports INTEGER,
    number_lan_ports INTEGER,
    wan_bandwidth VARCHAR(50),
    provider_managed BOOLEAN,
    throughput_mbps DECIMAL(8, 2),
    firmware_version VARCHAR(100)
);

CREATE TABLE asset_security (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    appliance_type VARCHAR(100),
    appliance_category VARCHAR(100),
    inspection_throughput_gbps DECIMAL(8, 2),
    license_expiry_date DATE,
    firmware_version VARCHAR(100)
);

CREATE TABLE asset_mobile (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    imei VARCHAR(50),
    meid VARCHAR(50),
    os_type VARCHAR(50),
    phone_no VARCHAR(20),
    sim_type VARCHAR(50),
    rate_plan VARCHAR(100),
    plan_billing_type VARCHAR(50),
    mdm_enrollment_flag BOOLEAN,
    last_mdm_sync_date DATE
);

CREATE TABLE asset_iot (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    connectivity_type VARCHAR(100),
    telemetry_frequency VARCHAR(50),
    edge_processing_flag BOOLEAN,
    imei VARCHAR(50),
    meid VARCHAR(50),
    os_type VARCHAR(50),
    phone_no VARCHAR(20),
    sim_type VARCHAR(50),
    rate_plan VARCHAR(100),
    plan_billing_type VARCHAR(50),
    mdm_enrollment_flag BOOLEAN,
    last_mdm_sync_date DATE
);

CREATE TABLE asset_edge_compute (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    gpu_enabled_flag BOOLEAN,
    inference_capacity VARCHAR(100),
    workload_type VARCHAR(100),
    cpu_type VARCHAR(100),
    memory_type VARCHAR(100),
    os_type VARCHAR(50),
    cloud_provider VARCHAR(100)
);

CREATE TABLE das (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    number_of_radios INTEGER,
    inference_capacity VARCHAR(100),
    mocn_radio BOOLEAN,
    neutral_host BOOLEAN,
    number_of_providers INTEGER,
    provider_names TEXT
);

CREATE TABLE device_generic (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(asset_id)
);
-- Domain 6: Connectivity
CREATE TABLE asset_interfaces (
    interface_id SERIAL PRIMARY KEY,
    asset_id INTEGER REFERENCES assets(asset_id),
    port_name VARCHAR(100),
    mac_address VARCHAR(50),
    mtu_size INTEGER,
    admin_state VARCHAR(20),
    oper_state VARCHAR(20),
    speed_mbps DECIMAL(8, 2)
);

CREATE TABLE circuits (
    circuit_id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(project_id),
    provider_name VARCHAR(100),
    transport_type VARCHAR(100),
    bandwidth_mbps DECIMAL(8, 2),
    upload_mbps DECIMAL(8, 2),
    download_mbps DECIMAL(8, 2),
    sla_class VARCHAR(50),
    status VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE circuit_endpoints (
    circuit_endpoint_id SERIAL PRIMARY KEY,
    circuit_id INTEGER REFERENCES circuits(circuit_id),
    site_location_id INTEGER REFERENCES site_locations(site_location_id),
    asset_id INTEGER REFERENCES assets(asset_id),
    endpoint_role VARCHAR(50)
);

CREATE TABLE network_links (
    link_id SERIAL PRIMARY KEY,
    a_interface_id INTEGER REFERENCES asset_interfaces(interface_id),
    b_interface_id INTEGER REFERENCES asset_interfaces(interface_id),
    link_capacity_mbps DECIMAL(8, 2),
    protocol_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Domain 7: Ingestion Runs (audit trail)
CREATE TABLE ingestion_runs (
    run_id VARCHAR(36) PRIMARY KEY,
    status VARCHAR(20) NOT NULL DEFAULT 'processing',  -- processing|completed|partial|failed|rolled_back
    total_rows INTEGER DEFAULT 0,
    inserted INTEGER DEFAULT 0,
    upserted INTEGER DEFAULT 0,
    skipped INTEGER DEFAULT 0,
    errors JSONB,
    rollback_available BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_assets_project_id ON assets(project_id);
CREATE INDEX idx_assets_site_id ON assets(site_id);
CREATE INDEX idx_assets_asset_type ON assets(asset_type);
CREATE INDEX idx_sites_project_id ON sites(project_id);
CREATE INDEX idx_site_locations_site_id ON site_locations(site_id);

-- Unique indexes for upsert key enforcement (race condition protection)
-- 4.1 and 4.2 are enforced via UNIQUE constraints in the table DDL above
-- 4.5: asset upsert keys — partial unique indexes (serial_number is globally unique per asset)
CREATE UNIQUE INDEX idx_assets_project_legacy ON assets (project_id, legacy_row_id)
    WHERE legacy_row_id IS NOT NULL;
CREATE UNIQUE INDEX idx_assets_serial_number ON assets (serial_number)
    WHERE serial_number IS NOT NULL;

-- Insert sample data for demonstration
INSERT INTO holding_companies (holding_company_name, holding_company_type, region) VALUES
('TechCorp Holdings', 'Technology', 'North America'),
('Global Networks Inc', 'Telecommunications', 'Global');

INSERT INTO billing_profiles (default_currency, payment_terms) VALUES
('USD', 'Net 30'),
('EUR', 'Net 45');

INSERT INTO customers (holding_company_id, customer_name, industry, customer_segment) VALUES
(1, 'Enterprise Solutions Ltd', 'Technology', 'Enterprise'),
(2, 'Network Services Co', 'Telecommunications', 'Service Provider');

INSERT INTO orgs (customer_id, org_name, org_type, country) VALUES
(1, 'Enterprise IT Division', 'Business Unit', 'USA'),
(2, 'Network Operations', 'Operations', 'USA');

INSERT INTO projects (org_id, customer_id, project_name, status) VALUES
(1, 1, 'Network Modernization 2026', 'active'),
(2, 2, 'Infrastructure Upgrade', 'active');