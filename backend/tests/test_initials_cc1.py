"""Unit tests for the caller initials helper."""

from tools.initials_cc1 import to_initials


def test_to_initials_one_upper_case_letter_per_word():
    assert to_initials("jane van doe") == "JVD"


def test_to_initials_blank_input_returns_empty_string():
    assert to_initials("   ") == ""
    assert to_initials("") == ""
