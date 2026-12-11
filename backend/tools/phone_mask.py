"""Mask patient phone numbers before they reach logs."""


def mask_phone_number(number: str) -> str:
    """Replace every digit except the last 4 with ``*``.

    Non-digit characters such as ``+`` and ``-`` are kept as they are.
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
