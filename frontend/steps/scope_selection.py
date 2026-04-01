"""
Step 1 — Scope Selection.

Existing entities are selected from dropdowns.
New entities are staged in session state (pending_scope) — NOT written to DB yet.
Everything commits atomically when the user clicks Ingest in Step 6.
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
    """Return the pending_scope dict from session state, initialising if needed."""
    if "pending_scope" not in st.session_state:
        st.session_state.pending_scope = {
            "holding_company": None,
            "customer": None,
            "org": None,
            "project": None,
        }
    return st.session_state.pending_scope


def render():
    st.title("Step 1 — Scope Selection")
    st.caption("Optional — skip if you want the system to detect scope from the file.")
    st.info(
        "New entities created here are **not saved to the database yet**. "
        "Everything is committed in one transaction when you click Ingest.",
        icon="ℹ️",
    )

    pending = _pending()

    # ── Holding Company ──────────────────────────────────────────────────────
    hc_data = _get("/scope/holding-companies")
    hc_options = {h["holding_company_name"]: h["holding_company_id"] for h in hc_data}

    # If a pending HC was staged, add it to the options with a *(new)* marker
    if pending["holding_company"]:
        staged_hc = pending["holding_company"]["holding_company_name"]
        hc_options[f"{staged_hc} *(new)*"] = "__pending__"

    hc_choice = st.selectbox(
        "🏢 Holding Company",
        ["— not specified —"] + list(hc_options.keys()),
        key="hc_select",
    )
    hc_id = hc_options.get(hc_choice)
    hc_is_pending = hc_id == "__pending__"
    if hc_is_pending:
        hc_id = None  # no real ID yet

    with st.expander("➕ Create new Holding Company"):
        new_hc_name = st.text_input("Name", key="ss_new_hc_name")
        new_hc_type = st.text_input("Type (optional)", key="ss_new_hc_type")
        new_hc_region = st.text_input("Region (optional)", key="ss_new_hc_region")
        if st.button("Stage Holding Company", key="ss_btn_hc"):
            if not new_hc_name.strip():
                st.error("Name is required.")
            else:
                pending["holding_company"] = {
                    "holding_company_name": new_hc_name.strip(),
                    "holding_company_type": new_hc_type.strip() or None,
                    "region": new_hc_region.strip() or None,
                }
                st.success(f"Staged: {new_hc_name.strip()} — will be created on Ingest.")
                st.rerun()

    # ── Customer ─────────────────────────────────────────────────────────────
    st.write("")
    cust_data = _get("/scope/customers", {"holding_company_id": hc_id} if hc_id else None)
    cust_options = {c["customer_name"]: c["customer_id"] for c in cust_data}

    if pending["customer"]:
        staged_cust = pending["customer"]["customer_name"]
        cust_options[f"{staged_cust} *(new)*"] = "__pending__"

    cust_choice = st.selectbox(
        "👤 Customer",
        ["— not specified —"] + list(cust_options.keys()),
        key="cust_select",
    )
    cust_id = cust_options.get(cust_choice)
    cust_is_pending = cust_id == "__pending__"
    if cust_is_pending:
        cust_id = None

    with st.expander("➕ Create new Customer"):
        new_cust_name = st.text_input("Name", key="ss_new_cust_name")
        new_cust_industry = st.text_input("Industry (optional)", key="ss_new_cust_industry")
        new_cust_segment = st.text_input("Segment (optional)", key="ss_new_cust_segment")
        if st.button("Stage Customer", key="ss_btn_cust"):
            if not new_cust_name.strip():
                st.error("Name is required.")
            else:
                pending["customer"] = {
                    "customer_name": new_cust_name.strip(),
                    "industry": new_cust_industry.strip() or None,
                    "customer_segment": new_cust_segment.strip() or None,
                }
                st.success(f"Staged: {new_cust_name.strip()} — will be created on Ingest.")
                st.rerun()

    # ── Org ──────────────────────────────────────────────────────────────────
    st.write("")
    org_data = _get("/scope/orgs", {"customer_id": cust_id} if cust_id else None)
    org_options = {o["org_name"]: o["org_id"] for o in org_data}

    if pending["org"]:
        staged_org = pending["org"]["org_name"]
        org_options[f"{staged_org} *(new)*"] = "__pending__"

    org_choice = st.selectbox(
        "🏗️ Org",
        ["— not specified —"] + list(org_options.keys()),
        key="org_select",
    )
    org_id = org_options.get(org_choice)
    org_is_pending = org_id == "__pending__"
    if org_is_pending:
        org_id = None

    with st.expander("➕ Create new Org"):
        new_org_name = st.text_input("Name", key="ss_new_org_name")
        new_org_type = st.text_input("Org Type (optional)", key="ss_new_org_type")
        if st.button("Stage Org", key="ss_btn_org"):
            if not new_org_name.strip():
                st.error("Name is required.")
            else:
                pending["org"] = {
                    "org_name": new_org_name.strip(),
                    "org_type": new_org_type.strip() or None,
                }
                st.success(f"Staged: {new_org_name.strip()} — will be created on Ingest.")
                st.rerun()

    # ── Project ──────────────────────────────────────────────────────────────
    st.write("")
    proj_data = _get("/scope/projects", {"org_id": org_id} if org_id else None)
    proj_options = {p["project_name"]: p["project_id"] for p in proj_data}

    if pending["project"]:
        staged_proj = pending["project"]["project_name"]
        proj_options[f"{staged_proj} *(new)*"] = "__pending__"

    proj_choice = st.selectbox(
        "📋 Project",
        ["— not specified —"] + list(proj_options.keys()),
        key="proj_select",
    )
    proj_id = proj_options.get(proj_choice)
    proj_is_pending = proj_id == "__pending__"
    if proj_is_pending:
        proj_id = None

    with st.expander("➕ Create new Project"):
        new_proj_name = st.text_input("Name", key="ss_new_proj_name")
        new_proj_status = st.selectbox(
            "Status", ["active", "draft", "inactive", "archived"], key="ss_new_proj_status"
        )
        if st.button("Stage Project", key="ss_btn_proj"):
            if not new_proj_name.strip():
                st.error("Name is required.")
            else:
                pending["project"] = {
                    "project_name": new_proj_name.strip(),
                    "status": new_proj_status,
                }
                st.success(f"Staged: {new_proj_name.strip()} — will be created on Ingest.")
                st.rerun()

    # ── Staged summary ───────────────────────────────────────────────────────
    staged = [v["holding_company_name"] if k == "holding_company" else
              v.get("customer_name") or v.get("org_name") or v.get("project_name")
              for k, v in pending.items() if v]
    if staged:
        st.write("")
        st.warning(
            f"Staged (not yet in DB): {', '.join(staged)}  \n"
            "These will be created atomically when you click **Ingest**."
        )

    # ── Mode indicator ───────────────────────────────────────────────────────
    st.write("")
    fully_resolved = bool(proj_id or proj_is_pending)
    if fully_resolved:
        st.success("Mode A — full scope confirmed. File scanning will be skipped.")
    else:
        st.info("Mode B — scope not fully specified. The system will scan the file for scope hints.")

    # ── Next ─────────────────────────────────────────────────────────────────
    if st.button("Next →", type="primary"):
        st.session_state.scope = {
            "holding_company_id": hc_id,
            "customer_id": cust_id,
            "org_id": org_id,
            "project_id": proj_id,
        }
        # pending_scope already in session state — passed to ingest later
        st.session_state.step = 1
        st.rerun()
