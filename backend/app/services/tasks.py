"""Celery tasks that bridge the async agent pipeline to the sync worker."""
import asyncio
from datetime import datetime, timezone
from typing import List

from celery import shared_task
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import logger
from app.core.celery_app import celery_app

# Sync engine for Celery workers (asyncpg not supported in sync context)
_sync_engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)


def _get_sync_session() -> Session:
    return Session(bind=_sync_engine)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def run_scoring_pipeline(
    self,
    job_id: str,
    recruiter_id: str,
    jd_path: str,
    job_title: str,
    candidates: List[dict],
):
    """
    Celery task that runs the full LangGraph multi-agent scoring pipeline
    for every candidate in the job.
    """
    with _get_sync_session() as db:
        try:
            # Import inside the task process. If this fails, we still update the job row
            # so it doesn't remain stuck in `pending` forever.
            from app.models.scoring_job import ScoringJob
            from app.models.candidate import Candidate
        except Exception as exc:
            db.execute(
                text(
                    """
                    UPDATE scoring_jobs
                    SET status = 'failed',
                        processed_candidates = COALESCE(total_candidates, 0),
                        failed_candidates = COALESCE(total_candidates, 0),
                        error_message = :err,
                        completed_at = NOW()
                    WHERE id = :job_id
                    """
                ),
                {"err": str(exc), "job_id": job_id},
            )
            db.commit()
            logger.error("scoring_job_import_failed", job_id=job_id, error=str(exc))
            return

        job = db.get(ScoringJob, job_id)
        if not job:
            logger.error("scoring_job_not_found", job_id=job_id)
            return

        # Import inside the worker (after model import/registry is ready).
        from app.agents.pipeline import run_session_pipeline_sync

        job.status = "processing"
        db.commit()

        processed = 0
        failed = 0

        try:
            # Mark all candidates as processing up front
            for cand_payload in candidates:
                candidate = db.get(Candidate, cand_payload["candidate_id"])
                if candidate:
                    candidate.status = "processing"
            db.commit()

            state = run_session_pipeline_sync(
                session_id=job_id,
                recruiter_id=recruiter_id,
                job_title=job_title,
                jd_path=jd_path,
                candidates=candidates,
            )

            ok_ids = set(state.get("candidate_ids", []))
            failed_ids = set(state.get("failed_ids", []))
            processed = len(ok_ids) + len(failed_ids)
            failed = len(failed_ids)

            for cand_payload in candidates:
                candidate = db.get(Candidate, cand_payload["candidate_id"])
                if not candidate:
                    continue
                candidate.status = "completed" if str(candidate.id) in ok_ids else "failed"

            job.processed_candidates = processed
            job.failed_candidates = failed
            db.commit()

            # Finalise job
            job.status = "completed" if failed == 0 else ("partial" if processed > 0 else "failed")
            job.completed_at = datetime.now(timezone.utc)
            db.commit()

            logger.info(
                "scoring_job_finished",
                job_id=job_id,
                processed=processed,
                failed=failed,
                status=job.status,
            )
        except Exception as exc:
            # Catch any unexpected failure to avoid leaving the job in `pending`.
            job.status = "failed"
            job.error_message = str(exc)
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
            logger.error("scoring_job_failed_unexpected", job_id=job_id, error=str(exc))
            return
