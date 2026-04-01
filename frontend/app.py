"""
Streamlit frontend — 7-step asset ingestion upload flow.
Run with: streamlit run frontend/app.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st

st.set_page_config(page_title="Asset Ingestion", layout="wide")

# Import step modules
from frontend.steps import (
    scope_selection,
    file_upload,
    sheet_detection,
    scope_resolver_ui,
    column_mapping,
    validate,
    ingest,
    results,
)

STEPS = [
    "1. Scope Selection",
    "2. File Upload",
    "3. Sheet & Header Detection",
    "3b. Scope Resolution",
    "4. Column Mapping",
    "5. Validate",
    "6. Ingest",
    "7. Results",
]

# Session state initialisation
if "step" not in st.session_state:
    st.session_state.step = 0
if "scope" not in st.session_state:
    st.session_state.scope = {}
if "file_bytes" not in st.session_state:
    st.session_state.file_bytes = None
if "filename" not in st.session_state:
    st.session_state.filename = None
if "selected_sheet" not in st.session_state:
    st.session_state.selected_sheet = None
if "header_row" not in st.session_state:
    st.session_state.header_row = 0
if "column_mappings" not in st.session_state:
    st.session_state.column_mappings = []
if "scope_resolver_done" not in st.session_state:
    st.session_state.scope_resolver_done = False
if "run_id" not in st.session_state:
    st.session_state.run_id = None

# Sidebar progress
st.sidebar.title("Upload Progress")
for i, label in enumerate(STEPS):
    icon = "✅" if i < st.session_state.step else ("▶️" if i == st.session_state.step else "⬜")
    st.sidebar.write(f"{icon} {label}")

st.sidebar.divider()
if st.sidebar.button("Start Over"):
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()

# Route to current step
step = st.session_state.step
if step == 0:
    scope_selection.render()
elif step == 1:
    file_upload.render()
elif step == 2:
    sheet_detection.render()
elif step == 3:
    # After sheet detection: show scope resolver only if scope not resolved in Step 1
    # (neither an existing project selected nor a new one staged)
    if st.session_state.get("scope_resolver_done"):
        st.session_state.step = 4
        st.rerun()
    else:
        scope_resolver_ui.render()
elif step == 4:
    column_mapping.render()
elif step == 5:
    validate.render()
elif step == 6:
    ingest.render()
elif step == 7:
    results.render()
