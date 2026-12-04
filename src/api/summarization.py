"""FastAPI router exposing summarization endpoints for the VeriSum project.

Two methods are supported:
* ``abstractive`` – uses the DistilBART model to generate a summary.
* ``hybrid`` – combines extractive sentence rankings (provided by the client) with the abstractive pipeline.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, validator
from typing import List, Literal, Optional

router = APIRouter()

class SummarizeRequest(BaseModel):
    text: str = Field(..., description="Original document to summarise.")
    method: Literal["abstractive", "hybrid"] = Field(..., description="Summarisation method.")
    length: Optional[Literal["short", "medium", "detailed"]] = Field("short", description="Desired summary granularity.")
    sentence_ids: Optional[List[int]] = Field(None, description="Indices of extractive sentences (0‑based).")
    sentence_ranks: Optional[List[float]] = Field(None, description="Corresponding importance scores for the extractive sentences.")

    @validator("sentence_ids", "sentence_ranks", each_item=False)
    def list_or_none(cls, v):
        return v

class SummaryResponse(BaseModel):
    summary: str
    method: str
    model_name: str
    input_word_count: int
    summary_word_count: int
    processing_time_seconds: float
    source_sentence_ids: Optional[List[int]] = None

@router.post("/summarize", response_model=SummaryResponse)
def summarize_endpoint(request: SummarizeRequest) -> SummaryResponse:
    """Dispatch to the requested summarisation implementation.

    Raises ``HTTPException`` with status 400 for malformed requests.
    """
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Input text must be non‑empty.")

    if request.method == "abstractive":
        from ..abstractive.abstractive import summarize as abstractive_summarize
        result = abstractive_summarize(request.text, length=request.length)
        return SummaryResponse(
            summary=result["summary"],
            method="abstractive",
            model_name=result["model_name"],
            input_word_count=result["input_word_count"],
            summary_word_count=result["summary_word_count"],
            processing_time_seconds=result["processing_time_seconds"],
            source_sentence_ids=None,
        )
    else:  # hybrid
        if not request.sentence_ids or not request.sentence_ranks:
            raise HTTPException(status_code=400, detail="Hybrid summarisation requires sentence_ids and sentence_ranks.")
        if len(request.sentence_ids) != len(request.sentence_ranks):
            raise HTTPException(status_code=400, detail="sentence_ids and sentence_ranks must have the same length.")
        from ..hybrid.hybrid import hybrid_summarize
        from ..abstractive.abstractive import summarize as abstractive_summarize
        result = hybrid_summarize(
            original_text=request.text,
            sentence_ids=request.sentence_ids,
            sentence_ranks=request.sentence_ranks,
            summarizer=abstractive_summarize,
            length=request.length,
        )
        return SummaryResponse(
            summary=result["summary"],
            method="hybrid",
            model_name=result.get("model_name", "unknown"),
            input_word_count=len(request.text.split()),
            summary_word_count=len(result["summary"].split()),
            processing_time_seconds=result.get("processing_time_seconds", 0.0),
            source_sentence_ids=result.get("selected_sentence_ids"),
        )
