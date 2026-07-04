import pytest

from app.services.billing_engine import billed_seconds


@pytest.mark.parametrize(
    "duration_seconds,increment,grace_seconds,expected",
    [
        (0, "60/6", 0, 0),
        (10, "60/6", 30, 0),
        (45, "60/6", 0, 60),
        (60, "60/6", 0, 60),
        (61, "60/6", 0, 66),
        (66, "60/6", 0, 66),
        (67, "60/6", 0, 72),
    ],
)
def test_billed_seconds(duration_seconds, increment, grace_seconds, expected):
    assert billed_seconds(duration_seconds, increment, grace_seconds) == expected
