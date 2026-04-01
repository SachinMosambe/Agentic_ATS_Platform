"""Base class for self-sufficient ATS agents."""
from typing import Any, Dict

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.services.chroma_service import get_vectors, query_vectors
from app.services.embedding_service import embed_single


_engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)
_SessionLocal = sessionmaker(bind=_engine)


class BaseAgent:
    def db_session(self) -> Session:
        return _SessionLocal()

    def embed(self, text: str) -> list[float]:
        return embed_single(text)

    def query_vectors(
        self,
        *,
        candidate_id: str,
        session_id: str,
        doc_type: str,
        section: str,
        query_text: str,
        n: int = 5,
    ) -> Dict[str, Any]:
        return query_vectors(
            query_text=query_text,
            session_id=session_id,
            candidate_id=candidate_id,
            doc_type=doc_type,
            section=section,
            n_results=n,
        )

    def get_vectors(
        self,
        *,
        candidate_id: str,
        session_id: str,
        doc_type: str,
        section: str,
    ) -> Dict[str, Any]:
        return get_vectors(
            session_id=session_id,
            candidate_id=candidate_id,
            doc_type=doc_type,
            section=section,
        )

