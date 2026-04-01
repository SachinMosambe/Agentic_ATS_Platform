import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class CandidateBase(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    job_applied: Optional[str] = None


class CandidateResponse(CandidateBase):
    id: uuid.UUID
    recruiter_id: uuid.UUID
    scoring_job_id: Optional[uuid.UUID] = None
    resume_path: Optional[str] = None
    linkedin_path: Optional[str] = None
    ats_score: Optional[float] = None
    rank: Optional[int] = None
    linkedin_match_score: Optional[float] = None
    linkedin_score: Optional[float] = None
    linkedin_available: Optional[bool] = None
    main_summary: Optional[str] = None
    summary: Optional[str] = None
    linkedin_summary: Optional[str] = None
    linkedin_flag: Optional[str] = None
    skills_matched: Optional[List[str]] = None
    skills_not_matched: Optional[List[str]] = None
    skills_missing: Optional[List[str]] = None
    mismatches: Optional[List[str]] = None
    pros: Optional[List[str]] = None
    cons: Optional[List[str]] = None
    eval_log: Optional[dict] = None
    eval_status: Optional[str] = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CandidateListResponse(BaseModel):
    candidates: List[CandidateResponse]
    total: int
    page: int
    page_size: int


class ShortlistRequest(BaseModel):
    candidate_ids: List[uuid.UUID]
