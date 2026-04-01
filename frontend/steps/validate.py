"""Step 5 — Validate with inline row editor for error rows."""
import streamlit as st
import requests
import io
import json
import pandas as pd

API = "http://localhost:8000"

# Mandatory fields that must be present for an asset row to be valid
MANDATORY_FIELDS = ["legacy_row_id", "serial_number"]


def render():
    st.title("Step 5 — Validate")

    if not st.session_state.get("file_bytes"):
        st.error("No file uploaded.")
        return

    report = st.session_state.get("validation_report")
    if report is None:
        if st.button("Run Validation", type="primary"):
            _run_validation()
    else:
        _show_report(report)


def _run_validation():
    req = {
        "sheet_name": st.session_state.selected_sheet,
        "header_row": st.session_state.header_row,
        "column_mappings": st.session_state.column_mappings,
        "scope": st.session_state.scope,
        "pending_scope": st.session_state.get("pending_scope") or {},
    }
    with st.spinner("Validating..."):
        try:
            r = requests.post(
                f"{API}/upload/validate",
                files={"file": (st.session_state.filename, io.BytesIO(st.session_state.file_bytes))},
                data={"request": json.dumps(req)},
                timeout=60,
            )
        except requests.exceptions.ConnectionError:
            st.error("Cannot reach backend at http://localhost:8000 — is the server running?")
            return
        except Exception as e:
            st.error(f"Request failed: {e}")
            return

    if r.status_code == 200:
        report = r.json()
        if report is None:
            st.error("Backend returned an empty response.")
            return
        st.session_state.validation_report = report
        # Fetch parsed rows for the editor if there are errors
        if report.get("errors"):
            _fetch_parsed_rows(req)
        st.rerun()
    else:
        st.error(f"Validation failed ({r.status_code}): {r.text}")


def _fetch_parsed_rows(req: dict):
    """Fetch the actual parsed row data so we can show it in the editor."""
    try:
        r = requests.post(
            f"{API}/upload/parsed-rows",
            files={"file": (st.session_state.filename, io.BytesIO(st.session_state.file_bytes))},
            data={"request": json.dumps(req)},
            timeout=30,
        )
        if r.status_code == 200:
            st.session_state.parsed_rows = r.json().get("rows", [])
        else:
            st.session_state.parsed_rows = []
    except Exception:
        st.session_state.parsed_rows = []


def _show_report(report: dict):
    total = report.get("total_rows", 0)
    valid = report.get("valid_rows", 0)
    errors = report.get("errors", [])
    warnings = report.get("warnings", [])
    unmapped = report.get("unmapped_columns", [])

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Rows", total)
    col2.metric("Valid Rows", valid)
    col3.metric("Errors", len(errors))

    # Scope status
    if report.get("scope_resolved"):
        proj_id = report.get("resolved_project_id")
        pending = st.session_state.get("pending_scope") or {}
        if proj_id:
            st.success(f"Scope resolved → Project ID: {proj_id}")
        elif pending.get("project"):
            proj_name = pending["project"].get("project_name", "new project")
            st.success(f"Scope resolved → New project staged: \"{proj_name}\" (will be created on Ingest)")
    else:
        st.error("Scope could not be resolved. Return to Step 1 and select a project.")

    if unmapped:
        st.warning(f"Unmapped columns (will not be ingested): {', '.join(unmapped)}")

    # ── Error section with inline editor ─────────────────────────────────────
    if errors:
        st.divider()
        st.subheader(f"❌ Errors ({len(errors)})")
        st.caption(
            "The rows below have missing mandatory fields. "
            "Fill in the required values directly in the table, then click **Apply Fixes & Re-validate**."
        )

        # Show which fields are causing errors
        error_reasons = list({e["reason"] for e in errors})
        for reason in error_reasons[:5]:
            st.error(reason)

        # Build editable dataframe from error rows
        parsed_rows = st.session_state.get("parsed_rows", [])
        error_row_nums = {e["row"] for e in errors if e.get("row", 0) > 0}

        if parsed_rows and error_row_nums:
            st.markdown("**Rows with errors — edit below:**")

            # Build df of only error rows
            error_rows_data = []
            for i, row in enumerate(parsed_rows, start=1):
                if i in error_row_nums:
                    row_display = {"_row_num": i}
                    row_display.update({k: (v if v is not None else "") for k, v in row.items()})
                    error_rows_data.append(row_display)

            if error_rows_data:
                df = pd.DataFrame(error_rows_data)
                # Highlight mandatory columns
                mandatory_present = [c for c in MANDATORY_FIELDS if c in df.columns]

                edited_df = st.data_editor(
                    df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "_row_num": st.column_config.NumberColumn("Row #", disabled=True, width="small"),
                        **{col: st.column_config.TextColumn(
                            col,
                            help="⚠️ Required — must not be empty" if col in mandatory_present else None,
                        ) for col in mandatory_present},
                    },
                    key="error_row_editor",
                )

                if st.button("✅ Apply Fixes & Re-validate", type="primary"):
                    # Merge edited rows back into parsed_rows
                    edited_map = {int(r["_row_num"]): r for _, r in edited_df.iterrows()}
                    updated_rows = []
                    for i, row in enumerate(parsed_rows, start=1):
                        if i in edited_map:
                            merged = dict(row)
                            for k, v in edited_map[i].items():
                                if k != "_row_num" and str(v).strip() != "":
                                    merged[k] = v
                            updated_rows.append(merged)
                        else:
                            updated_rows.append(row)

                    st.session_state.row_overrides = updated_rows
                    st.session_state.parsed_rows = updated_rows
                    _run_validation_with_overrides(updated_rows)

        elif len(errors) <= 50:
            for e in errors:
                st.error(f"Row {e['row']}: {e['reason']}")
        else:
            for e in errors[:50]:
                st.error(f"Row {e['row']}: {e['reason']}")
            st.write(f"... and {len(errors) - 50} more errors")

    if warnings:
        with st.expander(f"Warnings ({len(warnings)})"):
            for w in warnings[:100]:
                st.warning(f"Row {w['row']}: {w['reason']}")

    st.divider()
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("← Back"):
            del st.session_state["validation_report"]
            st.session_state.pop("parsed_rows", None)
            st.session_state.pop("row_overrides", None)
            st.session_state.step = 4
            st.rerun()
    with col2:
        if st.button("Re-validate"):
            del st.session_state["validation_report"]
            st.session_state.pop("parsed_rows", None)
            st.rerun()
    with col3:
        can_ingest = report.get("scope_resolved") and len(errors) == 0
        if can_ingest:
            if st.button("Proceed to Ingest →", type="primary"):
                st.session_state.step = 6
                st.rerun()
        else:
            st.button("Proceed to Ingest →", disabled=True,
                      help="Fix all errors and resolve scope before ingesting")


def _run_validation_with_overrides(rows: list[dict]):
    """Re-validate using the user-edited rows passed directly as JSON (no file re-parse)."""
    req = {
        "sheet_name": st.session_state.selected_sheet,
        "header_row": st.session_state.header_row,
        "column_mappings": st.session_state.column_mappings,
        "scope": st.session_state.scope,
        "pending_scope": st.session_state.get("pending_scope") or {},
        "row_overrides": rows,
    }
    with st.spinner("Re-validating with your fixes..."):
        try:
            r = requests.post(
                f"{API}/upload/validate-overrides",
                json=req,
                timeout=60,
            )
        except Exception as e:
            st.error(f"Re-validation failed: {e}")
            return

    if r.status_code == 200:
        report = r.json()
        st.session_state.validation_report = report
        # Keep parsed_rows for the editor if there are still errors
        if not report.get("errors"):
            st.session_state.pop("parsed_rows", None)
        st.rerun()
    else:
        st.error(f"Re-validation failed ({r.status_code}): {r.text}")
