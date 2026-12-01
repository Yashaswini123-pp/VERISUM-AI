
from app.services.document_processor import extract_text_from_file, extract_text_from_string
from app.services.preprocessing import preprocess_document
from app.services.extractive import generate_extractive_summary


def summarize_file(file_path, summary_length="medium"):
    original_text = extract_text_from_file(file_path)
    return summarize_text(original_text, summary_length)


def summarize_text(text, summary_length="medium"):
    original_text = extract_text_from_string(text)

    processed = preprocess_document(original_text)

    result = generate_extractive_summary(
        processed["sentences"],
        summary_length
    )

    return {
        "original_text": original_text,
        "cleaned_text": processed["cleaned_text"],
        "sentences": processed["sentences"],
        "extractive_summary": result["summary"],
        "selected_sentence_ids": result["selected_sentence_ids"],
        "sentence_scores": result["sentence_scores"]
    }

from app.services.abstractive import (
    generate_abstractive_summary,
    hierarchical_summary,
    generate_hybrid_summary
)


def summarize_complete(text, summary_length="medium"):
    """Combine Member 2A and Member 2B summarization."""

    # Member 2A: Extractive summarization
    extractive_result = summarize_text(text, summary_length)

    # Member 2B: Abstractive summarization
    abstractive_result = generate_abstractive_summary(
        extractive_result["cleaned_text"],
        summary_length
    )

    # Hybrid: Combine original text and extractive summary
    hybrid_result = generate_hybrid_summary(
        extractive_result["cleaned_text"],
        extractive_result["extractive_summary"],
        summary_length
    )

    return {
        "extractive_summary": extractive_result["extractive_summary"],
        "abstractive_summary": abstractive_result,
        "hybrid_summary": hybrid_result,
        "selected_sentence_ids": extractive_result["selected_sentence_ids"],
        "sentence_scores": extractive_result["sentence_scores"]
    }

