# Architecture and implementation plan

## Design principle

The Python application is a web interface and process adapter. The spectral-ageing calculation remains in the original BRATS executable. Do not silently replace BRATS calculations with Python approximations.

## Layers

1. **Streamlit UI (app.py)** — collects source metadata, fit parameters, and integrated flux measurements; presents results.
2. **Validation (brats_web/validation.py)** — checks input constraints and normalizes the spectrum.
3. **BRATS adapter (brats_web/engine/runner.py)** — owns executable discovery/build, command input, timeout, process isolation, and output collection.
4. **Output parser (to be added)** — parses the BRATS summary and model-spectrum exports into a stable result schema.
5. **Presentation (to be added)** — plots observed and model spectra and exposes reproducible downloads.

## First scientific workflow

Initial scope is one JP fitintegrated run. The configuration will include redshift, magnetic field, injection index, age-search bounds/resolution, fitting levels, and Lorentz-factor limits. UI values are MHz, mJy, and Tesla; the adapter performs explicit conversion to the units expected by the original BRATS prompt sequence.

## Native runtime

The original BRATS source has dependencies beyond Python: PGPLOT, Funtools, GSL, X11-related libraries, and C/Fortran toolchains. The native runtime must be built and tested in a Docker image. Streamlit Community Cloud's Debian package configuration previously failed at pgplot5; do not add that package back to packages.txt or treat Community Cloud as the deployment target.

The Docker build must fail early if BRATS does not compile. Pin the upstream BRATS revision and preserve its licence and citation notices. Record exact compiler and library versions used in a successful build.

## Execution safety and reproducibility

- One unique temporary working directory per fit.
- Never interpolate arbitrary user strings into shell commands.
- Pass a fixed command sequence and validated numeric values to the process.
- Enforce a hard timeout and capture stdout/stderr.
- Limit upload size and number of measurements.
- Validate expected output files and parsed statistics; do not use process return code alone as proof of success or failure.
- Retain enough run metadata to reproduce the fit.

## Test strategy

- Unit tests for spectrum validation.
- Parser tests using checked-in, provenance-documented BRATS output fixtures.
- Container build test for the original executable.
- End-to-end test comparing a known input with a manually executed BRATS reference run.
