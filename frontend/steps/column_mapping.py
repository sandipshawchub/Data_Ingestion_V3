"""Step 4 — Column Mapping, grouped by target table."""
import streamlit as st
import requests
import io
from collections import defaultdict

API = "http://localhost:8000"
NOT_MAPPED = "— not mapped —"

TABLE_LABELS = {
    "holding_companies": "🏢 Holding Companies",
    "billing_profiles": "💳 Billing Profiles",
    "customers": "👤 Customers",
    "orgs": "🏗️ Orgs",
    "projects": "📋 Projects",
    "addresses": "📍 Addresses",
    "sites": "🏭 Sites",
    "site_locations": "📌 Site Locations",
    "buildings": "🏠 Buildings",
    "floors": "🪜 Floors",
    "racks": "🗄️ Racks",
    "taxonomy_towers": "🗼 Taxonomy Towers",
    "taxonomy_categories": "📂 Taxonomy Categories",
    "taxonomy_sub_categories": "📁 Taxonomy Sub-Categories",
    "product_models": "📦 Product Models",
    "name_mappings": "🔤 Name Mappings",
    "assets": "💻 Assets",
    "asset_switch": "🔀 Switch Details",
    "asset_router": "🌐 Router Details",
    "asset_wifi": "📶 Wi-Fi Details",
    "asset_fwa": "📡 FWA Details",
    "asset_security": "🔒 Security Details",
    "asset_mobile": "📱 Mobile Details",
    "asset_iot": "🔌 IoT Details",
    "asset_edge_compute": "⚡ Edge Compute Details",
    "das": "📻 DAS Details",
    "device_generic": "🖥️ Generic Device Details",
    "asset_interfaces": "🔗 Network Interfaces",
    "circuits": "⚡ Circuits",
    "circuit_endpoints": "🔌 Circuit Endpoints",
    "network_links": "🕸️ Network Links",
}


def render():
    st.title("Step 4 — Column Mapping")

    if not st.session_state.get("file_bytes"):
        st.error("No file uploaded.")
        return

    # Fetch suggestions (includes table info)
    if "mapping_suggestions" not in st.session_state:
        with st.spinner("Fetching column suggestions..."):
            r = requests.post(
                f"{API}/upload/suggest-mapping",
                files={"file": (st.session_state.filename, io.BytesIO(st.session_state.file_bytes))},
                data={
                    "sheet_name": st.session_state.selected_sheet or "",
                    "header_row": st.session_state.header_row,
                },
                timeout=30,
            )
            if r.status_code == 200:
                st.session_state.mapping_suggestions = r.json()
            else:
                st.error(f"Could not fetch suggestions: {r.text}")
                return

    # Fetch schema columns for dropdowns — build table-qualified labels
    if "schema_columns" not in st.session_state:
        r = requests.get(f"{API}/schema/tables", timeout=5)
        if r.status_code == 200:
            data = r.json()
            col_to_label: dict[str, str] = {}
            all_cols = []
            for t in data["tables"]:
                tname = t["table"]
                for c in t["columns"]:
                    if not c.get("system_generated"):
                        col = c["column"]
                        if col not in col_to_label:
                            col_to_label[col] = f"{tname} → {col}"
                            all_cols.append(col)
            st.session_state.schema_columns = sorted(set(all_cols))
            st.session_state.col_to_label = col_to_label
            st.session_state.fk_columns = set(data.get("fk_columns", []))
        else:
            st.session_state.schema_columns = []
            st.session_state.col_to_label = {}
            st.session_state.fk_columns = set()

    col_to_label: dict[str, str] = st.session_state.get("col_to_label", {})
    label_to_col = {v: k for k, v in col_to_label.items()}
    # Sort display options alphabetically by the full "table → column" label
    sorted_labels = sorted(col_to_label.values())
    display_options = [NOT_MAPPED] + sorted_labels

    suggestions = st.session_state.mapping_suggestions
    file_columns = suggestions.get("file_columns", [])

    # Build lookup: file_column → {suggested_schema_column, table}
    suggestion_map = {
        s["file_column"]: {
            "schema_col": s.get("suggested_schema_column"),
            "table": s.get("table"),
        }
        for s in suggestions.get("suggestions", [])
    }

    schema_options = [NOT_MAPPED] + st.session_state.schema_columns
    mappings = {}

    # Group file columns by their suggested target table
    grouped: dict[str, list[str]] = defaultdict(list)
    for fc in file_columns:
        table = suggestion_map.get(fc, {}).get("table") or "_unmapped"
        grouped[table].append(fc)

    st.caption(
        f"Your file has **{len(file_columns)} columns** mapped across "
        f"**{len([t for t in grouped if t != '_unmapped'])} tables**. "
        "Adjust any mapping using the dropdowns."
    )

    # Render grouped by table
    for table, cols in sorted(grouped.items(), key=lambda x: (x[0] == "_unmapped", x[0])):
        if table == "_unmapped":
            header = "❓ No suggestion — review manually"
        else:
            header = TABLE_LABELS.get(table, f"📋 {table.replace('_', ' ').title()}")

        st.markdown(f"**{header}**")

        for fc in cols:
            info = suggestion_map.get(fc, {})
            suggested = info.get("schema_col")
            suggested_label = col_to_label.get(suggested, suggested) if suggested else None
            default_idx = display_options.index(suggested_label) if suggested_label in display_options else 0
            chosen_label = st.selectbox(
                f"`{fc}`",
                display_options,
                index=default_idx,
                key=f"map_{fc}",
            )
            chosen_col = label_to_col.get(chosen_label) if chosen_label != NOT_MAPPED else None
            mappings[fc] = chosen_col

        st.write("")

    # Unmapped summary
    unmapped = [fc for fc, sc in mappings.items() if sc is None]
    if unmapped:
        st.warning(f"These columns will NOT be ingested: {', '.join(f'`{c}`' for c in unmapped)}")
        acknowledged = st.checkbox("I acknowledge these columns will be skipped", key="ack_unmapped")
    else:
        acknowledged = True

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("← Back"):
            del st.session_state["mapping_suggestions"]
            st.session_state.pop("schema_columns", None)
            st.session_state.pop("col_to_label", None)
            scope = st.session_state.get("scope", {})
            pending = st.session_state.get("pending_scope", {})
            if not scope.get("project_id") and not (pending and pending.get("project")):
                st.session_state.scope_resolver_done = False
                st.session_state.step = 3
            else:
                st.session_state.step = 2
            st.rerun()
    with col2:
        if acknowledged and st.button("Next →", type="primary"):
            st.session_state.column_mappings = [
                {"file_column": fc, "schema_column": sc}
                for fc, sc in mappings.items()
            ]
            st.session_state.step = 5
            st.rerun()
