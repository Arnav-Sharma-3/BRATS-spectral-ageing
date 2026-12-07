import pytest

from brats_web.validation import SpectrumValidationError, validate_spectrum

VALID_ROWS = [
    {"frequency_MHz": 612.6, "flux_mJy": 417, "error_mJy": 29},
    {"frequency_MHz": 234.6, "flux_mJy": 766, "error_mJy": 93},
    {"frequency_MHz": 1387.4, "flux_mJy": 155, "error_mJy": 12},
]


def test_valid_spectrum_is_sorted_by_frequency():
    result = validate_spectrum(VALID_ROWS)
    assert [row["frequency_MHz"] for row in result] == [234.6, 612.6, 1387.4]


def test_rejects_duplicate_frequencies():
    rows = VALID_ROWS + [dict(VALID_ROWS[0])]
    with pytest.raises(SpectrumValidationError, match="unique"):
        validate_spectrum(rows)


@pytest.mark.parametrize("bad_value", [0, -1, float("nan"), float("inf"), "not-a-number"])
def test_rejects_invalid_measurement_values(bad_value):
    rows = [dict(row) for row in VALID_ROWS]
    rows[0]["flux_mJy"] = bad_value
    with pytest.raises(SpectrumValidationError):
        validate_spectrum(rows)


def test_requires_at_least_three_measurements():
    with pytest.raises(SpectrumValidationError, match="between 3 and 40"):
        validate_spectrum(VALID_ROWS[:2])


def test_rejects_missing_columns():
    rows = [dict(row) for row in VALID_ROWS]
    del rows[0]["error_mJy"]
    with pytest.raises(SpectrumValidationError, match="missing column"):
        validate_spectrum(rows)
