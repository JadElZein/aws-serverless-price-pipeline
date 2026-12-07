import pytest

from pricewatch.rules import in_zone, should_alert


def test_price_at_the_low_is_in_zone():
    assert in_zone(99, 99)


def test_price_exactly_at_margin_is_in_zone():
    assert in_zone(1100, 1000, margin_pct=10)


def test_price_just_above_margin_is_not_in_zone():
    assert not in_zone(1101, 1000, margin_pct=10)


def test_missing_store_low_is_not_in_zone():
    assert not in_zone(999, None)


def test_full_price_far_above_low_is_not_in_zone():
    assert not in_zone(999, 99)


def test_current_price_equal_to_store_low_is_in_zone():
    assert in_zone(1249, 1249)


@pytest.mark.parametrize(
    "was, now, expected",
    [
        (None, True, True),
        (None, False, False),
        (False, True, True),
        (True, True, False),
        (True, False, False),
        (False, False, False),
    ],
)
def test_should_alert(was, now, expected):
    assert should_alert(was, now) is expected
