"""LangGraph session-level ATS multi-agent pipeline."""
import asyncio
from typing import Dict, List

from langgraph.graph import END, StateGraph

from app.agents.ats_score_agent import ATSScoreAgent
from app.agents.evaluator_agent import EvaluatorAgent
from app.agents.linkedin_check_agent import LinkedInAgent
from app.agents.parse_embed_agent import ParseEmbedAgent
from app.agents.profile_builder_agent import ProfileBuilderAgent
from app.agents.rank_agent import RankAgent
from app.agents.state import ATSState
from app.agents.prompts.templates import JD_PARSER_PROMPT, JD_PARSER_SYSTEM
from app.agents.tools.llm_client import llm_call_json
from app.services.chroma_service import add_vectors
from app.services.pdf_parser import extract_text_from_pdf

CONCURRENCY_LIMIT = 20
CHUNK_SIZE = 100


def _jd_parse_node(state: ATSState) -> ATSState:
    jd_text = extract_text_from_pdf(state["jd_path"])
    jd_data = llm_call_json(JD_PARSER_SYSTEM, JD_PARSER_PROMPT.format(jd_text=jd_text[:4000])) if jd_text else {}
    jd_skills = list(dict.fromkeys((jd_data.get("required_skills", []) or []) + (jd_data.get("preferred_skills", []) or [])))
    add_vectors(
        texts=jd_skills,
        session_id=state["session_id"],
        candidate_id=None,
        doc_type="jd",
        section="skill",
    )
    years = 0
    years_raw = (jd_data.get("experience_years") or "").strip()
    if years_raw:
        digits = "".join(ch if ch.isdigit() else " " for ch in years_raw).split()
        years = int(digits[0]) if digits else 0
    return {**state, "jd_skills": jd_skills, "jd_experience_years": years}


async def _fan_out_async(state: ATSState) -> Dict[str, List[str]]:
    sem = asyncio.Semaphore(CONCURRENCY_LIMIT)
    parser = ParseEmbedAgent()
    completed: List[str] = []
    failed: List[str] = []

    async def _run_one(payload: Dict[str, str]) -> Dict[str, str]:
        async with sem:
            try:
                return await parser.run(
                    candidate_id=payload["candidate_id"],
                    resume_pdf=payload["resume_path"],
                    linkedin_pdf=payload.get("linkedin_path", ""),
                    session_id=state["session_id"],
                )
            except Exception:
                return {"candidate_id": payload["candidate_id"], "status": "failed"}

    for i in range(0, len(state["candidate_payloads"]), CHUNK_SIZE):
        chunk = state["candidate_payloads"][i : i + CHUNK_SIZE]
        results = await asyncio.gather(*[_run_one(c) for c in chunk])
        for r in results:
            if r.get("status") == "ok":
                completed.append(r["candidate_id"])
            else:
                failed.append(r["candidate_id"])
    return {"candidate_ids": completed, "failed_ids": failed}


def _fan_out_node(state: ATSState) -> ATSState:
    out = asyncio.run(_fan_out_async(state))
    return {**state, **out}


async def _per_candidate_async(state: ATSState) -> Dict[str, List[str]]:
    ats = ATSScoreAgent()
    li = LinkedInAgent()
    pb = ProfileBuilderAgent()
    ev = EvaluatorAgent()
    sem = asyncio.Semaphore(CONCURRENCY_LIMIT)
    scored_ids: List[str] = []
    built_ids: List[str] = []
    evaluated_ids: List[str] = []

    async def _run_candidate(cid: str) -> None:
        async with sem:
            await asyncio.gather(
                asyncio.to_thread(ats.run, cid, state["session_id"], state["jd_skills"]),
                asyncio.to_thread(li.run, cid, state["session_id"]),
            )
            scored_ids.append(cid)
            await asyncio.to_thread(pb.run, cid, state["session_id"])
            built_ids.append(cid)
            await asyncio.to_thread(ev.run, cid, state["session_id"], state["jd_skills"])
            evaluated_ids.append(cid)

    await asyncio.gather(*[_run_candidate(cid) for cid in state["candidate_ids"]])
    return {"scored_ids": scored_ids, "built_ids": built_ids, "evaluated_ids": evaluated_ids}


def _per_candidate_node(state: ATSState) -> ATSState:
    out = asyncio.run(_per_candidate_async(state))
    return {**state, **out}


def _rank_node(state: ATSState) -> ATSState:
    RankAgent().run(state["session_id"])
    if state["candidate_ids"] and not state["failed_ids"]:
        status = "complete"
    elif state["candidate_ids"]:
        status = "partial"
    else:
        status = "failed"
    return {**state, "session_status": status}


def build_pipeline() -> StateGraph:
    workflow = StateGraph(ATSState)
    workflow.add_node("jd_parse", _jd_parse_node)
    workflow.add_node("fan_out", _fan_out_node)
    workflow.add_node("per_candidate", _per_candidate_node)
    workflow.add_node("rank", _rank_node)
    workflow.set_entry_point("jd_parse")
    workflow.add_edge("jd_parse", "fan_out")
    workflow.add_edge("fan_out", "per_candidate")
    workflow.add_edge("per_candidate", "rank")
    workflow.add_edge("rank", END)
    return workflow.compile()


_pipeline = build_pipeline()


def run_session_pipeline_sync(
    *,
    session_id: str,
    recruiter_id: str,
    job_title: str,
    jd_path: str,
    candidates: List[Dict[str, str]],
) -> dict:
    initial_state: ATSState = {
        "session_id": session_id,
        "recruiter_id": recruiter_id,
        "job_title": job_title,
        "jd_path": jd_path,
        "jd_skills": [],
        "jd_experience_years": 0,
        "candidate_payloads": candidates,
        "candidate_ids": [],
        "failed_ids": [],
        "scored_ids": [],
        "built_ids": [],
        "evaluated_ids": [],
        "session_status": "processing",
    }
    final_state = _pipeline.invoke(initial_state)
    return dict(final_state)
