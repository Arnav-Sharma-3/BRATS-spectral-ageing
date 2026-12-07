# BRATS Spectral Ageing

A standalone Streamlit interface for integrated radio-spectrum spectral-ageing fits using the **original BRATS 2.6.3.3 executable**. This repository is a frontend and process adapter; it does not reimplement BRATS scientific models in Python.

## Initial scope

- One JP integrated fit (`fitintegrated`) per run.
- Editable frequency, flux-density, and uncertainty table, or CSV upload.
- Redshift, magnetic field, injection index, age-search and advanced fitting parameters.
- Best-fit age with errors, chi-squared statistics, degrees of freedom, model plot and downloadable results.

The backend uses an isolated temporary directory per run, a bounded subprocess timeout, validated numeric inputs, and validates both the BRATS model export and fit summary. A non-zero return code is tolerated only when the expected model export and parsed statistics are present, because BRATS may fault after completing output writes in some environments.

## Original BRATS source

Built from [JeremyHarwood/BRATS](https://github.com/JeremyHarwood/BRATS), pinned to commit `ac753ddb44e5fa4635294e7c840f8d1b97e587d0`. That source reports version 2.6.3.3 and is distributed under GNU GPL version 3. The runner checks `BRATS_EXECUTABLE` or `PATH`; otherwise it clones the pinned source, applies the Funtools include-path adjustment from the upstream Singularity recipe, and builds it.

The Dockerfile compiles BRATS during image creation. Streamlit Community Cloud uses `packages.txt` to install native dependencies and builds BRATS on the first fit run.

## Input units

| Input | UI unit | Passed to BRATS |
|---|---:|---:|
| Frequency | MHz | Hz |
| Flux density | mJy | Jy |
| Uncertainty | mJy | Jy |
| Magnetic field | T | T |
| Redshift | dimensionless | dimensionless |
| Age limits | Myr | Myr |

Default data (NE lobe):

| Frequency (MHz) | Flux (mJy) | Error (mJy) |
|---:|---:|---:|
| 234.6 | 766 | 93 |
| 612.6 | 417 | 29 |
| 1387.4 | 155 | 12 |
| 2999.3 | 67 | 2 |

## Run locally on Ubuntu / WSL

```bash
git clone https://github.com/Arnav-Sharma-3/BRATS-spectral-ageing.git
cd BRATS-spectral-ageing
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export PGPLOT_DIR=/usr/lib/pgplot5/
# Optional if BRATS is installed outside PATH:
export BRATS_EXECUTABLE="$HOME/brats/brats"
streamlit run app.py
```

Install native dependencies first; see `packages.txt`.

## Docker

```bash
docker build -t brats-spectral-ageing .
docker run --rm -p 8501:8501 brats-spectral-ageing
```

Open `http://localhost:8501`.

## Streamlit Community Cloud

1. Sign in at https://share.streamlit.io/.
2. Create a new app from `Arnav-Sharma-3/BRATS-spectral-ageing`, branch `main`, file `app.py`.
3. Deploy. Streamlit installs `requirements.txt` and `packages.txt` dependencies.
4. The first run builds the pinned BRATS source; subsequent runs reuse the cached executable while the app container persists.

Community Cloud does not run the Dockerfile. If compilation or resource limits become a problem, deploy the included Docker image to a Docker-capable host.

## Scientific interpretation and citation

Integrated spectra may combine multiple plasma populations. Interpret a single-injection spectral age cautiously; a shallow chi-squared minimum does not establish a uniquely constrained injection index or magnetic field.

Please cite Harwood et al. (2013), *MNRAS*, 435, 3353, and Harwood et al. (2015), *MNRAS*, 454, 3403. BRATS is distributed under GNU GPL v3.0; see the upstream repository for the complete licence.
