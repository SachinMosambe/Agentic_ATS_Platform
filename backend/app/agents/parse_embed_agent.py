"""Parse and embed candidate documents."""
import asyncio
from typing import Any, Dict, List

from app.agents.base_agent import BaseAgent
from app.agents.prompts.templates import PARSER_PROMPT, PARSER_SYSTEM
from app.agents.tools.llm_client import llm_call_json
from app.models.candidate import Candidate
from app.services.chroma_service import add_vectors
from app.services.pdf_parser import extract_text_from_pdf


class ParseEmbedAgent(BaseAgent):
    async def run(self, candidate_id: str, resume_pdf: str, linkedin_pdf: str, session_id: str) -> Dict[str, Any]:
        resume_task = asyncio.to_thread(extract_text_from_pdf, resume_pdf)
        linkedin_task = asyncio.to_thread(extract_text_from_pdf, linkedin_pdf) if linkedin_pdf else None
        resume_text, linkedin_text = await asyncio.gather(
            resume_task,
            linkedin_task if linkedin_task is not None else asyncio.sleep(0, result=""),
        )

        resume_data = {}
        if resume_text:
            resume_data = llm_call_json(PARSER_SYSTEM, PARSER_PROMPT.format(resume_text=resume_text[:5000]))

        resume_skills: List[str] = resume_data.get("skills", []) or []
        exp_items = resume_data.get("experience", []) or []
        proj_items = resume_data.get("projects", []) or []
        linkedin_skills = self._extract_light_skills(linkedin_text)

        add_vectors(
            texts=resume_skills,
            session_id=session_id,
            candidate_id=candidate_id,
            doc_type="resume",
            section="skill",
        )
        add_vectors(
            texts=[self._exp_to_text(x) for x in exp_items if isinstance(x, dict)],
            session_id=session_id,
            candidate_id=candidate_id,
            doc_type="resume",
            section="experience",
        )
        add_vectors(
            texts=[str(x) for x in proj_items if str(x).strip()],
            session_id=session_id,
            candidate_id=candidate_id,
            doc_type="resume",
            section="project",
        )

        linkedin_available = bool(linkedin_text.strip())
        if linkedin_available:
            add_vectors(
                texts=linkedin_skills,
                session_id=session_id,
                candidate_id=candidate_id,
                doc_type="linkedin",
                section="skill",
            )

        with self.db_session() as db:
            cand = db.get(Candidate, candidate_id)
            if cand:
                cand.session_id = session_id
                cand.name = resume_data.get("name")
                cand.email = resume_data.get("email")
                cand.phone = resume_data.get("phone")
                cand.location = resume_data.get("location")
                cand.linkedin_available = linkedin_available
                cand.extracted_data = {
                    "resume_skills": resume_skills,
                    "resume_experience": exp_items,
                    "resume_projects": proj_items,
                    "linkedin_skills": linkedin_skills,
                }
                db.commit()

        return {"candidate_id": candidate_id, "status": "ok"}

    def _extract_light_skills(self, text: str) -> List[str]:
        if not text:
            return []
        lines = [ln.strip(" -•\t") for ln in text.splitlines()]
        out: List[str] = []
        for ln in lines:
            if not ln:
                continue
            if len(ln) <= 40 and any(ch.isalpha() for ch in ln):
                out.append(ln)
            if len(out) >= 80:
                break
        return out

    def _exp_to_text(self, exp: Dict[str, Any]) -> str:
        return " | ".join(
            [
                str(exp.get("title", "")).strip(),
                str(exp.get("company", "")).strip(),
                str(exp.get("duration", "")).strip(),
                str(exp.get("description", "")).strip(),
            ]
        ).strip(" |")

