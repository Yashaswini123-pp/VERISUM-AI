'''Evidence Retrieval Module

Provides a lightweight, offline‑first stub that attempts to fetch a brief snippet of
information for each claim. The current implementation uses the public Wikipedia
API as a simple source of evidence. If a claim cannot be resolved, the evidence
payload is empty.

The public API is:
    retrieve_evidence(claims: List[Claim]) -> EvidenceResult

where ``Claim`` and ``ExtractionResult`` are defined in
``src.claim_extraction.schemas``. The function returns a Pydantic model that
contains a list of ``Evidence`` objects – each linking back to the originating
claim via ``claim_index``.
''' 

from __future__ import annotations

import json
import logging
from typing import List, Optional

import requests
from pydantic import BaseModel

from ..claim_extraction.schemas import Claim

log = logging.getLogger(__name__)

class Evidence(BaseModel):
    """A single piece of evidence linked to a claim.

    ``source`` is a short text excerpt, typically the first paragraph of a
    Wikipedia article. ``url`` points to the original page.
    """
    claim_index: int
    source: str
    url: Optional[str] = None

class EvidenceResult(BaseModel):
    """Container for a batch of evidence items."""
    evidences: List[Evidence] = []

def _search_wikipedia(query: str) -> Optional[dict]:
    """Very small wrapper around the Wikipedia REST API.

    Returns the JSON payload on success or ``None`` on any failure.
    """
    try:
        resp = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/" + requests.utils.quote(query),
            timeout=5,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception as exc:  # pragma: no cover – network errors are rare in CI
        log.debug("Wikipedia lookup failed for %s: %s", query, exc)
    return None

def retrieve_evidence(claims: List[Claim]) -> EvidenceResult:
    """Retrieve evidence snippets for a list of claims.

    The function performs a very cheap lookup: it treats the claim text as a
    Wikipedia search term and returns the summary if available. This keeps the
    module offline‑friendly – it does not require any heavy external services
    beyond a simple HTTP GET.
    """
    evidences: List[Evidence] = []
    for idx, claim in enumerate(claims):
        payload = _search_wikipedia(claim.text)
        if payload and payload.get("extract"):
            evidences.append(
                Evidence(
                    claim_index=idx,
                    source=payload["extract"],
                    url=payload.get("content_urls", {}).get("desktop", {}).get("page"),
                )
            )
        else:
            evidences.append(Evidence(claim_index=idx, source="", url=None))
    return EvidenceResult(evidences=evidences)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Retrieve evidence for claims in a JSON file.")
    parser.add_argument("file", help="Path to a JSON file containing a list of claim dicts.")
    args = parser.parse_args()
    with open(args.file, "r", encoding="utf-8") as f:
        data = json.load(f)
    claims = [Claim(**c) for c in data.get("claims", [])]
    result = retrieve_evidence(claims)
    print(json.dumps(result.dict(), indent=2, ensure_ascii=False))
