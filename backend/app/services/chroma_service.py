"""ChromaDB persistent vector store for ATS agents.

This replaces the previous Faiss-based store and is designed around:
- a single persistent collection (`ats_vectors`)
- strict metadata filtering by session_id, candidate_id, doc_type, and section
"""
from functools import lru_cache
from typing import Any, Dict, List, Optional
import uuid

import chromadb

from app.core.config import settings
from app.core.logging import logger
from app.services.embedding_service import embed_texts


COLLECTION_NAME = "ats_vectors"


@lru_cache(maxsize=1)
def _get_client() -> chromadb.ClientAPI:
    """Create a persistent Chroma client (process-wide singleton)."""
    try:
        client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
        logger.info("chroma_client_initialized", path=settings.CHROMA_DB_PATH)
        return client
    except Exception as exc:
        logger.error("chroma_client_init_failed", error=str(exc))
        raise


@lru_cache(maxsize=1)
def _get_collection() -> chromadb.Collection:
    """Return the shared ATS collection, creating it if needed."""
    client = _get_client()
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    logger.info("chroma_collection_ready", name=COLLECTION_NAME)
    return collection


def add_vectors(
    *,
    texts: List[str],
    session_id: str,
    candidate_id: Optional[str],
    doc_type: str,
    section: str,
    extra_metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Embed and add a batch of texts to Chroma with consistent metadata."""
    if not texts:
        return

    collection = _get_collection()
    embeddings = embed_texts(texts)

    base_meta: Dict[str, Any] = {
        "session_id": session_id,
        "doc_type": doc_type,
        "section": section,
    }
    if candidate_id is not None:
        base_meta["candidate_id"] = candidate_id

    metadatas: List[Dict[str, Any]] = []
    documents: List[str] = []
    ids: List[str] = []

    for idx, text in enumerate(texts):
        meta = dict(base_meta)
        if extra_metadata:
            meta.update(extra_metadata)
        metadatas.append(meta)
        documents.append(text)
        # IDs only need to be unique within the collection
        ids.append(f"{session_id}:{candidate_id or 'session'}:{doc_type}:{section}:{idx}:{uuid.uuid4().hex}")

    try:
        collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        logger.debug(
            "chroma_vectors_added",
            count=len(texts),
            session_id=session_id,
            candidate_id=candidate_id,
            doc_type=doc_type,
            section=section,
        )
    except Exception as exc:
        logger.error("chroma_add_failed", error=str(exc))
        raise


def query_vectors(
    *,
    query_text: str,
    session_id: str,
    candidate_id: Optional[str],
    doc_type: str,
    section: str,
    n_results: int = 5,
) -> Dict[str, Any]:
    """Run a semantic query over a filtered slice of the collection."""
    collection = _get_collection()

    filters: List[Dict[str, Any]] = [
        {"session_id": {"$eq": session_id}},
        {"doc_type": {"$eq": doc_type}},
        {"section": {"$eq": section}},
    ]
    if candidate_id is not None:
        filters.append({"candidate_id": {"$eq": candidate_id}})

    where = {"$and": filters}

    try:
        return collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where,
        )
    except Exception as exc:
        logger.error("chroma_query_failed", error=str(exc))
        raise


def get_vectors(
    *,
    session_id: str,
    candidate_id: Optional[str],
    doc_type: str,
    section: str,
) -> Dict[str, Any]:
    """Fetch all vectors for the given filter without running a similarity query."""
    collection = _get_collection()

    filters: List[Dict[str, Any]] = [
        {"session_id": {"$eq": session_id}},
        {"doc_type": {"$eq": doc_type}},
        {"section": {"$eq": section}},
    ]
    if candidate_id is not None:
        filters.append({"candidate_id": {"$eq": candidate_id}})

    where = {"$and": filters}

    try:
        return collection.get(where=where)
    except Exception as exc:
        logger.error("chroma_get_failed", error=str(exc))
        raise


def delete_session(session_id: str) -> None:
    """Delete all vectors for a given session (used for cleanup)."""
    collection = _get_collection()
    try:
        collection.delete(where={"session_id": {"$eq": session_id}})
        logger.info("chroma_session_deleted", session_id=session_id)
    except Exception as exc:
        logger.error("chroma_delete_failed", error=str(exc))
        raise

