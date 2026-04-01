import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_recruiter
from app.db.session import get_db
from app.models.recruiter import Recruiter
from app.models.scoring_job import ScoringJob
from app.schemas.job import JobStatusResponse, ScoringJobResponse

router = APIRouter()


@router.get("/", response_model=list[ScoringJobResponse])
async def list_jobs(
    db: AsyncSession = Depends(get_db),
    current: Recruiter = Depends(get_current_recruiter),
):
    result = await db.execute(
        select(ScoringJob)
        .where(ScoringJob.recruiter_id == current.id)
        .order_by(ScoringJob.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current: Recruiter = Depends(get_current_recruiter),
):
    job = await db.get(ScoringJob, job_id)
    if not job or str(job.recruiter_id) != str(current.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    progress = 0.0
    if job.total_candidates > 0:
        progress = round((job.processed_candidates / job.total_candidates) * 100, 1)

    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        progress_pct=progress,
        total=job.total_candidates,
        processed=job.processed_candidates,
        failed=job.failed_candidates,
        completed_at=job.completed_at,
    )


@router.get("/{job_id}", response_model=ScoringJobResponse)
async def get_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current: Recruiter = Depends(get_current_recruiter),
):
    job = await db.get(ScoringJob, job_id)
    if not job or str(job.recruiter_id) != str(current.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job
