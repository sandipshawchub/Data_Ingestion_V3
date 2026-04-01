"""Step 2 — File Upload."""
import streamlit as st


def render():
    st.title("Step 2 — File Upload")
    st.caption("Accepted formats: CSV, Excel (.xlsx). Max 50 MB.")

    uploaded = st.file_uploader(
        "Choose a file",
        type=["csv", "xlsx"],
        accept_multiple_files=False,
    )

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("← Back"):
            st.session_state.step = 0
            st.rerun()
    with col2:
        if uploaded and st.button("Next →", type="primary"):
            st.session_state.file_bytes = uploaded.read()
            st.session_state.filename = uploaded.name
            st.session_state.step = 2
            st.rerun()

    if uploaded:
        size_mb = len(uploaded.getvalue()) / (1024 * 1024)
        st.write(f"File: `{uploaded.name}` — {size_mb:.2f} MB")
        if size_mb > 50:
            st.error("File exceeds 50 MB limit.")
