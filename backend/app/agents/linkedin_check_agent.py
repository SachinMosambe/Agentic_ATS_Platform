"""LinkedIn consistency agent using vector comparisons."""
from typing import Dict, List

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate


class LinkedInAgent(BaseAgent):
    def run(self, candidate_id: str, session_id: str) -> Dict[str, str]:
        with self.db_session() as db:
            cand = db.get(Candidate, candidate_id)
            if not cand:
                return {"candidate_id": candidate_id, "status": "checked"}
            if not cand.linkedin_available:
                cand.linkedin_flag = "missing"
                cand.linkedin_score = None
                cand.linkedin_match_score = None
                db.commit()
                return {"candidate_id": candidate_id, "status": "checked"}

        resume = self.get_vectors(candidate_id=candidate_id, session_id=session_id, doc_type="resume", section="skill")
        linkedin = self.get_vectors(candidate_id=candidate_id, session_id=session_id, doc_type="linkedin", section="skill")
        resume_skills: List[str] = resume.get("documents", []) or []
        linkedin_skills: List[str] = linkedin.get("documents", []) or []

        if not resume_skills or not linkedin_skills:
            score = 0.0
            mismatches = resume_skills
        else:
            mismatches = []
            matched = 0
            for skill in resume_skills:
                nearest = self.query_vectors(
                    candidate_id=candidate_id,
                    session_id=session_id,
                    doc_type="linkedin",
                    section="skill",
                    query_text=skill,
                    n=1,
                )
                distances = nearest.get("distances", [[]])[0] if nearest else []
                if distances and distances[0] <= 0.35:
                    matched += 1
                else:
                    mismatches.append(skill)
            score = round((matched / max(1, len(resume_skills))) * 100, 1)

        flag = "green" if score >= 80 else "red"
        with self.db_session() as db:
            cand = db.get(Candidate, candidate_id)
            if cand:
                cand.linkedin_score = score
                cand.linkedin_match_score = score  # backward-compatible field
                cand.linkedin_flag = flag
                cand.mismatches = mismatches
                cand.linkedin_summary = f"LinkedIn consistency score: {score}"
                db.commit()
        return {"candidate_id": candidate_id, "status": "checked"}

