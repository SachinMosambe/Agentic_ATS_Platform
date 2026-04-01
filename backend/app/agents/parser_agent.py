"""Parser agent: extracts text from PDFs and structured data from resume + JD."""
from app.agents.state import ATSState
from app.agents.prompts.templates import (
    JD_PARSER_PROMPT,
    JD_PARSER_SYSTEM,
    PARSER_PROMPT,
    PARSER_SYSTEM,
)
from app.agents.tools.llm_client import llm_call_json
from app.core.logging import logger
from app.services.pdf_parser import extract_text_from_pdf


def parser_agent(state: ATSState) -> ATSState:
    """
    Node 1 — Parser Agent
    Reads PDF text and extracts structured candidate + JD data.
    """
    logger.info("parser_agent_start", candidate_id=state["candidate_id"])
    errors = list(state.get("errors", []))

    # ─── Extract raw text ────────────────────────────────────────
    jd_text = extract_text_from_pdf(state["jd_path"])
    resume_text = extract_text_from_pdf(state["resume_path"])
    linkedin_text = extract_text_from_pdf(state["linkedin_path"])

    if not jd_text:
        errors.append("Failed to extract text from JD PDF")
    if not resume_text:
        errors.append("Failed to extract text from resume PDF")

    # ─── Parse resume structure ───────────────────────────────────
    resume_data = {}
    if resume_text:
        try:
            resume_data = llm_call_json(
                PARSER_SYSTEM,
                PARSER_PROMPT.format(resume_text=resume_text[:4000]),
            )
        except Exception as e:
            errors.append(f"Resume parse error: {e}")

    # ─── Parse JD structure ───────────────────────────────────────
    jd_data = {}
    if jd_text:
        try:
            jd_data = llm_call_json(
                JD_PARSER_SYSTEM,
                JD_PARSER_PROMPT.format(jd_text=jd_text[:3000]),
            )
        except Exception as e:
            errors.append(f"JD parse error: {e}")

    return {
        **state,
        "jd_text": jd_text,
        "resume_text": resume_text,
        "linkedin_text": linkedin_text,
        "name": resume_data.get("name"),
        "email": resume_data.get("email"),
        "phone": resume_data.get("phone"),
        "location": resume_data.get("location"),
        "resume_skills": resume_data.get("skills", []),
        "resume_experience": resume_data.get("experience", []),
        "resume_education": resume_data.get("education", []),
        "jd_required_skills": jd_data.get("required_skills", []),
        "jd_preferred_skills": jd_data.get("preferred_skills", []),
        "extracted_data": {**resume_data, "jd": jd_data},
        "errors": errors,
    }
