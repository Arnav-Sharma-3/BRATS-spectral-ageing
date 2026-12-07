from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

from brats_backend.runner import run_integrated_fit, BratsNotConfiguredError

st.set_page_config(
    page_title="BRATS Spectral Ageing",
    page_icon="📡",
    layout="wide",
)

DEFAULT_DATA = pd.DataFrame(
    {
        "frequency_MHz": [234.6, 612.6, 1387.4, 2999.3],
        "flux_mJy": [766.0, 417.0, 155.0, 67.0],
        "error_mJy": [93.0, 29.0, 12.0, 2.0],
    }
)


def validate_spectrum(frame: pd.DataFrame) -> pd.DataFrame:
    required = ["frequency_MHz", "flux_mJy", "error_mJy"]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    clean = frame[required].copy()
    for column in required:
        clean[column] = pd.to_numeric(clean[column], errors="coerce")

    if clean.isna().any().any():
        raise ValueError("All spectrum cells must contain numeric values.")
    if (clean["frequency_MHz"] <= 0).any():
        raise ValueError("Frequencies must be positive.")
    if (clean["flux_mJy"] <= 0).any():
        raise ValueError("Flux densities must be positive.")
    if (clean["error_mJy"] <= 0).any():
        raise ValueError("Uncertainties must be positive.")
    if len(clean) < 3:
        raise ValueError("Enter at least three integrated-flux measurements.")

    return clean.sort_values("frequency_MHz").reset_index(drop=True)


st.title("BRATS Spectral Ageing")
st.caption(
    "Streamlit frontend for integrated radio-spectrum fitting with the "
    "BRATS spectral-ageing software."
)

with st.sidebar:
    st.header("BRATS environment")
    executable_default = os.environ.get("BRATS_EXECUTABLE", "")
    executable = st.text_input(
        "BRATS executable",
        value=executable_default,
        placeholder="/home/<user>/brats/brats",
        help="Path to the BRATS executable on the machine running Streamlit.",
    )
    pgplot_default = os.environ.get("PGPLOT_DIR", "")
    pgplot_dir = st.text_input(
        "PGPLOT_DIR",
        value=pgplot_default,
        placeholder="/usr/lib/pgplot5/",
    )
    st.divider()
    st.info(
        "Live execution is not enabled until the verified command sequence "
        "from the working BRATS automation script is added to the backend."
    )

input_tab, results_tab, about_tab = st.tabs(
    ["Input & fitting", "Results", "About"]
)

with input_tab:
    st.subheader("Source and fit configuration")

    c1, c2, c3 = st.columns(3)
    with c1:
        source_name = st.text_input("Source / lobe identifier", "NE-lobe")
        redshift = st.number_input(
            "Redshift", min_value=0.0, value=0.023530, format="%.6f"
        )
    with c2:
        magnetic_field = st.number_input(
            "Magnetic field (T)",
            min_value=1e-15,
            value=2.9e-11,
            format="%.4e",
        )
        injection_index = st.number_input(
            "Injection index (αinj)",
            min_value=0.1,
            max_value=2.0,
            value=0.675,
            step=0.005,
            format="%.3f",
        )
    with c3:
        model = st.selectbox("Spectral-ageing model", ["JP"])
        max_age = st.number_input(
            "Maximum age (Myr)", min_value=1.0, value=150.0, step=10.0
        )
        min_age = st.number_input(
            "Minimum age (Myr)", min_value=0.0, value=0.0, step=1.0
        )

    with st.expander("Advanced fitting parameters", expanded=False):
        a1, a2, a3, a4 = st.columns(4)
        with a1:
            age_resolution = st.number_input(
                "Age resolution", min_value=1, max_value=100, value=10
            )
        with a2:
            levels = st.number_input(
                "Fitting levels", min_value=1, max_value=10, value=5
            )
        with a3:
            gamma_min = st.number_input(
                "γ minimum", min_value=1, value=10
            )
        with a4:
            gamma_max = st.number_input(
                "γ maximum", min_value=100, value=1_000_000
            )

    st.subheader("Integrated flux measurements")
    st.caption("Enter frequency in MHz and flux/error in mJy.")
    uploaded = st.file_uploader(
        "Or load a CSV with frequency_MHz, flux_mJy, error_mJy",
        type=["csv"],
    )
    initial_spectrum = DEFAULT_DATA.copy()
    if uploaded is not None:
        try:
            initial_spectrum = pd.read_csv(uploaded)
            st.success("CSV loaded. Review the imported measurements below.")
        except Exception as exc:
            st.error(f"Could not read CSV: {exc}")

    edited = st.data_editor(
        initial_spectrum,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "frequency_MHz": st.column_config.NumberColumn(
                "Frequency (MHz)", min_value=0.000001, format="%.6f"
            ),
            "flux_mJy": st.column_config.NumberColumn(
                "Flux density (mJy)", min_value=0.000001, format="%.6f"
            ),
            "error_mJy": st.column_config.NumberColumn(
                "Uncertainty (mJy)", min_value=0.000001, format="%.6f"
            ),
        },
        key="spectrum_editor",
    )

    try:
        clean_spectrum = validate_spectrum(edited)
        st.caption(f"{len(clean_spectrum)} valid measurements.")
    except ValueError as exc:
        clean_spectrum = None
        st.warning(str(exc))

    st.divider()
    run_clicked = st.button(
        "Run BRATS integrated fit",
        type="primary",
        use_container_width=True,
        disabled=clean_spectrum is None,
    )

    if run_clicked and clean_spectrum is not None:
        configuration = {
            "source": source_name.strip() or "unnamed-source",
            "model": model,
            "redshift": float(redshift),
            "bfield_T": float(magnetic_field),
            "injection_index": float(injection_index),
            "myears": float(max_age),
            "minmyears": float(min_age),
            "ageres": int(age_resolution),
            "levels": int(levels),
            "gmin": int(gamma_min),
            "gmax": int(gamma_max),
            "spectrum": [
                {
                    "frequency_Hz": float(row.frequency_MHz) * 1e6,
                    "flux_Jy": float(row.flux_mJy) / 1000.0,
                    "error_Jy": float(row.error_mJy) / 1000.0,
                }
                for row in clean_spectrum.itertuples(index=False)
            ],
        }

        if configuration["minmyears"] >= configuration["myears"]:
            st.error("Minimum age must be smaller than maximum age.")
        elif configuration["gmin"] >= configuration["gmax"]:
            st.error("γ minimum must be smaller than γ maximum.")
        else:
            st.session_state["last_configuration"] = configuration
            try:
                with st.spinner("Running BRATS..."):
                    result = run_integrated_fit(
                        configuration=configuration,
                        executable=executable.strip(),
                        pgplot_dir=pgplot_dir.strip(),
                    )
                st.session_state["last_result"] = result
                st.success("BRATS run completed. Open the Results tab.")
            except BratsNotConfiguredError as exc:
                st.warning(str(exc))
                st.info(
                    "The frontend and input validation are ready. Next, add "
                    "the exact prompt sequence from the validated scan script "
                    "to brats_backend/runner.py."
                )
            except Exception as exc:
                st.error(f"BRATS run failed: {exc}")

with results_tab:
    st.subheader("Fit results")

    result = st.session_state.get("last_result")
    configuration = st.session_state.get("last_configuration")

    if result is None:
        st.info(
            "No live fit results yet. Configure an integrated spectrum in "
            "the Input & fitting tab. The BRATS runner adapter is not yet "
            "connected."
        )
    else:
        stats = result.get("statistics", {})
        m1, m2, m3 = st.columns(3)
        m1.metric("Best-fit age", f"{stats.get('best_age_myr', '—')} Myr")
        m2.metric("Reduced χ²", stats.get("reduced_chi_squared", "—"))
        m3.metric("Degrees of freedom", stats.get("degrees_of_freedom", "—"))

        st.json(stats)

        spectrum_path = result.get("spectrum_path")
        if spectrum_path and Path(spectrum_path).exists():
            model_spectrum = pd.read_csv(
                spectrum_path,
                sep=r"\s+",
                comment="#",
                header=None,
                names=["frequency_Hz", "model_flux_Jy"],
            )
            observed = pd.DataFrame(configuration["spectrum"])
            st.subheader("Observed and model spectrum")
            fig, ax = plt.subplots(figsize=(8, 5))
            ax.errorbar(
                observed["frequency_Hz"],
                observed["flux_Jy"],
                yerr=observed["error_Jy"],
                fmt="o",
                capsize=3,
                label="Observed spectrum",
            )
            ax.plot(
                model_spectrum["frequency_Hz"],
                model_spectrum["model_flux_Jy"],
                label="BRATS model",
            )
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xlabel("Frequency (Hz)")
            ax.set_ylabel("Flux density (Jy)")
            ax.legend()
            ax.grid(True, which="both", alpha=0.2)
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
            st.dataframe(model_spectrum, use_container_width=True)
            st.download_button(
                "Download model spectrum",
                data=Path(spectrum_path).read_bytes(),
                file_name=Path(spectrum_path).name,
            )

        st.download_button(
            "Download run configuration (JSON)",
            data=json.dumps(configuration, indent=2),
            file_name="brats_run_configuration.json",
            mime="application/json",
        )

with about_tab:
    st.subheader("Project status")
    st.markdown(
        """
        This is an isolated development repository. BRATS remains the
        scientific computation engine; this application is responsible for
        input collection, process orchestration, result parsing, and display.

        **Initial target:** integrated single-injection spectral-ageing fits
        using the JP model. Additional models and parameter scans will be
        enabled after the first end-to-end run is validated.
        """
    )
    st.caption(
        "For scientific use, cite Harwood et al. (2013), MNRAS, 435, 3353 "
        "and Harwood et al. (2015), MNRAS, 454, 3403."
    )
