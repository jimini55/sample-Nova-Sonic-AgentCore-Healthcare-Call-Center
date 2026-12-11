"""Unit tests for the phone number log mask."""

from tools.phone_mask import mask_phone_number


def test_masks_all_but_last_four_digits_and_keeps_separators():
    assert mask_phone_number("+1-555-123-4567") == "+*-***-***-4567"


def test_four_digits_or_fewer_are_unchanged():
    assert mask_phone_number("1234") == "1234"
