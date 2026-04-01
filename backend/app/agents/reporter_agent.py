"""Reporter agent: currently a no-op placeholder.

In the new architecture, semantic storage is handled by dedicated agents
via ChromaDB, so this node will be repurposed or removed when the
six-agent flow is wired. For now it simply logs completion.
"""
from app.agents.state import ATSState
from app.core.logging import logger


def reporter_agent(state: ATSState) -> ATSState:
    logger.info(
        "reporter_agent_done",
        candidate_id=state["candidate_id"],
        ats_score=state.get("ats_score"),
        linkedin_flag=state.get("linkedin_flag"),
        errors=state.get("errors", []),
    )
    return state
