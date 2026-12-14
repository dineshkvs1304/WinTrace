import pytest

from wintrace.diagnostics.evidence import (
    build_evidence,
    evaluate_sustained,
)


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([90] * 10, True),
        ([20] * 10, False),
        ([90] * 8 + [20] * 2, True),
        ([90] * 7 + [20] * 3, False),
        ([85] * 10, True),
        ([100] + [10] * 9, False),
    ],
)
def test_sustained_detection(
    values: list[float],
    expected: bool,
) -> None:
    result = evaluate_sustained(values, 85)

    assert result is not None
    assert result.sustained is expected


def test_insufficient_samples() -> None:
    assert evaluate_sustained([99, 99], 85) is None


def test_empty_samples() -> None:
    assert evaluate_sustained([], 85) is None


def test_below_threshold() -> None:
    result = evaluate_sustained(
        [100, 200, 300, 400, 500],
        1024,
        direction="below",
    )

    assert result is not None
    assert result.sustained


def test_non_finite_values() -> None:
    result = evaluate_sustained(
        [90.0] * 5 + [float("nan"), float("inf")],
        85,
    )

    assert result is not None
    assert result.sample_count == 5


def test_invalid_direction() -> None:
    with pytest.raises(ValueError):
        evaluate_sustained(
            [90] * 5,
            85,
            direction="invalid",
        )


def test_invalid_minimum() -> None:
    with pytest.raises(ValueError):
        evaluate_sustained(
            [90] * 5,
            85,
            minimum_samples=0,
        )


def test_invalid_fraction() -> None:
    with pytest.raises(ValueError):
        evaluate_sustained(
            [90] * 5,
            85,
            required_fraction=1.5,
        )


def test_invalid_threshold() -> None:
    with pytest.raises(ValueError):
        evaluate_sustained(
            [90] * 5,
            float("nan"),
        )


def test_evidence_conversion() -> None:
    result = evaluate_sustained(
        [90] * 8 + [20] * 2,
        85,
    )

    assert result is not None

    evidence = build_evidence(
        "cpu",
        result,
        85,
        "%",
    )

    assert evidence.sample_count == 10
    assert evidence.matching_samples == 8
    assert evidence.matching_fraction == 0.8
    assert evidence.observed_value == 76
