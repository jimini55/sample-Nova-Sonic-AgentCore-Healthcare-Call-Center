"""Mask phone numbers before they are written to logs."""


def mask_phone_number(number: str) -> str:
    """Replace every digit except the last 4 with '*', keeping other characters.

    A number with 4 digits or fewer is returned unchanged.
    """
    digit_count = sum(1 for char in number if char.isdigit())
    if digit_count <= 4:
        return number
    to_mask = digit_count - 4
    masked = []
    for char in number:
        if char.isdigit() and to_mask > 0:
            masked.append("*")
            to_mask -= 1
        else:
            masked.append(char)
    return "".join(masked)
