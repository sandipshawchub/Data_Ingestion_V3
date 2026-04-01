"""Step 6 — Ingest: pre-flight preview then commit."""
import streamlit as st
import requests
import io
import json
import time

API = "http://localhost:8000"

DOMAIN_GROUPS = {
    "🏛️ Governance & Scope":      ["holding_companies", "customers", "orgs", "projects", "billing_profiles"],
    "🏭 Physical Infrastructure": ["addresses", "sites", "site_locations", "buildings", "floors", "racks"],
    "🗂️ Taxonomy & Catalog":      ["taxonomy_towers", "taxonomy_categories", "taxonomy_sub_categories", "product_models", "name_mappings"],
    "💻 Assets":                  ["assets", "asset_switch", "asset_router", "asset_wifi", "asset_fwa",
                                   "asset_security", "asset_mobile", "asset_iot", "asset_edge_compute", "das", "device_generic"],
    "🔗 Connectivity":            ["asset_interfaces", "circuits", "circuit_endpoints", "network_links"],
}

TABLE_LABELS = {
    "holding_companies": "Holding Companies", "customers": "Customers", "orgs": "Orgs",
    "projects": "Projects", "billing_profiles": "Billing Profiles",
    "addresses": "Addresses", "sites": "Sites", "site_locations": "Site Locations",
    "buildings": "Buildings", "floors": "Floors", "racks": "Racks",
    "taxonomy_towers": "Taxonomy Towers", "taxonomy_categories": "Categories",
    "taxonomy_sub_categories": "Sub-Categories", "product_models": "Product Models",
    "name_mappings": "Name Mappings",
    "assets": "Assets", "asset_switch": "Switches", "asset_router": "Routers",
    "asset_wifi": "WiFi APs", "asset_fwa": "FWA Devices", "asset_security": "Security Appliances",
    "asset_mobile": "Mobile Devices", "asset_iot": "IoT Devices",
    "asset_edge_compute": "Edge Compute", "das": "DAS", "device_generic": "Generic Devices",
    "asset_interfaces": "Interfaces", "circuits": "Circuits",
    "circuit_endpoints": "Circuit Endpoints", "network_links": "Network Links",
}


def render():
    st.title("Step 6 — Ingest")

    if st.session_state.get("run_id"):
        _poll_status(st.session_state.run_id)
        return

    # Fetch preview once and cache
    if "preview_result" not in st.session_state:
        _fetch_preview()
        return

    _show_preflight()


def _fetch_preview():
    req = {
        "sheet_name": st.session_state.selected_sheet,
        "header_row": st.session_state.header_row,
        "column_mappings": st.session_state.column_mappings,
        "scope": st.session_state.scope,
        "pending_scope": st.session_state.get("pending_scope") or {},
    }
    with st.spinner("Calculating exact table impact..."):
        try:
            r = requests.post(
                f"{API}/upload/preview",
                files={"file": (st.session_state.filename, io.BytesIO(st.session_state.file_bytes))},
                data={"request": json.dumps(req)},
                timeout=60,
            )
            st.session_state.preview_result = r.json() if r.status_code == 200 else {}
        except Exception:
            st.session_state.preview_result = {}
    st.rerun()


def _show_preflight():
    report = st.session_state.get("validation_report") or {}
    preview = st.session_state.get("preview_result") or {}
    scope = st.session_state.get("scope") or {}
    pending = st.session_state.get("pending_scope") or {}
    mappings = st.session_state.get("column_mappings") or []
    filename = st.session_state.get("filename", "—")

    total = report.get("total_rows", 0)
    valid = report.get("valid_rows", 0)
    errors = len(report.get("errors", []))
    warnings = len(report.get("warnings", []))

    st.markdown("### Pre-flight Summary")
    st.caption("Review exactly what will be committed to the database before you proceed.")

    # ── Row counts ───────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📄 File", filename)
    c2.metric("📊 Total Rows", total)
    c3.metric("✅ Valid Rows", valid)
    c4.metric("❌ Errors", errors, delta=f"-{errors}" if errors else None,
              delta_color="inverse" if errors else "off")

    st.divider()

    # ── Scope ────────────────────────────────────────────────────────────────
    st.markdown("#### 🎯 Scope")

    def _label(key_real, key_pending, name_field):
        real_id = scope.get(key_real)
        staged = pending.get(key_pending)
        if real_id:
            return f"ID {real_id}"
        if staged:
            return f"**{staged.get(name_field, '?')}** *(new)*"
        return "—"

    proj_id = scope.get("project_id") or report.get("resolved_project_id")
    staged_proj = pending.get("project")
    proj_label = (f"ID {proj_id}" if proj_id
                  else f"**{staged_proj.get('project_name','?')}** *(new)*" if staged_proj
                  else "⚠️ Not resolved")

    sc = st.columns(4)
    sc[0].markdown(f"🏢 **Holding Co.**\n\n{_label('holding_company_id','holding_company','holding_company_name')}")
    sc[1].markdown(f"👤 **Customer**\n\n{_label('customer_id','customer','customer_name')}")
    sc[2].markdown(f"🏗️ **Org**\n\n{_label('org_id','org','org_name')}")
    sc[3].markdown(f"📋 **Project**\n\n{proj_label}")

    staged_names = [v.get("holding_company_name") or v.get("customer_name") or
                    v.get("org_name") or v.get("project_name")
                    for v in pending.values() if v]
    if staged_names:
        st.info(f"New entities to be created: **{', '.join(staged_names)}**  \n"
                "These do not exist in the database yet — inserted as part of this transaction.")

    st.divider()

    # ── Column mapping ───────────────────────────────────────────────────────
    st.markdown("#### 🗺️ Column Mapping")
    mapped = [(m["file_column"], m["schema_column"]) for m in mappings if m.get("schema_column")]
    all_unmapped = list(dict.fromkeys(
        [m["file_column"] for m in mappings if not m.get("schema_column")] +
        report.get("unmapped_columns", [])
    ))

    mc1, mc2 = st.columns(2)
    mc1.metric("Mapped Columns", len(mapped))
    mc2.metric("Unmapped (skipped)", len(all_unmapped))

    if mapped:
        with st.expander(f"View {len(mapped)} mapped columns"):
            for fc, sc_col in mapped:
                st.markdown(f"- `{fc}` → `{sc_col}`")
    if all_unmapped:
        with st.expander(f"⚠️ {len(all_unmapped)} columns will NOT be ingested"):
            for col in all_unmapped:
                st.markdown(f"- `{col}`")

    st.divider()

    # ── Exact table impact from dry-run ──────────────────────────────────────
    st.markdown("#### 🗄️ Exact Table Impact")
    st.caption("Computed from a dry-run — these are the exact rows that will be written.")

    table_impact = preview.get("table_impact", {})

    if table_impact:
        for domain, tables in DOMAIN_GROUPS.items():
            domain_tables = {t: table_impact[t] for t in tables if t in table_impact}
            if not domain_tables:
                continue

            st.markdown(f"**{domain}**")
            cols = st.columns(min(len(domain_tables), 4))
            for i, (tname, tdata) in enumerate(domain_tables.items()):
                ins = tdata.get("inserted", 0)
                ups = tdata.get("upserted", 0)
                icon = tdata.get("icon", "📋")
                label = TABLE_LABELS.get(tname, tname.replace("_", " ").title())
                samples = tdata.get("samples", [])

                badge_ins = f'<span style="background:#d4edda;color:#155724;padding:2px 8px;border-radius:12px;font-size:0.75rem">+{ins} new</span>' if ins else ""
                badge_ups = f'<span style="background:#fff3cd;color:#856404;padding:2px 8px;border-radius:12px;font-size:0.75rem">↻{ups} updated</span>' if ups else ""

                with cols[i % 4]:
                    st.markdown(
                        f"""<div style="background:#f8f9ff;border:1px solid #dde3f5;border-radius:10px;padding:12px;margin-bottom:8px">
<div style="font-size:1.4rem;text-align:center">{icon}</div>
<div style="font-weight:600;text-align:center;font-size:0.85rem;margin:4px 0">{label}</div>
<div style="text-align:center">{badge_ins} {badge_ups}</div>
</div>""",
                        unsafe_allow_html=True,
                    )
                    if samples:
                        with st.expander("Sample data"):
                            for s in samples:
                                lines = "  \n".join(
                                    f"**{k.replace('_',' ').title()}:** {v}"
                                    for k, v in s.items() if v is not None
                                )
                                st.markdown(lines)
                                st.markdown("---")
            st.write("")
    else:
        st.warning("Preview returned no table impact — the dry-run may have failed. Check your mappings and try refreshing.")

    st.divider()

    # ── Warnings / errors ────────────────────────────────────────────────────
    if warnings:
        with st.expander(f"⚠️ {warnings} warnings from validation"):
            for w in report.get("warnings", [])[:20]:
                st.warning(f"Row {w['row']}: {w['reason']}")
    if errors:
        st.error(f"❌ {errors} errors — affected rows will be skipped during ingest.")
        with st.expander("View errors"):
            for e in report.get("errors", [])[:20]:
                st.error(f"Row {e['row']}: {e['reason']}")

    st.divider()

    # ── Actions ──────────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("← Back"):
            st.session_state.pop("preview_result", None)
            st.session_state.step = 5
            st.rerun()
    with col2:
        if st.button("🔄 Refresh Preview"):
            st.session_state.pop("preview_result", None)
            st.rerun()
    with col3:
        if st.button("🚀 Ingest Now", type="primary"):
            _start_ingest()


def _start_ingest():
    # If user fixed rows via the inline editor, use those overrides
    row_overrides = st.session_state.get("row_overrides")

    if row_overrides:
        req = {
            "scope": st.session_state.scope,
            "pending_scope": st.session_state.get("pending_scope") or {},
            "row_overrides": row_overrides,
        }
        with st.spinner("Starting ingestion..."):
            r = requests.post(
                f"{API}/upload/ingest-overrides",
                json=req,
                timeout=30,
            )
    else:
        req = {
            "sheet_name": st.session_state.selected_sheet,
            "header_row": st.session_state.header_row,
            "column_mappings": st.session_state.column_mappings,
            "scope": st.session_state.scope,
            "pending_scope": st.session_state.get("pending_scope") or {},
        }
        with st.spinner("Starting ingestion..."):
            r = requests.post(
                f"{API}/upload/ingest",
                files={"file": (st.session_state.filename, io.BytesIO(st.session_state.file_bytes))},
                data={"request": json.dumps(req)},
                timeout=30,
            )

    if r.status_code == 200:
        st.session_state.run_id = r.json()["run_id"]
        st.rerun()
    else:
        st.error(f"Ingest failed to start: {r.text}")


def _poll_status(run_id: str):
    placeholder = st.empty()
    for _ in range(120):
        r = requests.get(f"{API}/upload/status/{run_id}", timeout=5)
        if r.status_code != 200:
            st.error("Could not fetch run status.")
            return
        status = r.json()
        with placeholder.container():
            st.write(f"Status: **{status['status']}**")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total", status["total_rows"])
            c2.metric("Inserted", status["inserted"])
            c3.metric("Upserted", status["upserted"])
            c4.metric("Skipped", status["skipped"])

        if status["status"] in ("completed", "partial", "failed"):
            st.session_state.run_status = status
            st.session_state.step = 7
            st.rerun()
            return

        time.sleep(2)

    st.warning("Timed out waiting for ingestion to complete.")
