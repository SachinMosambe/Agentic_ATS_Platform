"""Lean ATS state used by the LangGraph coordinator."""
from typing import Dict, List
from typing_extensions import TypedDict


class ATSState(TypedDict):
    session_id: str
    recruiter_id: str
    job_title: str
    jd_path: str
    jd_skills: List[str]
    jd_experience_years: int
    candidate_payloads: List[Dict[str, str]]
    candidate_ids: List[str]
    failed_ids: List[str]
    scored_ids: List[str]
    built_ids: List[str]
    evaluated_ids: List[str]
    session_status: str
