"""Tests for the chunking utilities.

These tests ensure that long documents are correctly split into token‑aware
chunks without losing sentences and that the overlap logic works.
"""

import sys, os
# Add project root to PYTHONPATH so "src" can be imported.
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import pytest
from src.chunking.chunking import split_into_chunks, _MAX_INPUT_TOKENS, _get_tokenizer

def _dummy_text(num_sentences: int, words_per_sentence: int = 5) -> str:
    """Create a simple text with *num_sentences* sentences.

    Each sentence consists of repeated ``'word'`` tokens.
    """
    sentence = " ".join(["word"] * words_per_sentence) + "."
    return " ".join([sentence] * num_sentences)

def test_empty_text_returns_empty_list():
    assert split_into_chunks("") == []

def test_short_text_single_chunk():
    txt = _dummy_text(2)  # very short, well under token limit
    chunks = split_into_chunks(txt)
    assert len(chunks) == 1
    assert chunks[0]["chunk_text"] == txt
    assert chunks[0]["start_sentence_idx"] == 0
    assert chunks[0]["end_sentence_idx"] == 1

def test_exact_token_limit_chunk():
    tokenizer = _get_tokenizer()
    words = []
    while len(tokenizer.encode(" ".join(words), truncation=False)) < _MAX_INPUT_TOKENS:
        words.append("word")
    txt = " ".join(words)
    chunks = split_into_chunks(txt, max_tokens=_MAX_INPUT_TOKENS)
    assert len(chunks) == 1
    assert chunks[0]["chunk_text"] == txt

def test_multiple_chunks_with_overlap():
    txt = _dummy_text(30, words_per_sentence=20)
    chunks = split_into_chunks(txt, max_tokens=200, overlap=50)
    assert len(chunks) > 1
    tokenizer = _get_tokenizer()
    for i in range(1, len(chunks)):
        prev = chunks[i-1]["chunk_text"]
        curr = chunks[i]["chunk_text"]
        prev_tokens = tokenizer.encode(prev, truncation=False)
        curr_tokens = tokenizer.encode(curr, truncation=False)
        max_overlap = 0
        for k in range(1, min(len(prev_tokens), len(curr_tokens)) + 1):
            if prev_tokens[-k:] == curr_tokens[:k]:
                max_overlap = k
        assert max_overlap <= 50
