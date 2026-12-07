# BRATS Web

A clean foundation for a browser-based interface to the **original BRATS** radio-galaxy analysis software.

The first target is the integrated spectral-ageing command, **fitintegrated**, using the original BRATS executable. The scientific engine will not be reimplemented in Python.

> **Current state:** repository reset and application scaffold only. No BRATS command is executed yet. The next milestone is a reproducible container build of BRATS and a verified end-to-end integrated-fit run.

## Repository layout

~~~text
.
├── app.py
├── brats_web/
│   ├── validation.py
│   └── engine/
│       └── runner.py
├── docs/architecture.md
├── examples/ne_lobe_example.csv
├── tests/test_validation.py
├── requirements.txt
└── .github/workflows/ci.yml
~~~

## Run the interface locally

Use Python 3.11 or newer.

~~~bash
git clone https://github.com/Arnav-Sharma-3/BRATS-spectral-ageing.git
cd BRATS-spectral-ageing
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
~~~

The current interface validates and previews an integrated spectrum. It deliberately does not offer a fake fit while the BRATS execution layer is being rebuilt.

## Input format

CSV columns:

- frequency_MHz
- flux_mJy
- error_mJy

Frequencies, flux densities, and uncertainties must be finite and positive. Frequencies must be unique. At least three measurements are required.

## Development checks

~~~bash
python -m pytest
~~~

## Planned milestones

1. **Input/UI foundation** — clean Streamlit app and tested spectrum validation.
2. **Native runtime** — build the pinned original BRATS source with its actual PGPLOT and Funtools dependencies in a container.
3. **Command adapter** — reproduce and test the interactive fitintegrated prompt sequence in an isolated temporary workspace.
4. **Output parser** — parse fit statistics and model-spectrum exports with fixtures from known BRATS runs.
5. **End-to-end validation** — compare app output against a manually run BRATS case.
6. **Deployment** — publish the verified container on a Docker-capable host.

Streamlit Community Cloud is not the target deployment environment because its Debian package configuration does not currently provide the PGPLOT development setup required by the original BRATS build.

## Scientific references

- Harwood et al. (2013), *MNRAS*, 435, 3353.
- Harwood et al. (2015), *MNRAS*, 454, 3403.

BRATS remains a separate upstream scientific package. Preserve its licence and attribution when bundling or distributing it.
