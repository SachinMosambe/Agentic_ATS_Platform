"""Evaluator quality gate agent."""
from datetime import datetime, timezone
import re

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate


class EvaluatorAgent(BaseAgent):
    def run(self, candidate_id: str, session_id: str, jd_skills: list[str]) -> dict:
        with self.db_session() as db:
            cand = db.get(Candidate, candidate_id)
            if not cand:
                return {"candidate_id": candidate_id, "status": "rejected"}

            recomputed = 0
            for skill in jd_skills:
                q = self.query_vectors(
                    candidate_id=candidate_id,
                    session_id=session_id,
                    doc_type="resume",
                    section="skill",
                    query_text=skill,
                    n=1,
                )
                d = q.get("distances", [[]])[0] if q else []
                if d and d[0] <= 0.25:
                    recomputed += 1
            recomputed_score = round((recomputed / max(1, len(jd_skills))) * 100, 1)
            score_integrity = abs((cand.ats_score or 0) - recomputed_score) <= 2

            hallucination_check = True
            for skill in (cand.skills_matched or []):
                q = self.query_vectors(
                    candidate_id=candidate_id,
                    session_id=session_id,
                    doc_type="resume",
                    section="skill",
                    query_text=skill,
                    n=1,
                )
                d = q.get("distances", [[]])[0] if q else []
                if not d or d[0] > 0.25:
                    hallucination_check = False
                    break

            linkedin_flag_accurate = True
            if cand.linkedin_available:
                resume = self.get_vectors(candidate_id=candidate_id, session_id=session_id, doc_type="resume", section="skill")
                skills = resume.get("documents", []) or []
                score = cand.linkedin_score if cand.linkedin_score is not None else cand.linkedin_match_score
                expected = "green" if (score or 0) >= 80 else "red"
                if not skills:
                    expected = "red"
                linkedin_flag_accurate = (cand.linkedin_flag == expected)
            else:
                linkedin_flag_accurate = cand.linkedin_flag == "missing"

            summary = (cand.summary or cand.main_summary or "").lower()
            summary_coherent = not (("strong" in summary and (cand.cons or [])) and ("weak" in " ".join(cand.pros or []).lower()))

            exp_years = self._estimate_experience_years(cand.extracted_data or {})
            mentioned_years = self._extract_years_from_summary(summary)
            experience_accurate = mentioned_years <= exp_years if mentioned_years else True

            approved = all([score_integrity, hallucination_check, linkedin_flag_accurate, summary_coherent, experience_accurate])
            status = "approved" if approved else "rejected"
            eval_log = {
                "score_integrity": score_integrity,
                "hallucination_check": hallucination_check,
                "linkedin_flag_accurate": linkedin_flag_accurate,
                "summary_coherent": summary_coherent,
                "experience_accurate": experience_accurate,
                "status": status,
                "evaluated_at": datetime.now(timezone.utc).isoformat(),
            }
            cand.eval_log = eval_log
            cand.eval_status = status
            db.commit()
        return {"candidate_id": candidate_id, "status": status}

    def _estimate_experience_years(self, extracted_data: dict) -> int:
        exp_items = extracted_data.get("resume_experience", []) or []
        return min(40, len(exp_items) * 2)

    def _extract_years_from_summary(self, summary: str) -> int:
        m = re.search(r"(\d+)\+?\s+years", summary)
        return int(m.group(1)) if m else 0

