"""Step 7 — Results with visual table impact breakdown."""
import streamlit as st
import requests

API = "http://localhost:8000"

# Human-readable labels for table names
TABLE_LABELS = {
    "holding_companies": "Holding Companies",
    "billing_profiles": "Billing Profiles",
    "customers": "Customers",
    "orgs": "Organisations",
    "projects": "Projects",
    "addresses": "Addresses",
    "sites": "Sites",
    "site_locations": "Site Locations",
    "buildings": "Buildings",
    "floors": "Floors",
    "racks": "Racks",
    "taxonomy_towers": "Taxonomy Towers",
    "taxonomy_categories": "Taxonomy Categories",
    "taxonomy_sub_categories": "Taxonomy Sub-Categories",
    "product_models": "Product Models",
    "name_mappings": "Name Mappings",
    "assets": "Assets",
    "asset_switch": "Switch Details",
    "asset_router": "Router Details",
    "asset_wifi": "Wi-Fi Details",
    "asset_fwa": "FWA Details",
    "asset_security": "Security Appliance Details",
    "asset_mobile": "Mobile Device Details",
    "asset_iot": "IoT Device Details",
    "asset_edge_compute": "Edge Compute Details",
    "das": "DAS Details",
    "device_generic": "Generic Device Details",
    "asset_interfaces": "Network Interfaces",
    "circuits": "Circuits",
    "circuit_endpoints": "Circuit Endpoints",
    "network_links": "Network Links",
}

# Group tables into logical domains for display
DOMAINS = {
    "🏢 Governance": ["holding_companies", "billing_profiles", "customers", "orgs", "projects"],
    "📍 Physical Infrastructure": ["addresses", "sites", "site_locations", "buildings", "floors", "racks"],
    "📂 Taxonomy & Catalog": ["taxonomy_towers", "taxonomy_categories", "taxonomy_sub_categories", "product_models", "name_mappings"],
    "💻 Assets": ["assets", "asset_switch", "asset_router", "asset_wifi", "asset_fwa",
                  "asset_security", "asset_mobile", "asset_iot", "asset_edge_compute", "das", "device_generic"],
    "🔗 Connectivity": ["asset_interfaces", "circuits", "circuit_endpoints", "network_links"],
}


def render():
    st.title("Step 7 — Results")

    status = st.session_state.get("run_status") or {}
    run_id = st.session_state.get("run_id", "")
    table_impact: dict = status.get("table_impact") or {}

    # ── Top status banner ───────────────────────────────────────────────────
    final_status = status.get("status", "unknown")
    if final_status == "completed":
        st.success("Ingestion completed successfully.")
    elif final_status == "partial":
        st.warning("Ingestion completed with some errors.")
    elif final_status == "failed":
        st.error("Ingestion failed.")

    # ── Summary metrics ─────────────────────────────────────────────────────
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("File Rows", status.get("total_rows", 0))
    col2.metric("DB Records Inserted", status.get("inserted", 0))
    col3.metric("DB Records Updated", status.get("upserted", 0))
    col4.metric("Skipped", status.get("skipped", 0))
    col5.metric("Tables Affected", len(table_impact))

    st.divider()

    # ── Visual table impact breakdown ────────────────────────────────────────
    if table_impact:
        st.subheader("What was written to the database")
        st.caption("Each card shows a table that was touched, how many records were created or updated, and a sample of the data.")

        for domain_label, domain_tables in DOMAINS.items():
            # Only show domains that have at least one touched table
            touched = [t for t in domain_tables if t in table_impact]
            if not touched:
                continue

            st.markdown(f"**{domain_label}**")
            cols = st.columns(min(len(touched), 3))

            for i, table in enumerate(touched):
                info = table_impact[table]
                icon = info.get("icon", "📋")
                label = TABLE_LABELS.get(table, table.replace("_", " ").title())
                ins = info.get("inserted", 0)
                ups = info.get("upserted", 0)
                samples = info.get("samples", [])

                with cols[i % 3]:
                    with st.container(border=True):
                        st.markdown(f"{icon} **{label}**")

                        m1, m2 = st.columns(2)
                        if ins:
                            m1.metric("New", ins, delta=f"+{ins}", delta_color="normal")
                        if ups:
                            m2.metric("Updated", ups, delta=f"~{ups}", delta_color="off")

                        if samples:
                            with st.expander("Sample data"):
                                for s in samples:
                                    # Format as clean key: value lines
                                    lines = []
                                    for k, v in s.items():
                                        if v is not None:
                                            key_label = k.replace("_", " ").title()
                                            lines.append(f"**{key_label}:** {v}")
                                    st.markdown("  \n".join(lines))
                                    st.markdown("---")

            st.write("")  # spacing between domains

    else:
        st.info("No table impact data available for this run.")

    # ── Errors ───────────────────────────────────────────────────────────────
    errors = status.get("errors", [])
    if errors:
        st.divider()
        st.subheader(f"Row Errors ({len(errors)})")
        for e in errors[:100]:
            row_ref = f"Row {e.get('row', '?')}"
            if e.get("legacy_row_id"):
                row_ref += f" | legacy_row_id={e['legacy_row_id']}"
            if e.get("serial_number"):
                row_ref += f" | serial={e['serial_number']}"
            if e.get("facility_name"):
                row_ref += f" | site={e['facility_name']}"
            st.error(f"{row_ref}: {e.get('reason', '')}")
        if len(errors) > 100:
            st.write(f"... and {len(errors) - 100} more errors")

    # ── Actions ──────────────────────────────────────────────────────────────
    st.divider()
    col1, col2 = st.columns([1, 1])
    with col1:
        if status.get("rollback_available") and run_id:
            if st.button("Rollback This Run", type="secondary"):
                r = requests.post(f"{API}/upload/rollback/{run_id}", timeout=10)
                if r.status_code == 200:
                    st.success("Run rolled back.")
                    st.session_state.run_status["rollback_available"] = False
                    st.rerun()
                else:
                    st.error(f"Rollback failed: {r.text}")
    with col2:
        if st.button("Start New Upload", type="primary"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
