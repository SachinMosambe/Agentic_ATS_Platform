"""Compatibility wrapper over Chroma service.

Kept to avoid breaking imports while the codebase migrates from Faiss.
"""
from typing import List

from app.services.chroma_service import add_vectors, query_vectors


def ensure_collection() -> None:
    # Lazy init is handled in chroma_service.
    return None


def upsert_candidate_vector(candidate_id: str, vector: List[float], payload: dict) -> None:
    # Legacy API placeholder; new flow writes sectioned vectors via add_vectors.
    session_id = payload.get("session_id")
    if not session_id:
        return
    add_vectors(
        texts=[payload.get("text", "")] if payload.get("text") else [],
        session_id=session_id,
        candidate_id=candidate_id,
        doc_type=payload.get("doc_type", "resume"),
        section=payload.get("section", "summary"),
    )


def search_similar_candidates(
    query_vector: List[float],
    recruiter_id: str,
    top_k: int = 10,
    min_score: float = 0.5,
) -> List[dict]:
    # Deprecated signature retained; vector search by raw vector is no longer used.
    return []

