"""BRATS subprocess adapter.

The Streamlit frontend calls this module. The exact interactive stdin
sequence is intentionally not guessed here: copy it from the already-tested
scan_brats_alpha_B029.py script, then implement parsing against real logs.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


class BratsNotConfiguredError(RuntimeError):
    """Raised until the validated BRATS prompt protocol is connected."""


def run_integrated_fit(
    configuration: dict[str, Any],
    executable: str = "",
    pgplot_dir: str = "",
) -> dict[str, Any]:
    """Run one BRATS integrated fit and return structured results.

    Expected return shape after implementation:

    {
        "statistics": {
            "best_age_myr": 29.98,
            "age_lower_error_myr": ...,
            "age_upper_error_myr": ...,
            "reduced_chi_squared": 2.07,
            "degrees_of_freedom": 2,
        },
        "spectrum_path": "/absolute/path/to/exported_model.txt",
        "log_path": "/absolute/path/to/brats_run.log",
        "return_code": 0,
    }

    Important: BRATS may exit abnormally after exporting integrated-fit
    output in the current WSL setup. Verify expected output files and parsed
    fit statistics instead of relying only on the process return code.
    """
    executable = executable or os.environ.get("BRATS_EXECUTABLE", "")
    if not executable:
        raise BratsNotConfiguredError(
            "Set BRATS_EXECUTABLE in the environment or enter the executable "
            "path in the sidebar."
        )

    if not Path(executable).is_file():
        raise FileNotFoundError(f"BRATS executable not found: {executable}")

    if pgplot_dir:
        os.environ["PGPLOT_DIR"] = pgplot_dir

    raise BratsNotConfiguredError(
        "The Streamlit frontend is ready, but the BRATS stdin command "
        "sequence and output parser have not yet been connected. Upload the "
        "working scan_brats_alpha_B029.py script so this adapter can reuse "
        "the tested command protocol and parsing logic."
    )
