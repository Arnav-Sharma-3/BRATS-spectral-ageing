"""Execution boundary for the original BRATS command-line program.

Implementation is intentionally deferred until the native runtime and the exact
interactive prompt/output contract have been validated independently.
"""

from __future__ import annotations


class BratsRuntimeError(RuntimeError):
    """Raised when the original BRATS runtime cannot complete a requested fit."""


def run_integrated_fit(configuration: dict) -> dict:
    """Run BRATS fitintegrated and return parsed results.

    This is an explicit interface placeholder, not a working runner. The
    implementation must use a per-run temporary directory, a timeout,
    validated arguments, and verified output files.
    """
    raise NotImplementedError(
        "The original BRATS execution adapter has not been implemented yet."
    )
