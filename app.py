from __future__ import annotations

import pandas as pd
import streamlit as st

from brats_web.validation import SpectrumValidationError, validate_spectrum

st.set_page_config(page_title="BRATS Web", page_icon="📡", layout="wide")

EXAMPLE = pd.DataFrame(
    {
        "frequency_MHz": [234.6, 612.6, 1387.4, 2999.3],
        "flux_mJy": [766.0, 417.0, 155.0, 67.0],
        "error_mJy": [93.0, 29.0, 12.0, 2.0],
    }
)

st.title("BRATS Web")
st.caption("A web interface for the original BRATS radio-galaxy analysis software.")

st.info(
    "Development scaffold: spectrum input and validation are implemented. "
    "The original BRATS execution engine has not yet been connected."
)

with st.sidebar:
    st.header("Analysis")
    st.write("Initial target: integrated spectral-ageing fit")
    st.write("BRATS command: fitintegrated")
    st.write("Model: JP (first implementation target)")

st.subheader("Integrated spectrum")
st.write(
    "Enter frequency, flux density, and 1σ uncertainty. "
    "The interface converts MHz/mJy to Hz/Jy when the BRATS adapter is implemented."
)

uploaded = st.file_uploader("Upload spectrum CSV", type=["csv"])
initial_data = EXAMPLE.copy()

if uploaded is not None:
    try:
        initial_data = pd.read_csv(uploaded)
    except Exception as exc:
        st.error(f"Could not read the CSV: {exc}")

edited = st.data_editor(
    initial_data,
    num_rows="dynamic",
    hide_index=True,
    use_container_width=True,
    column_config={
        "frequency_MHz": st.column_config.NumberColumn("Frequency (MHz)", format="%.6f"),
        "flux_mJy": st.column_config.NumberColumn("Flux density (mJy)", format="%.6f"),
        "error_mJy": st.column_config.NumberColumn("1σ uncertainty (mJy)", format="%.6f"),
    },
)

try:
    clean_rows = validate_spectrum(edited.to_dict(orient="records"))
except SpectrumValidationError as exc:
    st.error(str(exc))
else:
    st.success(f"Input valid: {len(clean_rows)} measurements.")
    st.dataframe(pd.DataFrame(clean_rows), use_container_width=True)

with st.expander("Next implementation step"):
    st.write(
        "The next task is to build the original BRATS executable in a reproducible "
        "Linux container, then connect this validated input to fitintegrated. "
        "No model values or fit statistics are fabricated by this scaffold."
    )
