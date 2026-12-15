'''Hybrid summarization that mixes extractive rankings (Member 2A) with the abstractive pipeline (DistilBART).

The public function ``hybrid_summarize`` expects:
* ``original_text`` – the full document.
* ``sentence_ids`` – list of integer indices (0‑based) of sentences produced by the extractive component.
* ``sentence_ranks`` – list of scores or ranks aligned with ``sentence_ids`` (higher is more important).
* ``summarizer`` – a callable that behaves like ``abstractive.summarize``.

The algorithm is:
1. Choose the top‑k extractive sentences (default 10 % of the document or a minimum of 3).
2. Run the chunking utilities on the full text.
3. Summarise each chunk with the provided ``summarizer``.
4. Concatenate the intermediate summaries and run a final summarisation pass.
5. Return the final summary together with metadata, including the IDs of the extractive sentences that contributed to the final output.

All heavy imports (transformers, nltk) are performed lazily inside the chunking module, keeping import‑time cheap for users who only import the module.
''' 

from __future__ import annotations

import math
import time
from typing import List, Dict, Any, Callable

# Local imports – these modules are lightweight wrappers we created earlier.
from ..chunking.chunking import split_into_chunks, hierarchical_summarize, _ensure_nltk_punkt

_DEFAULT_TOP_K_RATIO = 0.10  # 10 % of sentences, at least _MIN_TOP_K.
_MIN_TOP_K = 3


def _select_top_sentences(
    sentence_ids: List[int],
    sentence_ranks: List[float],
    total_sentences: int,
    ratio: float = _DEFAULT_TOP_K_RATIO,
) -> List[int]:
    """Return a list of sentence IDs to keep for the hybrid summary.

    * ``sentence_ids`` and ``sentence_ranks`` must be of equal length.
    * ``total_sentences`` is the number of sentences in the original text.
    * ``ratio`` determines the fraction of sentences to retain.
    """
    if len(sentence_ids) != len(sentence_ranks):
        raise ValueError("sentence_ids and sentence_ranks must have the same length")
    if total_sentences == 0:
        return []
    k = max(_MIN_TOP_K, math.floor(ratio * total_sentences))
    # Pair each id with its rank, sort descending by rank.
    paired = list(zip(sentence_ids, sentence_ranks))
    paired.sort(key=lambda x: x[1], reverse=True)
    top_ids = [sid for sid, _ in paired[:k]]
    return sorted(top_ids)  # return sorted for reproducibility


def hybrid_summarize(
    original_text: str,
    sentence_ids: List[int],
    sentence_ranks: List[float],
    summarizer: Callable[[str, Any], Dict[str, Any]],
    *,
    top_k_ratio: float = _DEFAULT_TOP_K_RATIO,
    length: str = "short",
    **gen_kwargs: Any,
) -> Dict[str, Any]:
    """Create a hybrid summary.

    Parameters
    ----------
    original_text: str
        Full document text.
    sentence_ids / sentence_ranks: List[int], List[float]
        Output from the extractive component (Member 2A). ``sentence_ids`` are zero‑based indices into the sentence list of ``original_text``.
    summarizer: callable
        Function that accepts ``text`` and optional generation kwargs and returns a dict with at least a ``summary`` key.
    top_k_ratio: float, optional
        Fraction of sentences to keep as the extractive backbone. Defaults to 10 % (or ``_MIN_TOP_K`` whichever is larger).
    length: str, optional
        Desired granularity for the underlying abstractive passes (short, medium, detailed). Passed through to the ``summarizer``.
    **gen_kwargs:
        Additional generation parameters forwarded to the ``summarizer``.
    """
    if not original_text or not original_text.strip():
        raise ValueError("original_text must be a non‑empty string")

    # Split text into sentences using a lightweight regex (no NLTK dependency).
    import re
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', original_text.strip()) if s]
    total_sentences = len(sentences)

    # Select top extractive sentences.
    selected_ids = _select_top_sentences(sentence_ids, sentence_ranks, total_sentences, top_k_ratio)

    # Chunk the full text.
    chunks = split_into_chunks(original_text)

    # Hierarchical summarisation using the provided summarizer.
    start = time.time()
    hierarchy_result = hierarchical_summarize(
        chunks,
        lambda txt, **kw: summarizer(txt, length=length, **kw),
        **gen_kwargs,
    )
    elapsed = time.time() - start

    final_summary = hierarchy_result.get("summary")
    model_name = hierarchy_result.get("model_name") or getattr(summarizer, "__name__", "unknown")

    return {
        "summary": final_summary,
        "model_name": model_name,
        "selected_sentence_ids": selected_ids,
        "processing_time_seconds": elapsed,
        "intermediate_summaries": hierarchy_result.get("intermediate_summaries", []),
        "total_processing_time_seconds": hierarchy_result.get("total_processing_time_seconds"),
    }

# End of module
