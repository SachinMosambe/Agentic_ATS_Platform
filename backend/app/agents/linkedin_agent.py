"""LinkedIn consistency agent: compares resume vs LinkedIn profile."""
from app.agents.state import ATSState
from app.agents.prompts.templates import LINKEDIN_PROMPT, LINKEDIN_SYSTEM
from app.agents.tools.llm_client import llm_call_json
from app.core.logging import logger


def linkedin_agent(state: ATSState) -> ATSState:
    """
    Node 2b — LinkedIn Agent (runs in parallel with Scorer agent)
    Checks profile consistency and issues a green/red flag.
    """
    logger.info("linkedin_agent_start", candidate_id=state["candidate_id"])

    resume_text = state.get("resume_text", "")
    linkedin_text = state.get("linkedin_text", "")

    if not linkedin_text:
        return {
            "linkedin_match_score": None,
            "linkedin_summary": "No LinkedIn profile provided.",
            "linkedin_flag": "green",
        }

    try:
        result = llm_call_json(
            LINKEDIN_SYSTEM,
            LINKEDIN_PROMPT.format(
                resume_text=resume_text[:2500],
                linkedin_text=linkedin_text[:2500],
            ),
        )
        score = float(result.get("linkedin_match_score", 75.0))
        flag = "green" if score >= 70 else "red"

        return {
            "linkedin_match_score": score,
            "linkedin_summary": result.get("linkedin_summary", ""),
            "linkedin_flag": flag,
        }

    except Exception as e:
        return {
            "linkedin_match_score": None,
            "linkedin_summary": "Could not analyse LinkedIn profile.",
            "linkedin_flag": "green",
        }
