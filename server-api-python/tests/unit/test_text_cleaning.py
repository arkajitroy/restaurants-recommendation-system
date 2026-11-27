from __future__ import annotations

from app.utils.text_cleaning import (
    clean_snippet,
    names_match,
    normalize_name,
    normalize_whitespace,
    strip_html,
    strip_reviewer_attribution,
)


def test_strip_html_and_unescape() -> None:
    raw = "<p>Great <b>coffee</b> &amp; wifi</p>"
    assert strip_html(raw) == " Great  coffee  & wifi "


def test_normalize_whitespace() -> None:
    assert normalize_whitespace("  a \n\t b  ") == "a b"


def test_strip_reviewer_attribution() -> None:
    cleaned = strip_reviewer_attribution("Reviewed by John Doe · Great coffee and calm seating.")
    assert "John Doe" not in cleaned
    assert "Great coffee" in cleaned


def test_clean_snippet_truncates_at_word_boundary() -> None:
    text = "word " * 200
    cleaned = clean_snippet(text, max_chars=50)
    assert len(cleaned) <= 50
    assert not cleaned.endswith(" ")


def test_clean_snippet_keeps_short_text() -> None:
    assert clean_snippet("<b>Nice</b> place", max_chars=100) == "Nice place"


def test_normalize_name_removes_punctuation_and_case() -> None:
    assert normalize_name("Blue Tokai's Coffee!") == "blue tokai s coffee"


def test_names_match_exact_and_qualified() -> None:
    assert names_match("Cafe Example", "Cafe Example")
    assert names_match("Cafe Example, Sector V", "Cafe Example")
    assert not names_match("Fake Bistro", "Cafe Example")
