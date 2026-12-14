import pytest

from wintrace.service.backoff import retry_delay


@pytest.mark.parametrize(
    ("failures", "expected"),
    [
        (1, 2.0),
        (2, 4.0),
        (3, 8.0),
        (4, 16.0),
        (5, 32.0),
        (6, 64.0),
        (7, 120.0),
        (100, 120.0),
    ],
)
def test_retry_delay(
    failures: int,
    expected: float,
) -> None:
    assert retry_delay(failures) == expected


@pytest.mark.parametrize(
    "failures",
    [0, -1],
)
def test_invalid_failure_count(
    failures: int,
) -> None:
    with pytest.raises(ValueError):
        retry_delay(failures)


def test_invalid_base() -> None:
    with pytest.raises(ValueError):
        retry_delay(
            1,
            base_seconds=0,
        )


def test_invalid_maximum() -> None:
    with pytest.raises(ValueError):
        retry_delay(
            1,
            base_seconds=10,
            maximum_seconds=5,
        )


def test_custom_backoff() -> None:
    assert (
        retry_delay(
            3,
            base_seconds=0.5,
            maximum_seconds=5,
        )
        == 2.0
    )
