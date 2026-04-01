"""Step 3 — Sheet & Header Detection."""
import streamlit as st
import requests
import io

API = "http://localhost:8000"


def render():
    st.title("Step 3 — Sheet & Header Detection")

    if not st.session_state.get("file_bytes"):
        st.error("No file uploaded. Go back to Step 2.")
        return

    # Call /upload/scan
    if "scan_result" not in st.session_state:
        with st.spinner("Scanning file..."):
            r = requests.post(
                f"{API}/upload/scan",
                files={"file": (st.session_state.filename, io.BytesIO(st.session_state.file_bytes))},
                timeout=30,
            )
            if r.status_code == 200:
                st.session_state.scan_result = r.json()
            else:
                st.error(f"Scan failed: {r.text}")
                return

    sheets = st.session_state.scan_result.get("sheets", [])

    st.subheader("Sheets found")
    selected_sheet = None
    selected_header_row = 0

    for sheet in sheets:
        label_color = {"HIGH": "🟢", "UNCERTAIN": "🟡", "NO MATCH": "🔴"}.get(
            sheet["relevance_label"], "⬜"
        )
        with st.expander(
            f"{label_color} {sheet['sheet_name']} — {sheet['rows']} rows — {sheet['relevance_label']}",
            expanded=sheet["relevance_label"] == "HIGH",
        ):
            st.write(f"Relevance score: `{sheet['relevance_score']}`")
            st.write(f"Detected headers: `{', '.join(sheet['suggested_headers'])}`")

            if sheet.get("forward_filled_columns"):
                st.warning(
                    f"Forward-filled columns (merged cells detected): "
                    f"{', '.join(sheet['forward_filled_columns'])}"
                )
            for w in sheet.get("warnings", []):
                st.warning(w)

            if sheet["relevance_label"] != "NO MATCH":
                if st.checkbox(f"Use this sheet", value=sheet["relevance_label"] == "HIGH",
                               key=f"use_{sheet['sheet_name']}"):
                    selected_sheet = sheet["sheet_name"]
                    selected_header_row = sheet.get("header_row_index", 0)
                    st.number_input(
                        "Header starts at row (0-indexed)",
                        min_value=0,
                        value=selected_header_row,
                        key=f"hrow_{sheet['sheet_name']}",
                    )

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("← Back"):
            del st.session_state["scan_result"]
            st.session_state.step = 1
            st.rerun()
    with col2:
        if st.button("Next →", type="primary"):
            if selected_sheet is None and sheets:
                selected_sheet = sheets[0]["sheet_name"]
            st.session_state.selected_sheet = selected_sheet
            st.session_state.header_row = st.session_state.get(
                f"hrow_{selected_sheet}", selected_header_row
            )
            # If scope already fully resolved (Mode A) or pending scope has a project, skip resolver
            scope = st.session_state.get("scope", {})
            pending = st.session_state.get("pending_scope", {})
            if scope.get("project_id") or (pending and pending.get("project")):
                st.session_state.scope_resolver_done = True
            else:
                # Try to pre-resolve scope from the file headers to get useful error messages
                _try_scope_precheck(selected_sheet, selected_header_row)
                st.session_state.scope_resolver_done = False
            st.session_state.step = 3
            st.rerun()


def _try_scope_precheck(sheet_name, header_row):
    """
    Quick scope pre-check: parse the file and attempt scope resolution.
    Stores any resolution errors in session state so the resolver UI
    can show a meaningful message (e.g. 'project found but not in DB').
    """
    import json
    try:
        r = requests.post(
            f"{API}/upload/validate",
            files={"file": (st.session_state.filename, io.BytesIO(st.session_state.file_bytes))},
            data={"request": json.dumps({
                "sheet_name": sheet_name,
                "header_row": header_row,
                "column_mappings": [],
                "scope": st.session_state.get("scope", {}),
                "pending_scope": {},
            })},
            timeout=15,
        )
        if r.status_code == 200:
            report = r.json()
            scope_errors = [
                e["reason"] for e in report.get("errors", [])
                if "not found in database" in e.get("reason", "").lower()
            ]
            st.session_state.scope_resolution_errors = scope_errors
        else:
            st.session_state.scope_resolution_errors = []
    except Exception:
        st.session_state.scope_resolution_errors = []
