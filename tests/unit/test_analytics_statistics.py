import pytest

from wintrace.analytics.statistics import (
    finite_values,
    percentile,
    summarize,
)


@pytest.mark.parametrize(
    ("percent", "expected"),
    [
        (0, 10),
        (25, 20),
        (50, 30),
        (75, 40),
        (100, 50),
    ],
)
def test_percentiles(
    percent: float,
    expected: float,
) -> None:
    assert (
        percentile(
            [10, 20, 30, 40, 50],
            percent,
        )
        == expected
    )


def test_interpolated_percentile() -> None:
    assert percentile([0, 100], 95) == 95


def test_unsorted_percentile() -> None:
    assert percentile([30, 10, 20], 50) == 20


def test_empty_percentile() -> None:
    with pytest.raises(ValueError):
        percentile([], 50)


@pytest.mark.parametrize("percent", [-1, 101])
def test_invalid_percentile(percent: float) -> None:
    with pytest.raises(ValueError):
        percentile([10], percent)


def test_summary() -> None:
    result = summarize([1, 2, 3, 4, 5])

    assert result is not None
    assert result.mean == 3
    assert result.median == 3
    assert result.variance == 2
    assert result.standard_deviation == pytest.approx(2**0.5)
    assert result.interquartile_range == 2
    assert result.median_absolute_deviation == 1


def test_constant_values() -> None:
    result = summarize([10] * 5)

    assert result is not None
    assert result.variance == 0
    assert result.standard_deviation == 0
    assert result.interquartile_range == 0


def test_empty_summary() -> None:
    assert summarize([]) is None


def test_single_value() -> None:
    result = summarize([7])

    assert result is not None
    assert result.mean == 7
    assert result.standard_deviation == 0


def test_non_finite_values() -> None:
    assert finite_values(
        [
            1,
            float("nan"),
            float("inf"),
            float("-inf"),
            2,
        ]
    ) == [1, 2]


def test_all_invalid_values() -> None:
    assert summarize([float("nan")]) is None
