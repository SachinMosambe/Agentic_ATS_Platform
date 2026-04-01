"""Rank approved candidates for a session."""
from sqlalchemy import desc, select

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate


class RankAgent(BaseAgent):
    def run(self, session_id: str) -> dict:
        with self.db_session() as db:
            rows = db.execute(
                select(Candidate)
                .where(Candidate.session_id == session_id, Candidate.eval_status == "approved")
                .order_by(desc(Candidate.ats_score))
            ).scalars().all()
            for idx, cand in enumerate(rows, start=1):
                cand.rank = idx
            db.commit()
            return {"session_id": session_id, "ranked_count": len(rows)}

