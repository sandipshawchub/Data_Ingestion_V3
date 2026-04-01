"""
Step 3b — Scope Resolution (shown only when scope is unresolved after sheet scan).

New entities are staged in session state — NOT written to DB yet.
Everything commits atomically when the user clicks Ingest.
"""
import streamlit as st
import requests

API = "http://localhost:8000"


def _get(path: str, params: dict = None):
    try:
        r = requests.get(f"{API}{path}", params=params, timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception:
        return []


def _pending() -> dict:
    if "pending_scope" not in st.session_state:
        st.session_state.pending_scope = {
            "holding_company": None,
            "customer": None,
            "org": None,
            "project": None,
        }
    return st.session_state.pending_scope


def _fetch_file_scope_hints():
    """Call /upload/extract-scope-hints and cache result in session state."""
    import io as _io
    if not st.session_state.get("file_bytes"):
        st.session_state.file_scope_hints = {}
        return
    try:
        r = requests.post(
            f"{API}/upload/extract-scope-hints",
            files={"file": (st.session_state.filename,
                            _io.BytesIO(st.session_state.file_bytes))},
            data={
                "sheet_name": st.session_state.get("selected_sheet") or "",
                "header_row": st.session_state.get("header_row", 0),
            },
            timeout=15,
        )
        st.session_state.file_scope_hints = r.json() if r.status_code == 200 else {}
    except Exception:
        st.session_state.file_scope_hints = {}


def render():
    st.title("Step 3b — Scope Resolution Required")

    scope_errors = st.session_state.get("scope_resolution_errors", [])
    pending = _pending()

    # ── Auto-detected scope from file ────────────────────────────────────────
    # Fetch hints from file once and cache
    if "file_scope_hints" not in st.session_state:
        _fetch_file_scope_hints()

    hints = st.session_state.get("file_scope_hints", {})

    if hints and scope_errors:
        # Hints were extracted from the file but entities don't exist in DB yet
        st.info(
            "Scope hint columns were found in your file, but these entities "
            "don't exist in the database yet."
        )
        st.markdown("**Found in file:**")
        cols = st.columns(4)
        labels = [
            ("🏢 Holding Company", hints.get("holding_company_name")),
            ("👤 Customer",        hints.get("customer_name")),
            ("🏗️ Org",             hints.get("org_name")),
            ("📋 Project",         hints.get("project_name")),
        ]
        for i, (label, val) in enumerate(labels):
            with cols[i]:
                st.markdown(f"**{label}**")
                st.markdown(val or "—")

        st.caption("These will be created as new entities — not saved until you click Ingest.")

        if st.button("✅ Use these values & continue", type="primary"):
            if hints.get("holding_company_name"):
                pending["holding_company"] = {"holding_company_name": hints["holding_company_name"]}
            if hints.get("customer_name"):
                pending["customer"] = {"customer_name": hints["customer_name"]}
            if hints.get("org_name"):
                pending["org"] = {"org_name": hints["org_name"]}
            if hints.get("project_name"):
                pending["project"] = {"project_name": hints["project_name"], "status": "active"}
            st.session_state.scope = {"holding_company_id": None, "customer_id": None,
                                       "org_id": None, "project_id": None}
            st.session_state.scope_resolver_done = True
            st.session_state.step = 4
            st.rerun()

        st.divider()
        st.markdown("Or manually select / create a different hierarchy below:")

    elif scope_errors:
        st.warning(
            "Scope hint columns were found in your file, but the referenced entities "
            "don't exist in the database yet.\n\n"
            + "\n".join(f"- {e}" for e in scope_errors[:5]) + "\n\n"
            "Select an existing project from the hierarchy below, or create new entities. "
            "New entities are **not saved yet** — everything commits atomically when you click Ingest."
        )
    else:
        st.warning(
            "No project scope was detected in your file.\n\n"
            "Select an existing project from the hierarchy below, or create new entities. "
            "New entities are **not saved yet** — everything commits atomically when you click Ingest."
        )

    st.divider()
    st.subheader("📁 Select or Create Project Hierarchy")

    # ── Level 1 — Holding Company ────────────────────────────────────────────
    hc_data = _get("/scope/holding-companies")
    hc_options = {h["holding_company_name"]: h["holding_company_id"] for h in hc_data}

    if pending["holding_company"]:
        staged = pending["holding_company"]["holding_company_name"]
        hc_options[f"{staged} *(new)*"] = "__pending__"

    col_icon, col_content = st.columns([0.05, 0.95])
    with col_icon:
        st.write("🏢")
    with col_content:
        hc_choice = st.selectbox(
            "Holding Company",
            ["— select or create new —"] + list(hc_options.keys()),
            key="sr_hc",
        )

    hc_id = hc_options.get(hc_choice)
    hc_is_pending = hc_id == "__pending__"
    if hc_is_pending:
        hc_id = None

    with st.expander("➕ Create new Holding Company"):
        new_hc_name = st.text_input("Holding Company Name", key="new_hc_name")
        new_hc_type = st.text_input("Type (optional)", key="new_hc_type")
        new_hc_region = st.text_input("Region (optional)", key="new_hc_region")
        if st.button("Stage Holding Company", key="btn_create_hc"):
            if not new_hc_name.strip():
                st.error("Name is required.")
            else:
                pending["holding_company"] = {
                    "holding_company_name": new_hc_name.strip(),
                    "holding_company_type": new_hc_type.strip() or None,
                    "region": new_hc_region.strip() or None,
                }
                st.success(f"Staged: {new_hc_name.strip()}")
                st.rerun()

    if hc_choice == "— select or create new —" and not pending["holding_company"]:
        st.stop()

    # ── Level 2 — Customer ───────────────────────────────────────────────────
    st.write("")
    col_icon, col_content = st.columns([0.08, 0.92])
    cust_data = _get("/scope/customers", {"holding_company_id": hc_id} if hc_id else None)
    cust_options = {c["customer_name"]: c["customer_id"] for c in cust_data}

    if pending["customer"]:
        staged = pending["customer"]["customer_name"]
        cust_options[f"{staged} *(new)*"] = "__pending__"

    with col_icon:
        st.write("└ 👤")
    with col_content:
        cust_choice = st.selectbox(
            "Customer",
            ["— select or create new —"] + list(cust_options.keys()),
            key="sr_cust",
        )

    cust_id = cust_options.get(cust_choice)
    cust_is_pending = cust_id == "__pending__"
    if cust_is_pending:
        cust_id = None

    with st.expander("➕ Create new Customer"):
        new_cust_name = st.text_input("Customer Name", key="new_cust_name")
        new_cust_industry = st.text_input("Industry (optional)", key="new_cust_industry")
        new_cust_segment = st.text_input("Segment (optional)", key="new_cust_segment")
        if st.button("Stage Customer", key="btn_create_cust"):
            if not new_cust_name.strip():
                st.error("Name is required.")
            else:
                pending["customer"] = {
                    "customer_name": new_cust_name.strip(),
                    "industry": new_cust_industry.strip() or None,
                    "customer_segment": new_cust_segment.strip() or None,
                }
                st.success(f"Staged: {new_cust_name.strip()}")
                st.rerun()

    if cust_choice == "— select or create new —" and not pending["customer"]:
        st.stop()

    # ── Level 3 — Org ────────────────────────────────────────────────────────
    st.write("")
    col_icon, col_content = st.columns([0.11, 0.89])
    org_data = _get("/scope/orgs", {"customer_id": cust_id} if cust_id else None)
    org_options = {o["org_name"]: o["org_id"] for o in org_data}

    if pending["org"]:
        staged = pending["org"]["org_name"]
        org_options[f"{staged} *(new)*"] = "__pending__"

    with col_icon:
        st.write("└─ 🏗️")
    with col_content:
        org_choice = st.selectbox(
            "Org",
            ["— select or create new —"] + list(org_options.keys()),
            key="sr_org",
        )

    org_id = org_options.get(org_choice)
    org_is_pending = org_id == "__pending__"
    if org_is_pending:
        org_id = None

    with st.expander("➕ Create new Org"):
        new_org_name = st.text_input("Org Name", key="new_org_name")
        new_org_type = st.text_input("Org Type (optional)", key="new_org_type")
        if st.button("Stage Org", key="btn_create_org"):
            if not new_org_name.strip():
                st.error("Name is required.")
            else:
                pending["org"] = {
                    "org_name": new_org_name.strip(),
                    "org_type": new_org_type.strip() or None,
                }
                st.success(f"Staged: {new_org_name.strip()}")
                st.rerun()

    if org_choice == "— select or create new —" and not pending["org"]:
        st.stop()

    # ── Level 4 — Project ────────────────────────────────────────────────────
    st.write("")
    col_icon, col_content = st.columns([0.14, 0.86])
    proj_data = _get("/scope/projects", {"org_id": org_id} if org_id else None)
    proj_options = {p["project_name"]: p["project_id"] for p in proj_data}

    if pending["project"]:
        staged = pending["project"]["project_name"]
        proj_options[f"{staged} *(new)*"] = "__pending__"

    with col_icon:
        st.write("└──📋")
    with col_content:
        proj_choice = st.selectbox(
            "Project",
            ["— select or create new —"] + list(proj_options.keys()),
            key="sr_proj",
        )

    proj_id = proj_options.get(proj_choice)
    proj_is_pending = proj_id == "__pending__"
    if proj_is_pending:
        proj_id = None

    with st.expander("➕ Create new Project"):
        new_proj_name = st.text_input("Project Name", key="new_proj_name")
        new_proj_status = st.selectbox(
            "Status", ["active", "draft", "inactive", "archived"], key="new_proj_status"
        )
        if st.button("Stage Project", key="btn_create_proj"):
            if not new_proj_name.strip():
                st.error("Name is required.")
            else:
                pending["project"] = {
                    "project_name": new_proj_name.strip(),
                    "status": new_proj_status,
                }
                st.success(f"Staged: {new_proj_name.strip()}")
                st.rerun()

    if proj_choice == "— select or create new —" and not pending["project"]:
        st.stop()

    # ── Confirmed ────────────────────────────────────────────────────────────
    st.divider()

    hc_label = hc_choice.replace(" *(new)*", "") if hc_choice != "— select or create new —" else (pending["holding_company"] or {}).get("holding_company_name", "?")
    cust_label = cust_choice.replace(" *(new)*", "") if cust_choice != "— select or create new —" else (pending["customer"] or {}).get("customer_name", "?")
    org_label = org_choice.replace(" *(new)*", "") if org_choice != "— select or create new —" else (pending["org"] or {}).get("org_name", "?")
    proj_label = proj_choice.replace(" *(new)*", "") if proj_choice != "— select or create new —" else (pending["project"] or {}).get("project_name", "?")

    st.success(
        f"Scope confirmed: **{hc_label}** › **{cust_label}** › **{org_label}** › **{proj_label}**"
    )

    staged_names = [v.get("holding_company_name") or v.get("customer_name") or v.get("org_name") or v.get("project_name")
                    for v in pending.values() if v]
    if staged_names:
        st.warning(f"Staged (not yet in DB): {', '.join(staged_names)} — will be created on Ingest.")

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("← Back to Sheet Detection"):
            st.session_state.scope_resolver_done = False
            st.session_state.step = 2
            st.rerun()
    with col2:
        if st.button("Confirm & Continue →", type="primary"):
            st.session_state.scope = {
                "holding_company_id": hc_id,
                "customer_id": cust_id,
                "org_id": org_id,
                "project_id": proj_id,
            }
            st.session_state.scope_resolver_done = True
            st.session_state.step = 4
            st.rerun()
