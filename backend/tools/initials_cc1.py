"""Caller initials helper for call summaries."""


def to_initials(name: str) -> str:
    """Return the upper-cased first letter of each space-separated word.

    Empty or blank input returns an empty string.
    """
    return "".join(word[0].upper() for word in name.split())
