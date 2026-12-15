"""Tests for the abstractive summarisation module.

These tests run the real DistilBART model (downloaded earlier) to ensure the
pipeline works end‑to‑end. They keep the input tiny so inference is fast.
"""

import sys, os
# Ensure the project root (containing src) is on the path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import pytest
from src.abstractive.abstractive import summarize, _MAX_INPUT_TOKENS

def test_empty_input_raises():
    with pytest.raises(ValueError):
        summarize("   ")

def test_invalid_length_option():
    with pytest.raises(ValueError):
        summarize("Hello world", length="invalid")

def test_short_summary_variants():
    text = "The quick brown fox jumps over the lazy dog. " * 2
    for length in ["short", "medium", "detailed"]:
        result = summarize(text, length=length)
        assert isinstance(result, dict)
        assert "summary" in result
        assert result["summary"]  # non‑empty
        # word‑count sanity checks
        assert result["input_word_count"] == len(text.split())
        assert result["summary_word_count"] <= result["input_word_count"]

def test_token_limit_error():
    long_text = "word " * (_MAX_INPUT_TOKENS + 10)
    with pytest.raises(RuntimeError) as exc:
        summarize(long_text)
    assert "exceeding the model limit" in str(exc.value)
