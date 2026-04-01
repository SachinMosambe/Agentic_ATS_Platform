"""Profile summary builder using Groq."""
from app.agents.base_agent import BaseAgent
from app.agents.tools.llm_client import llm_call_json
from app.models.candidate import Candidate


PROFILE_SYSTEM = "You are a hiring analyst. Respond only in JSON."
PROFILE_PROMPT = """
Candidate scored {ats_score}%. Matched skills: {matched}. Missing skills: {missing}.
LinkedIn flag: {linkedin_flag}. Mismatches: {mismatches}.
Key experience snippets: {experience_chunks}.
Generate JSON:
{{
  "summary": "2-3 sentence summary",
  "pros": ["3 concise bullets"],
  "cons": ["2 concise bullets"]
}}
"""


class ProfileBuilderAgent(BaseAgent):
    def run(self, candidate_id: str, session_id: str) -> dict:
        with self.db_session() as db:
            cand = db.get(Candidate, candidate_id)
            if not cand:
                return {"candidate_id": candidate_id, "status": "built"}

            exp_q = self.query_vectors(
                candidate_id=candidate_id,
                session_id=session_id,
                doc_type="resume",
                section="experience",
                query_text="professional experience",
                n=3,
            )
            chunks = (exp_q.get("documents") or [[]])[0]
            prompt = PROFILE_PROMPT.format(
                ats_score=cand.ats_score or 0,
                matched=cand.skills_matched or [],
                missing=(cand.skills_missing or cand.skills_not_matched or []),
                linkedin_flag=cand.linkedin_flag or "missing",
                mismatches=cand.mismatches or [],
                experience_chunks=chunks,
            )
            out = llm_call_json(PROFILE_SYSTEM, prompt)

            summary = out.get("summary", "")
            pros = out.get("pros", [])
            cons = out.get("cons", [])
            cand.summary = summary
            cand.main_summary = summary  # backward-compatible field
            cand.pros = pros
            cand.cons = cons
            db.commit()
        return {"candidate_id": candidate_id, "status": "built"}

