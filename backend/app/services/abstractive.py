
"""
VERISUM AI - MEMBER 2B
Abstractive, chunked, hierarchical and hybrid summarization.
"""

MODEL_NAME = "sshleifer/distilbart-cnn-12-6"

_tokenizer = None
_model = None
_torch = None


def load_model():
    """Load DistilBART only when required."""

    global _tokenizer, _model, _torch

    if _tokenizer is None or _model is None:
        try:
            import torch
            from transformers import (
                AutoTokenizer,
                AutoModelForSeq2SeqLM
            )

            _torch = torch

            _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

            _model = AutoModelForSeq2SeqLM.from_pretrained(
                MODEL_NAME
            )

            device = torch.device(
                "cuda" if torch.cuda.is_available() else "cpu"
            )

            _model.to(device)
            _model.eval()

        except Exception as error:
            raise RuntimeError(
                f"Could not load DistilBART or PyTorch: {error}"
            ) from error

    return _tokenizer, _model


def chunk_text(text, max_tokens=900):
    """Split long text into smaller token-based chunks."""

    if not isinstance(text, str) or not text.strip():
        return []

    tokenizer, _ = load_model()

    tokens = tokenizer.encode(
        text,
        add_special_tokens=False
    )

    chunks = []

    for start in range(0, len(tokens), max_tokens):
        token_part = tokens[start:start + max_tokens]

        chunk = tokenizer.decode(
            token_part,
            skip_special_tokens=True
        )

        if chunk.strip():
            chunks.append(chunk)

    return chunks


def summarize_chunk(text, summary_length="medium"):
    """Generate an abstractive summary for one chunk."""

    if not isinstance(text, str) or not text.strip():
        return ""

    settings = {
        "short": (20, 60),
        "medium": (40, 100),
        "detailed": (70, 150)
    }

    if summary_length not in settings:
        raise ValueError(
            "summary_length must be short, medium, or detailed"
        )

    tokenizer, model = load_model()

    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=1024
    )

    device = next(model.parameters()).device

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    requested_min, requested_max = settings[summary_length]

    input_length = inputs["input_ids"].shape[1]

    max_length = min(requested_max, max(10, input_length))
    min_length = min(requested_min, max(5, max_length - 5))

    with _torch.no_grad():
        output = model.generate(
            **inputs,
            max_length=max_length,
            min_length=min_length,
            num_beams=4,
            early_stopping=True
        )

    return tokenizer.decode(
        output[0],
        skip_special_tokens=True
    ).strip()


def generate_abstractive_summary(text, summary_length="medium"):
    """Generate an abstractive summary of a complete document."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input document cannot be empty.")

    chunks = chunk_text(text)

    summaries = [
        summarize_chunk(chunk, summary_length)
        for chunk in chunks
    ]

    return " ".join(
        summary for summary in summaries if summary
    ).strip()


def hierarchical_summary(text, summary_length="medium"):
    """Summarize chunks first, then summarize their combined output."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input document cannot be empty.")

    chunks = chunk_text(text)

    if len(chunks) == 1:
        return summarize_chunk(chunks[0], summary_length)

    first_level = [
        summarize_chunk(chunk, summary_length)
        for chunk in chunks
    ]

    combined = " ".join(
        summary for summary in first_level if summary
    )

    if not combined:
        return ""

    second_chunks = chunk_text(combined)

    if len(second_chunks) == 1:
        return summarize_chunk(
            second_chunks[0],
            summary_length
        )

    second_level = [
        summarize_chunk(chunk, summary_length)
        for chunk in second_chunks
    ]

    return " ".join(
        summary for summary in second_level if summary
    ).strip()


def generate_hybrid_summary(
    original_text,
    extractive_summary,
    summary_length="medium"
):
    """Combine Member 2A extractive output with Member 2B AI output."""

    if not isinstance(original_text, str) or not original_text.strip():
        raise ValueError("Original document cannot be empty.")

    if not isinstance(extractive_summary, str) or not extractive_summary.strip():
        raise ValueError("Extractive summary cannot be empty.")

    combined_text = (
        extractive_summary.strip()
        + " "
        + original_text.strip()
    )

    return hierarchical_summary(
        combined_text,
        summary_length
    )


def summarize_all_methods(
    original_text,
    extractive_summary,
    summary_length="medium"
):
    """Return extractive, abstractive and hybrid summaries."""

    abstractive_result = hierarchical_summary(
        original_text,
        summary_length
    )

    hybrid_result = generate_hybrid_summary(
        original_text,
        extractive_summary,
        summary_length
    )

    return {
        "extractive_summary": extractive_summary,
        "abstractive_summary": abstractive_result,
        "hybrid_summary": hybrid_result
    }
