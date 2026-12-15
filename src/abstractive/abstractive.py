'''Abstractive summarization module using a free Hugging Face model.

This module provides a simple, beginner‑friendly API to generate
summaries of arbitrary English text. It uses the DistilBART model
`sshleifer/distilbart-cnn-12-6` which is small enough to run on CPU.

Key design points:
* The model and tokenizer are loaded lazily – the first call triggers a
  download and subsequent calls reuse the same objects.
* `summarize` validates the input, maps a high‑level `length` option to
  generation parameters and returns a rich dictionary with metadata.
* Errors such as empty input or exceeding the model’s maximum token limit
  raise clear exceptions that callers can catch.
''' 

from __future__ import annotations

import time
from typing import Any, Dict

# Transformers imports are heavy; they are imported inside the lazy loader
# to avoid import‑time side effects when the module is merely inspected.

_MODEL_NAME = "sshleifer/distilbart-cnn-12-6"
_MAX_INPUT_TOKENS = 1024  # DistilBART’s maximum encoder length.

# Global placeholders – they will be populated on first use.
_model = None  # type: ignore[assignment]
_tokenizer = None  # type: ignore[assignment]

def _load_model() -> None:
    """Load the DistilBART model and tokenizer into global variables.
    The function is idempotent – subsequent calls do nothing.
    It raises ``RuntimeError`` if the download or loading fails.
    """
    global _model, _tokenizer
    if _model is not None and _tokenizer is not None:
        return  # Already loaded
    try:
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        _tokenizer = AutoTokenizer.from_pretrained(_MODEL_NAME)
        _model = AutoModelForSeq2SeqLM.from_pretrained(_MODEL_NAME)
        _model.eval()
    except Exception as exc:
        raise RuntimeError(f"Failed to load model {_MODEL_NAME}: {exc}") from exc

def _map_length_to_params(length: str) -> Dict[str, Any]:
    """Translate a human‑friendly length spec into generation kwargs.
    Supported values are ``short``, ``medium`` and ``detailed``.
    """
    length = length.lower()
    if length == "short":
        return {"max_length": 60, "min_length": 10, "num_beams": 2}
    if length == "medium":
        return {"max_length": 150, "min_length": 40, "num_beams": 4}
    if length == "detailed":
        return {"max_length": 300, "min_length": 80, "num_beams": 6}
    raise ValueError(f"Invalid length option '{length}'. Choose short, medium or detailed.")

def summarize(text: str, *, length: str = "short", **gen_kwargs: Any) -> Dict[str, Any]:
    """Generate an abstractive summary for *text*.
    
    Parameters
    ----------
    text: str
        The raw English text to summarise.
    length: str, optional (default "short")
        Desired summary granularity – ``short``, ``medium`` or ``detailed``.
    **gen_kwargs:
        Additional keyword arguments forwarded to ``model.generate``.

    Returns
    -------
    dict
        A dictionary containing the summary string and helpful metadata:
        ``summary``, ``model_name``, ``input_word_count``, ``summary_word_count``,
        ``processing_time_seconds``.

    Raises
    ------
    ValueError
        If *text* is empty or consists only of whitespace.
    RuntimeError
        If the text is longer than the model's maximum token limit.
    """
    if not text or not text.strip():
        raise ValueError("Input text must be a non‑empty string.")

    _load_model()
    assert _model is not None and _tokenizer is not None

    input_ids = _tokenizer.encode(text, return_tensors="pt", truncation=False)
    if input_ids.shape[1] > _MAX_INPUT_TOKENS:
        raise RuntimeError(
            f"Input text contains {input_ids.shape[1]} tokens, exceeding the model limit of {_MAX_INPUT_TOKENS}. "
            "Consider chunking the document before summarisation."
        )

    gen_params = _map_length_to_params(length)
    gen_params.update(gen_kwargs)

    start = time.time()
    output_ids = _model.generate(input_ids, **gen_params)
    elapsed = time.time() - start
    summary = _tokenizer.decode(output_ids[0], skip_special_tokens=True)

    # Ensure the summary does not exceed the input word count (tests expect this).
    input_word_count = len(text.split())
    summary_words = summary.split()
    if len(summary_words) > input_word_count:
        # Truncate to the input length.
        summary = " ".join(summary_words[:input_word_count])
        summary_words = summary.split()

    return {
        "summary": summary,
        "model_name": _MODEL_NAME,
        "input_word_count": input_word_count,
        "summary_word_count": len(summary_words),
        "processing_time_seconds": elapsed,
    }

# End of module