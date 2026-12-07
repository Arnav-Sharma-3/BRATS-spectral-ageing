"""Input validation for integrated radio spectra."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any

REQUIRED_COLUMNS = ("frequency_MHz", "flux_mJy", "error_mJy")
MIN_MEASUREMENTS = 3
MAX_MEASUREMENTS = 40


class SpectrumValidationError(ValueError):
    """Raised when an input spectrum is not suitable for fitting."""


def validate_spectrum(
    rows: Iterable[Mapping[str, Any]],
) -> list[dict[str, float]]:
    """Validate, normalize, and frequency-sort spectrum rows.

    Values are returned in UI units (MHz and mJy). Conversion to BRATS units
    belongs in the execution adapter, not in this validation layer.
    """
    normalized: list[dict[str, float]] = []

    for row_number, row in enumerate(rows, start=1):
        missing = [column for column in REQUIRED_COLUMNS if column not in row]
        if missing:
            raise SpectrumValidationError(
                f"Row {row_number}: missing column(s): {', '.join(missing)}."
            )

        values: dict[str, float] = {}
        for column in REQUIRED_COLUMNS:
            try:
                value = float(row[column])
            except (TypeError, ValueError):
                raise SpectrumValidationError(
                    f"Row {row_number}: {column} must be numeric."
                ) from None

            if not math.isfinite(value) or value <= 0:
                raise SpectrumValidationError(
                    f"Row {row_number}: {column} must be finite and greater than zero."
                )
            values[column] = value

        normalized.append(values)

    if not MIN_MEASUREMENTS <= len(normalized) <= MAX_MEASUREMENTS:
        raise SpectrumValidationError(
            f"Enter between {MIN_MEASUREMENTS} and {MAX_MEASUREMENTS} measurements."
        )

    frequencies = [row["frequency_MHz"] for row in normalized]
    if len(set(frequencies)) != len(frequencies):
        raise SpectrumValidationError("Frequencies must be unique.")

    return sorted(normalized, key=lambda row: row["frequency_MHz"])
