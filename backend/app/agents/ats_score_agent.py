"""ATS scoring via Chroma skill retrieval."""
from typing import Any, Dict, List

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate


class ATSScoreAgent(BaseAgent):
    def run(self, candidate_id: str, session_id: str, jd_skills: List[str]) -> Dict[str, Any]:
        matched: List[str] = []
        missing: List[str] = []

        for skill in jd_skills:
            result = self.query_vectors(
                candidate_id=candidate_id,
                session_id=session_id,
                doc_type="resume",
                section="skill",
                query_text=skill,
                n=1,
            )
            distances = result.get("distances", [[]])[0] if result else []
            if distances and distances[0] <= 0.25:
                matched.append(skill)
            else:
                missing.append(skill)

        ats_score = round((len(matched) / max(1, len(jd_skills))) * 100, 1)
        with self.db_session() as db:
            cand = db.get(Candidate, candidate_id)
            if cand:
                cand.ats_score = ats_score
                cand.skills_matched = matched
                cand.skills_missing = missing
                cand.skills_not_matched = missing  # backward-compatible field
                db.commit()
        return {"candidate_id": candidate_id, "status": "scored"}

