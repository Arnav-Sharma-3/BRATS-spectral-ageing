# BRATS Spectral Ageing

A standalone Streamlit frontend and Python integration scaffold for running integrated radio-spectrum spectral-ageing fits with [BRATS](https://www.askanastronomer.co.uk/brats/).

The initial development target is **integrated-flux fitting**. Streamlit collects the source redshift, magnetic field, injection index, fitting controls, and measured flux-density points. A Python backend will pass the validated inputs to the local BRATS executable, collect its terminal output and exported model spectrum, and return a structured result for display.

> **Current status:** frontend scaffold created; the BRATS subprocess adapter is intentionally not yet enabled. The exact interactive input sequence will be copied from the already-tested `scan_brats_alpha_B029.py` workflow before live fitting is enabled. This avoids silently assuming BRATS prompt order or model-selection codes.

## Scope of the first milestone

- One integrated spectrum per run.
- JP integrated spectral-ageing model as the initial target.
- User-editable frequencies, flux densities, and measurement errors.
- Redshift and magnetic-field inputs.
- Injection index and age-search controls.
- A results area for best-fitting age, confidence bounds, chi-squared statistics, and model spectrum.
- Reproducible run configuration and downloadable input data.

The interface is deliberately separate from the Jet-Power application. It does not reimplement BRATS's synchrotron or spectral-ageing calculations.

## Repository layout

```text
BRATS-Spectral-Ageing/
├── app.py
├── brats_backend/
│   ├── __init__.py
│   └── runner.py
├── examples/
│   └── ne_lobe_example.csv
├── .gitignore
├── requirements.txt
└── README.md
```

## Requirements

### Python

- Python 3.10 or newer
- Streamlit
- pandas

### BRATS

BRATS must be installed separately on the machine that runs the application. This repository does **not** bundle BRATS, PGPLOT, FUNTOOLS, or any BRATS binaries.

The current development environment used for testing is WSL Ubuntu, with the executable at:

```text
/home/arnav/brats/brats
```

The BRATS Cookbook documents PGPLOT setup using `PGPLOT_DIR`, and identifies `fitintegrated` as the command for fitting models to integrated flux measurements. It documents the fitting controls used here, including `bfield`, `injectionindex`, `myears`, `minmyears`, `ageres`, `levels`, `gmin`, and `gmax`.

Set the environment variables in the shell before launching Streamlit. Adjust the executable path to your own installation:

```bash
export PGPLOT_DIR=/usr/lib/pgplot5/
export BRATS_EXECUTABLE="$HOME/brats/brats"
```

## Local setup (WSL Ubuntu)

Clone the repository:

```bash
git clone https://github.com/<YOUR_GITHUB_USERNAME>/BRATS-Spectral-Ageing.git
cd BRATS-Spectral-Ageing
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Configure BRATS and launch the interface:

```bash
export PGPLOT_DIR=/usr/lib/pgplot5/
export BRATS_EXECUTABLE="$HOME/brats/brats"
streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`.

## Input units

The integrated spectrum editor uses:

| Quantity | Unit |
|---|---|
| Frequency | Hz |
| Flux density | Jy |
| Flux-density uncertainty | Jy |
| Magnetic field | T |
| Redshift | Dimensionless |
| Age search range | Myr |
| Lorentz-factor limits | Dimensionless |

The example CSV contains the northeastern-lobe measurements used during initial development:

| Frequency (MHz) | Flux (mJy) | Error (mJy) |
|---:|---:|---:|
| 234.6 | 766 | 93 |
| 612.6 | 417 | 29 |
| 1387.4 | 155 | 12 |
| 2999.3 | 67 | 2 |

The application converts MHz/mJy values entered in the table to Hz/Jy for the backend.

## BRATS execution and result parsing

The backend is isolated in `brats_backend/runner.py`. It will:

1. Validate the requested executable and fitting configuration.
2. Create a unique working directory for each run.
3. invoke BRATS using the verified interactive command sequence.
4. Capture standard output and standard error.
5. Locate the BRATS integrated-fit export.
6. Parse the fit statistics and exported two-column model spectrum.
7. Return structured results to Streamlit.

BRATS may terminate abnormally after writing its integrated-fit output in the current WSL setup. The integration must therefore determine success from the expected output and parsed fit summary, not solely from the process return code.

**Do not treat a generated model spectrum as a fit-statistics file.** The exported spectrum contains frequency and model-predicted flux columns; fit statistics must be parsed separately from BRATS's terminal output.

## Scientific notes

BRATS integrated fitting is a fit to the integrated flux measurements. The BRATS Cookbook cautions that applying single-injection spectral-ageing models to integrated source flux can have limited applicability because integrated spectra may combine multiple plasma populations. Interpret fitted ages with that limitation in mind.

The best sampled injection index in a coarse scan is not automatically a uniquely constrained physical value. If the chi-squared minimum is shallow, report the degeneracy rather than implying unjustified precision.

## Citation

If you use BRATS in scientific work, cite the software as requested by its developers:

- Harwood et al. (2013), *MNRAS*, 435, 3353.
- Harwood et al. (2015), *MNRAS*, 454, 3403.

See the BRATS Cookbook and the BRATS website for software documentation, installation guidance, and updates.

## Development roadmap

- [x] Isolated repository and initial Streamlit input interface.
- [x] Editable integrated-spectrum table and example data.
- [ ] Connect the runner to the verified BRATS stdin command sequence.
- [ ] Parse fit age, confidence bounds, chi-squared, and degrees of freedom.
- [ ] Read and plot the exported model spectrum against observed data.
- [ ] Add injection-index scans.
- [ ] Add magnetic-field comparisons.
- [ ] Package BRATS and its system dependencies for reproducible server deployment.
