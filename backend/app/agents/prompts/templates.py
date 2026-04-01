"""
Centralised prompt templates for every agent.
Keeping prompts here makes A/B testing and iteration easy.
"""

# ─── Parser Agent ────────────────────────────────────────────────

PARSER_SYSTEM = """You are a precise resume parser. Extract structured information from the resume text provided.
Return ONLY valid JSON — no markdown, no preamble, no explanation.
If a field is not present, use null.
"""

PARSER_PROMPT = """Extract the following fields from this resume:

RESUME TEXT:
{resume_text}

Return JSON with this exact schema:
{{
  "name": "string or null",
  "email": "string or null",
  "phone": "string or null",
  "location": "string or null",
  "skills": ["list", "of", "skills"],
  "experience": [
    {{
      "title": "Job Title",
      "company": "Company Name",
      "duration": "2020 - 2023",
      "description": "brief description"
    }}
  ],
  "education": [
    {{
      "degree": "B.Tech Computer Science",
      "institution": "IIT Bombay",
      "year": "2018"
    }}
  ]
}}
"""

# ─── JD Parser ───────────────────────────────────────────────────

JD_PARSER_SYSTEM = """You are a job description analyser. Extract skills and requirements.
Return ONLY valid JSON."""

JD_PARSER_PROMPT = """Analyse this job description and extract required and preferred skills.

JOB DESCRIPTION:
{jd_text}

Return JSON:
{{
  "required_skills": ["skill1", "skill2"],
  "preferred_skills": ["skill3", "skill4"],
  "experience_years": "3-5 years or null",
  "role_summary": "one sentence summary of the role"
}}
"""

# ─── Scorer Agent ────────────────────────────────────────────────

SCORER_SYSTEM = """You are an expert ATS scoring engine. Evaluate candidate resumes against job descriptions.
Be objective and consistent. Return ONLY valid JSON."""

SCORER_PROMPT = """Score this candidate against the job description.

JOB DESCRIPTION:
{jd_text}

CANDIDATE RESUME:
{resume_text}

JD REQUIRED SKILLS: {required_skills}
JD PREFERRED SKILLS: {preferred_skills}
CANDIDATE SKILLS: {candidate_skills}

Scoring criteria:
- Skills match (40%): how many required/preferred skills the candidate has
- Experience relevance (30%): how well their experience aligns with the role
- Education fit (10%): degree and institution relevance
- Overall profile strength (20%): clarity, achievements, progression

Return JSON:
{{
  "ats_score": 78.5,
  "skills_matched": ["Python", "FastAPI"],
  "skills_not_matched": ["Kubernetes", "Terraform"],
  "main_summary": "3-4 sentence summary of candidate fit for this role",
  "pros": ["Strong Python background", "Relevant industry experience"],
  "cons": ["No cloud infrastructure experience", "Short tenure at previous roles"]
}}
"""

# ─── LinkedIn Agent ──────────────────────────────────────────────

LINKEDIN_SYSTEM = """You are a profile consistency analyser. Compare a candidate's resume with their LinkedIn profile.
Identify inconsistencies that could indicate resume inflation.
Return ONLY valid JSON."""

LINKEDIN_PROMPT = """Compare this candidate's resume with their LinkedIn profile.

RESUME:
{resume_text}

LINKEDIN PROFILE:
{linkedin_text}

Check for inconsistencies in:
1. Job titles and companies
2. Employment dates and durations
3. Skills listed
4. Education details
5. Overall story consistency

Return JSON:
{{
  "linkedin_match_score": 85.0,
  "linkedin_flag": "green",
  "inconsistencies": [
    "Resume lists 'Senior Engineer' at XYZ Corp but LinkedIn shows 'Engineer'"
  ],
  "linkedin_summary": "2-3 sentence summary of profile consistency and any red flags"
}}

linkedin_flag must be "green" if score >= 70, otherwise "red".
"""
