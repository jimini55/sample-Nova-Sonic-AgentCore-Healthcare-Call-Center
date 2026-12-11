from tools.phone_mask import mask_phone_number


def test_mask_phone_number_keeps_last_four_digits_and_separators():
    assert mask_phone_number("+1-555-123-4567") == "+*-***-***-4567"


def test_mask_phone_number_leaves_four_digits_unchanged():
    assert mask_phone_number("1234") == "1234"
