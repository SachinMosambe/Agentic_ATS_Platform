"""Scorer agent: generates the ATS score via LLM + semantic similarity."""
from app.agents.state import ATSState
from app.agents.prompts.templates import SCORER_PROMPT, SCORER_SYSTEM
from app.agents.tools.llm_client import llm_call_json
from app.core.logging import logger
from app.services.embedding_service import cosine_similarity, embed_single


def _norm_skill(s: str) -> str:
    return (s or "").strip().lower()


def _skill_matches(jd_skill: str, candidate_skills: list[str]) -> bool:
    """
    Simple substring matcher to avoid LLM hallucinating skill matches.
    - "python" matches "python 3.11"
    - "fastapi" matches "FastAPI"
    """
    jd = _norm_skill(jd_skill)
    if not jd:
        return False

    for cand in candidate_skills:
        c = _norm_skill(cand)
        if not c:
            continue
        if jd in c or c in jd:
            return True
    return False


def scorer_agent(state: ATSState) -> ATSState:
    """
    Node 2a — Scorer Agent (runs in parallel with LinkedIn agent)
    Computes ATS score, matched/unmatched skills, summary, pros, cons.
    """
    logger.info("scorer_agent_start", candidate_id=state["candidate_id"])
    errors = list(state.get("errors", []))

    resume_text = state.get("resume_text", "")
    jd_text = state.get("jd_text", "")

    if not resume_text or not jd_text:
        # In parallel mode, don't return the full state (avoids concurrent
        # writes to shared keys like jd_path).
        logger.warning("scorer_agent_skipped", candidate_id=state["candidate_id"])
        return {"ats_score": 0.0}

    # ─── Semantic similarity as a calibration signal ──────────────
    try:
        resume_emb = embed_single(resume_text[:2000])
        jd_emb = embed_single(jd_text[:2000])
        semantic_score = cosine_similarity(resume_emb, jd_emb) * 100
    except Exception as e:
        errors.append(f"Embedding error: {e}")
        resume_emb = None
        semantic_score = 50.0  # neutral fallback

    # ─── LLM scoring ─────────────────────────────────────────────
    try:
        result = llm_call_json(
            SCORER_SYSTEM,
            SCORER_PROMPT.format(
                jd_text=jd_text[:3000],
                resume_text=resume_text[:3000],
                required_skills=state.get("jd_required_skills", []),
                preferred_skills=state.get("jd_preferred_skills", []),
                candidate_skills=state.get("resume_skills", []),
            ),
        )

        # Blend LLM score (80%) + semantic similarity (20%) for robustness
        llm_score = float(result.get("ats_score", semantic_score))
        final_score = round(llm_score * 0.8 + semantic_score * 0.2, 1)
        final_score = max(0.0, min(100.0, final_score))  # clamp to [0, 100]

        # ─── Deterministic skill match lists ─────────────────────
        # Make skills_matched / skills_not_matched based on parsed resume skills
        # against the JD skills lists, to reduce "dummy"/hallucinated skill tags.
        jd_required = state.get("jd_required_skills", []) or []
        jd_preferred = state.get("jd_preferred_skills", []) or []
        candidate_skills = state.get("resume_skills", []) or []

        # Keep original order for stable UI.
        seen = set()
        jd_all: list[str] = []
        for s in [*jd_required, *jd_preferred]:
            ns = _norm_skill(s)
            if ns and ns not in seen:
                seen.add(ns)
                jd_all.append(s)

        skills_matched: list[str] = []
        skills_not_matched: list[str] = []
        for jd_skill in jd_all:
            if _skill_matches(jd_skill, candidate_skills):
                skills_matched.append(jd_skill)
            else:
                skills_not_matched.append(jd_skill)

        result["skills_matched"] = skills_matched
        result["skills_not_matched"] = skills_not_matched

    except Exception as e:
        errors.append(f"Scorer LLM error: {e}")
        result = {}
        final_score = round(semantic_score, 1)

    return {
        "ats_score": final_score,
        "skills_matched": result.get("skills_matched", []),
        "skills_not_matched": result.get("skills_not_matched", []),
        "main_summary": result.get("main_summary", ""),
        "pros": result.get("pros", []),
        "cons": result.get("cons", []),
        "resume_embedding": resume_emb,
    }
