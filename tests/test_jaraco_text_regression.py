import pytest

from jaraco.text import FoldedCase


def test_explicit_splitter_matches_string_limits():
    text = FoldedCase("oneXtWoXthree")
    assert text.split("x", -1) == ["one", "tWo", "three"]
    assert text.split("x", 1) == ["one", "tWoXthree"]
    with pytest.raises(ValueError):
        text.split("")
