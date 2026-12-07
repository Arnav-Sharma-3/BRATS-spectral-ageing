from __future__ import annotations
import json, os
from datetime import datetime, timezone
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from brats_backend.runner import BratsError, run_integrated_fit

st.set_page_config(page_title="BRATS Spectral Ageing", page_icon="📡", layout="wide")
EXAMPLE = pd.DataFrame({
    "frequency_MHz": [234.6, 612.6, 1387.4, 2999.3],
    "flux_mJy": [766.0, 417.0, 155.0, 67.0],
    "error_mJy": [93.0, 29.0, 12.0, 2.0],
})

def validate_spectrum(frame: pd.DataFrame) -> pd.DataFrame:
    required = ["frequency_MHz", "flux_mJy", "error_mJy"]
    if any(k not in frame.columns for k in required):
        raise ValueError("CSV must contain columns: " + ", ".join(required))
    clean = frame[required].copy()
    for col in required:
        clean[col] = pd.to_numeric(clean[col], errors="coerce")
    if clean.isna().any().any() or (clean <= 0).any().any():
        raise ValueError("All frequency, flux and uncertainty values must be finite and positive.")
    if not 3 <= len(clean) <= 40:
        raise ValueError("Enter between 3 and 40 measurements.")
    if clean["frequency_MHz"].duplicated().any():
        raise ValueError("Frequencies must be unique.")
    return clean.sort_values("frequency_MHz").reset_index(drop=True)

st.title("BRATS Spectral Ageing")
st.caption("Integrated radio-spectrum fitting powered by the original BRATS engine (JP model).")
with st.sidebar:
    st.header("BRATS runtime")
    executable = st.text_input("Optional executable path (local development)",
        value=os.environ.get("BRATS_EXECUTABLE", ""),
        help="Leave blank on the hosted app to build the pinned upstream BRATS source on first use.")
    pgplot_dir = st.text_input("PGPLOT_DIR", value=os.environ.get("PGPLOT_DIR", "/usr/lib/pgplot5/"))
    timeout = st.number_input("Execution timeout (seconds)", min_value=60, max_value=1800,
        value=int(os.environ.get("BRATS_TIMEOUT_SECONDS", "600")), step=30)
    st.divider()
    st.write("Engine: original BRATS 2.6.3.3")
    st.write("Command: fitintegrated · Model: JP")

input_tab, results_tab, about_tab = st.tabs(["Input & fit", "Results", "About"])
with input_tab:
    st.subheader("Source and fit parameters")
    c1, c2, c3 = st.columns(3)
    with c1:
        source = st.text_input("Source / lobe identifier", "NE-lobe", max_chars=80)
        redshift = st.number_input("Redshift", min_value=0.0, max_value=20.0, value=0.023530, format="%.6f")
    with c2:
        bfield = st.number_input("Magnetic field (T)", min_value=1e-15, max_value=1e-5, value=2.9e-11, format="%.4e")
        injection = st.number_input("Injection index (αinj)", min_value=0.01, max_value=3.0, value=0.675, step=0.005, format="%.3f")
    with c3:
        max_age = st.number_input("Maximum age (Myr)", min_value=1, max_value=10000, value=150, step=10)
        min_age = st.number_input("Minimum age (Myr)", min_value=0, max_value=9999, value=0)
    with st.expander("Advanced BRATS settings"):
        a1, a2, a3, a4 = st.columns(4)
        with a1:
            age_res = st.number_input("Age resolution (ageres)", min_value=1, max_value=1000, value=10)
        with a2:
            levels = st.number_input("Fitting levels", min_value=1, max_value=10, value=5)
        with a3:
            gmin = st.number_input("γ minimum", min_value=1.0, value=10.0)
        with a4:
            gmax = st.number_input("γ maximum", min_value=2.0, value=1000000.0, format="%.0f")

    st.subheader("Integrated flux measurements")
    st.caption("Frequency in MHz; flux density and uncertainty in mJy.")
    uploaded = st.file_uploader("Upload CSV", type=["csv"])
    table = EXAMPLE.copy()
    if uploaded is not None:
        try:
            table = pd.read_csv(uploaded)
        except Exception as exc:
            st.error(f"CSV import failed: {exc}")
    edited = st.data_editor(table, num_rows="dynamic", hide_index=True, use_container_width=True,
        key="spectrum_table",
        column_config={
            "frequency_MHz": st.column_config.NumberColumn("Frequency (MHz)", format="%.6f"),
            "flux_mJy": st.column_config.NumberColumn("Flux density (mJy)", format="%.6f"),
            "error_mJy": st.column_config.NumberColumn("Uncertainty (mJy)", format="%.6f"),
        })
    try:
        spectrum = validate_spectrum(edited)
        st.caption(f"{len(spectrum)} validated measurements.")
        valid = True
    except ValueError as exc:
        spectrum, valid = None, False
        st.warning(str(exc))
    clicked = st.button("Run original BRATS fitintegrated", type="primary",
                        use_container_width=True, disabled=not valid)
    if clicked and spectrum is not None:
        if min_age >= max_age or gmin >= gmax:
            st.error("Require minimum age < maximum age and γ minimum < γ maximum.")
        else:
            cfg = {
                "source": source.strip() or "unnamed source", "model": "JP",
                "redshift": float(redshift), "bfield_T": float(bfield),
                "injection_index": float(injection), "minmyears": int(min_age),
                "myears": int(max_age), "ageres": int(age_res), "levels": int(levels),
                "gmin": float(gmin), "gmax": float(gmax),
                "spectrum": [{
                    "frequency_Hz": float(r.frequency_MHz) * 1e6,
                    "flux_Jy": float(r.flux_mJy) / 1000,
                    "error_Jy": float(r.error_mJy) / 1000,
                } for r in spectrum.itertuples(index=False)],
            }
            try:
                with st.spinner("Building/checking BRATS and running the integrated fit..."):
                    result = run_integrated_fit(cfg, executable=executable,
                                                 pgplot_dir=pgplot_dir, timeout=int(timeout))
                result["configuration"] = cfg
                result["created_utc"] = datetime.now(timezone.utc).isoformat()
                st.session_state["last_brats_result"] = result
                st.success("BRATS fit completed. Open the Results tab.")
            except (BratsError, ValueError, OSError) as exc:
                st.error(str(exc))
            except Exception as exc:
                st.exception(exc)

with results_tab:
    result = st.session_state.get("last_brats_result")
    if not result:
        st.info("No fit has been run in this session yet.")
    else:
        cfg, stats = result["configuration"], result["statistics"]
        st.subheader(f"Fit summary — {cfg['source']}")
        x1, x2, x3 = st.columns(3)
        x1.metric("Best-fit age", f"{stats['best_age_myr']:.2f} Myr",
                  f"+{stats['age_upper_error_myr']:.2f} / −{stats['age_lower_error_myr']:.2f} Myr")
        x2.metric("Average reduced χ²", f"{stats['reduced_chi_squared']:.3f}")
        x3.metric("Degrees of freedom", stats["degrees_of_freedom"])
        st.write(f"Sum χ²: **{stats.get('sum_chi_squared', float('nan')):.3f}** · Average χ²: **{stats.get('average_chi_squared', float('nan')):.3f}**")
        if result.get("return_code_note"):
            st.warning(result["return_code_note"])
        observed = pd.DataFrame(cfg["spectrum"])
        model = pd.DataFrame(result["model_spectrum"], columns=["frequency_Hz", "model_flux_Jy"])
        fig, ax = plt.subplots(figsize=(8.5, 5.2))
        ax.errorbar(observed.frequency_Hz, observed.flux_Jy, yerr=observed.error_Jy,
                    fmt="o", capsize=3, label="Observed spectrum")
        ax.plot(model.frequency_Hz, model.model_flux_Jy, label="BRATS JP model")
        ax.set(xscale="log", yscale="log", xlabel="Frequency (Hz)", ylabel="Flux density (Jy)")
        ax.grid(True, which="both", alpha=0.22)
        ax.legend()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
        st.subheader("BRATS model export")
        st.dataframe(model, use_container_width=True)
        txt = "\n".join(f"{f:.8e} {s:.8e}" for f, s in result["model_spectrum"]) + "\n"
        st.download_button("Download model spectrum (TXT)", txt,
                           "IntergratedFit_Mod1_model.txt", mime="text/plain")
        st.download_button("Download fit configuration (JSON)", json.dumps(cfg, indent=2),
                           "brats_fit_configuration.json", mime="application/json")
        with st.expander("BRATS terminal output"):
            st.code(result["log"][-30000:] or "(empty)", language="text")

with about_tab:
    st.markdown(
        """
        ### Original scientific engine
        This app runs the original BRATS fitintegrated command. It does not
        reimplement the spectral-ageing model in Python. The hosted app builds
        upstream source at a pinned commit on first use, then caches the executable.

        ### Input units
        Frequencies are entered in MHz and converted to Hz. Flux densities and
        uncertainties are entered in mJy and converted to Jy. Magnetic field
        is in Tesla; ages are in Myr.

        ### Interpretation
        Integrated flux may combine multiple plasma populations. Interpret a
        single-injection spectral age cautiously and report weak parameter
        constraints where the chi-squared minimum is shallow.

        ### Citation
        Harwood et al. (2013), *MNRAS*, 435, 3353.  
        Harwood et al. (2015), *MNRAS*, 454, 3403.
        """
    )
    st.caption("BRATS is distributed under GNU GPL v3.0; the software is provided without warranty.")
