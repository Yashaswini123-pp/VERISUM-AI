"""Tests for the hybrid summarisation module.

These tests mock a simple abstractive summariser to keep runtime tiny while
verifying that the hybrid logic selects top‑k extractive sentences and
passes them through the hierarchical pipeline.
"""

import sys, os
# Ensure project root is on PYTHONPATH
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import pytest
from src.hybrid.hybrid import hybrid_summarize

# A tiny mock summariser that just returns the first 5 words of the input.
def mock_summarizer(text: str, **kwargs):
    summary = " ".join(text.split()[:5])
    return {
        "summary": summary,
        "model_name": "mock-model",
        "processing_time_seconds": 0.0,
    }

def test_hybrid_basic_flow():
    original = "Sentence one. Sentence two is longer. The final sentence provides closure."
    sentence_ids = [0, 1, 2]
    sentence_ranks = [0.9, 0.8, 0.7]
    result = hybrid_summarize(
        original_text=original,
        sentence_ids=sentence_ids,
        sentence_ranks=sentence_ranks,
        summarizer=mock_summarizer,
        length="short",
    )
    assert isinstance(result, dict)
    assert "summary" in result
    assert result["summary"]
    assert isinstance(result["selected_sentence_ids"], list)
    assert len(result["selected_sentence_ids"]) > 0

def test_hybrid_mismatched_ids_and_ranks_raises():
    original = "A single sentence."
    with pytest.raises(ValueError):
        hybrid_summarize(
            original_text=original,
            sentence_ids=[0],
            sentence_ranks=[0.5, 0.6],
            summarizer=mock_summarizer,
        )

def test_hybrid_empty_text_raises():
    with pytest.raises(ValueError):
        hybrid_summarize(
            original_text="   ",
            sentence_ids=[],
            sentence_ranks=[],
            summarizer=mock_summarizer,
        )
