# ⚡ ATS — AI-Powered Applicant Tracking System (Local Setup — No Docker)

This guide walks you through running the entire project on your local machine **without Docker**.

---

## 📦 What You Need to Install

| Software | Version | Download |
|---|---|---|
| **Python** | 3.11+ | https://www.python.org/downloads/ |
| **Node.js** | 18+ | https://nodejs.org/ |
| **PostgreSQL** | 15 or 16 | https://www.postgresql.org/download/ |
| **Redis** | 7+ | See instructions below |

---

## 🏗️ Project Structure

```
ats-system/
├── .env                    ← Edit this with your credentials
├── backend/                ← Python FastAPI server + LangGraph agents + ChromaDB
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/            ← DB migration scripts
│   └── app/
├── frontend/               ← React + Vite web UI
│   ├── package.json
│   └── src/
└── scripts/
    ├── init_db.sql          ← Run once to set up DB extensions + seed admin
    └── create_admin.py      ← Create new admin accounts
```

---

## STEP 1 — Install Python 3.11+

### Windows:
1. Go to https://www.python.org/downloads/
2. Download Python 3.11 or 3.12
3. Run installer — **tick "Add Python to PATH"** before clicking Install
4. Verify: open Command Prompt and run:
   ```
   python --version
   ```

### Mac:
```bash
brew install python@3.11
python3 --version
```

### Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip -y
python3.11 --version
```

---

## STEP 2 — Install Node.js 18+

### Windows & Mac:
1. Go to https://nodejs.org/
2. Download the **LTS** version (18 or 20)
3. Run installer with all defaults
4. Verify:
   ```
   node --version
   npm --version
   ```

### Linux:
```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install nodejs -y
node --version
```

---

## STEP 3 — Set Up PostgreSQL

You mentioned you already have PostgreSQL installed. Follow these steps to create the database and user.

### Open the PostgreSQL shell:

**Windows:** Open "SQL Shell (psql)" from Start Menu
**Mac/Linux:**
```bash
sudo -u postgres psql
```

### Run these commands in the psql shell:

```sql
-- Create the database user
CREATE USER ats_user WITH PASSWORD 'ats_password';

-- Create the database
CREATE DATABASE ats_db OWNER ats_user;

-- Grant all privileges
GRANT ALL PRIVILEGES ON DATABASE ats_db TO ats_user;

-- Connect to the new database
\c ats_db

-- Install uuid extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Exit
\q
```

---

## STEP 4 — Install Redis

Redis is used as the task queue (Celery broker).

### Windows:
Redis doesn't have an official Windows build. Use one of these options:

**Option A — WSL (Recommended):**
1. Open PowerShell as Administrator, run: `wsl --install`
2. Restart, open Ubuntu terminal, then:
   ```bash
   sudo apt update && sudo apt install redis-server -y
   sudo service redis-server start
   ```

**Option B — Memurai (Redis-compatible for Windows):**
Download from https://www.memurai.com/ — free developer version available.

### Mac:
```bash
brew install redis
brew services start redis
```

### Linux:
```bash
sudo apt install redis-server -y
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

### Verify Redis is running:
```bash
redis-cli ping
# Should return: PONG
```

---

## STEP 5 — Get a Free Groq API Key

1. Go to https://console.groq.com
2. Sign up (free, no credit card needed)
3. Click **API Keys** → **Create API Key**
4. Copy the key (starts with `gsk_...`)

---

## STEP 6 — Configure the `.env` File

Open the `.env` file in the root `ats-system/` folder with any text editor.

Make these changes:

```env
# Change GROQ_API_KEY to your actual key:
GROQ_API_KEY=gsk_your_actual_key_here

# Change SECRET_KEY to any random string (32+ characters):
SECRET_KEY=myrandomsecretkey1234567890abcdefgh

# These are already set correctly for local use:
POSTGRES_HOST=localhost
DATABASE_URL=postgresql+asyncpg://ats_user:ats_password@localhost:5432/ats_db
DATABASE_URL_SYNC=postgresql://ats_user:ats_password@localhost:5432/ats_db
REDIS_URL=redis://localhost:6379/0

```

> If you used a different PostgreSQL password in Step 3, update `ats_password` in the `DATABASE_URL` lines accordingly.

---

## STEP 7 — Set Up the Python Backend

Open a terminal and navigate into the `backend/` folder:

```bash
cd path/to/ats-system/backend
```

### Create a virtual environment:

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac/Linux:**
```bash
python3.11 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal prompt.

### Install Python dependencies:
```bash
pip install -r requirements.txt
```

> This installs ~30 packages including FastAPI, SQLAlchemy, Celery, LangChain, sentence-transformers, etc. It may take 3–5 minutes.

### Create the uploads folder:
```bash
mkdir -p uploads
```

---

## STEP 8 — Run Database Migrations

Still inside `backend/` with the virtual environment active:

```bash
alembic upgrade head
```

This creates all the database tables (`recruiters`, `candidates`, `scoring_jobs`) and applies the fields used by the multi‑agent pipeline (session, rank, evaluation, LinkedIn flags, etc.).

Expected output:
```
INFO  [alembic.runtime.migration] Running upgrade  -> 001_initial, Initial schema
```

### Seed the default admin account:

Run this SQL to create the default admin (password: `Admin@123`):

**Windows (in psql shell):**
```sql
\c ats_db
INSERT INTO recruiters (id, user_name, email, hashed_password, is_active, is_admin)
VALUES (
  uuid_generate_v4(),
  'Admin',
  'admin@ats.com',
  '$argon2id$v=19$m=65540,t=3,p=4$bXk0YzQ2OTI0YjEyODYxZQ$TRFOxyXmDVlXYuTDm8d4kA',
  true,
  true
) ON CONFLICT (email) DO NOTHING;
```

**Mac/Linux:**
```bash
psql -U ats_user -d ats_db -f ../scripts/init_db.sql
```

---

## STEP 9 — Set Up the Frontend

Open a **new terminal** (keep the backend terminal open), navigate to `frontend/`:

```bash
cd path/to/ats-system/frontend
npm install
```

This installs React, Vite, TailwindCSS, and all other JS packages (~300 MB in `node_modules/`).

---

## STEP 10 — Start All Services

You need **4 terminal windows** running simultaneously:

### Terminal 1 — Make sure Redis is running
```bash
# Mac:
brew services start redis

# Linux:
sudo service redis-server start

# Windows (WSL):
sudo service redis-server start

# Verify:
redis-cli ping   # should print PONG
```

### Terminal 2 — Start the FastAPI Backend
```bash
cd path/to/ats-system/backend
source venv/bin/activate      # Mac/Linux
# OR: venv\Scripts\activate   # Windows

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

You should see:
```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Terminal 3 — Start the Celery Worker
```bash
cd path/to/ats-system/backend
source venv/bin/activate      # Mac/Linux
# OR: venv\Scripts\activate   # Windows

celery -A app.core.celery_app worker --loglevel=info --pool=solo

```

### Terminal 4 — Start the React Frontend
```bash
cd path/to/ats-system/frontend
npm run dev
```

You should see:
```
  VITE v5.x.x  ready in Xms
  ➜  Local:   http://localhost:5173/
```

---

## STEP 12 — Verify Everything Works

Open your browser and check:

| Service | URL | Expected |
|---|---|---|
| **Frontend** | http://localhost:5173 | Login page |
| **API Docs** | http://localhost:8000/docs | Swagger UI |
| **Health Check** | http://localhost:8000/api/v1/health | `{"status":"ok"}` |
| **Chroma DB (on disk)** | `backend/chroma_db/` | Persistent vector store for skills/experience |

### Log in:
- Email: `admin@ats.com`
- Password: `Admin@123`

---

## 🔧 Common Errors and Fixes

### ❌ `ModuleNotFoundError` when starting backend
**Fix:** Make sure your virtual environment is activated:
```bash
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate      # Windows
```

### ❌ `could not connect to server` (PostgreSQL error)
**Cause:** PostgreSQL is not running or wrong credentials.
**Fix:**
```bash
# Mac:
brew services start postgresql

# Linux:
sudo systemctl start postgresql

# Windows: Open Services → find PostgreSQL → Start
```
Also double-check that `.env` has `POSTGRES_HOST=localhost` (not `postgres`).

### ❌ `Error 111 connecting to localhost:6379` (Redis error)
**Cause:** Redis is not running.
**Fix:** Start Redis (see Terminal 1 instructions above).

### ❌ Vector search / similarity issues
**Cause:** ChromaDB directory is missing or the backend process cannot write to it.
**Fix:** Make sure the backend can create and write to the `backend/chroma_db/` directory. It will be created automatically when you first run the pipeline.

### ❌ Frontend shows API errors / CORS errors
**Fix:** Make sure the backend is running on port 8000, and that `.env` has:
```
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
```

### ❌ Alembic migration fails: `column already exists`
**Cause:** Tables were partially created already.
**Fix:** Drop and recreate:
```sql
-- In psql:
\c ats_db
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;
GRANT ALL ON SCHEMA public TO ats_user;
```
Then re-run `alembic upgrade head`.

### ❌ `pip install` fails on `sentence-transformers`
**Fix:** Make sure you have Python 3.11+ and upgrade pip first:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### ❌ `celery` command not found
**Fix:** Make sure virtual environment is active and install succeeded:
```bash
pip install celery==5.4.0
```

---

## 📋 Quick-Start Cheatsheet (After First Setup)

Every time you want to run the project, open 4 terminals:

```bash
# Terminal 1 — Redis (Mac)
brew services start redis

# Terminal 2 — Backend
cd ats-system/backend && source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 3 — Celery Worker
cd ats-system/backend && source venv/bin/activate
celery -A app.core.celery_app worker --loglevel=info --concurrency=2

# Terminal 4 — Frontend
cd ats-system/frontend
npm run dev
```

Then open http://localhost:5173

---

## 🌐 All URLs

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| API (Swagger docs) | http://localhost:8000/docs |
| API (Redoc) | http://localhost:8000/redoc |
| Health check | http://localhost:8000/api/v1/health |
| Chroma DB path (on disk) | backend/chroma_db/ |

---

## 🧠 Multi‑Agent ATS Architecture (Backend Overview)

The backend is a **LangGraph + ChromaDB multi‑agent pipeline** that runs per scoring job (session):

- **Upload (`POST /api/v1/uploads/`)**
  - Saves JD + resumes + LinkedIn PDFs
  - Creates a `scoring_jobs` row (this ID is the **session_id**)
  - Creates one `candidates` row per resume and sets `Candidate.session_id = scoring_job.id`
  - Enqueues a Celery task `run_scoring_pipeline`

- **Celery task → LangGraph session pipeline**
  - Calls `run_session_pipeline_sync(session_id=job_id, ...)` which runs 4 logical stages:
    1. **JD parse node**
       - Reads the JD PDF
       - Extracts JD skills and experience using Groq (LLM)
       - Stores JD skills as vectors in Chroma (`doc_type="jd"`, `section="skill"`)
       - Writes a small `jd_skills` list into the LangGraph state
    2. **Fan‑out node (parse + embed per candidate)**
       - For each candidate:
         - `ParseEmbedAgent` parses resume + LinkedIn PDFs
         - Extracts skills, experience, and projects
         - Writes semantic vectors to Chroma (`doc_type="resume"|"linkedin"`, `section="skill"|"experience"|"project"`)
         - Stores structured JSON and basic info directly in the `candidates` table
    3. **Per‑candidate node (parallel scoring + checks)**
       - For each candidate:
         - `ATSScoreAgent`:
           - For each JD skill, queries Chroma for that candidate’s resume skill vectors
           - Uses cosine **distance** ≤ 0.25 to decide if the skill matches
           - Writes `ats_score`, `skills_matched`, `skills_missing` (and `skills_not_matched` for UI compatibility)
         - `LinkedInAgent`:
           - Compares resume‑skills vs LinkedIn‑skills vectors
           - Computes `linkedin_score`, flags `linkedin_flag` as green/red/missing, and stores `mismatches`
         - `ProfileBuilderAgent`:
           - Pulls ATS + LinkedIn fields + top experience chunks from Chroma
           - Calls Groq to generate `summary`, `pros`, `cons` and stores them in the candidate row
         - `EvaluatorAgent`:
           - Re‑checks score integrity and hallucination risk by querying Chroma again
           - Verifies LinkedIn flag accuracy and simple summary coherence
           - Writes `eval_log` and `eval_status` (`approved` or `rejected`)
    4. **Rank node**
       - `RankAgent` selects all candidates with `eval_status="approved"` in the session
       - Sorts them by `ats_score` and writes `rank` 1..N

- **Where data lives**
  - **ChromaDB** (`backend/chroma_db/`):
    - All semantic vectors: JD skills, resume skills, experience snippets, LinkedIn skills
    - Filtered by `{session_id, candidate_id, doc_type, section}` so each agent can re‑query what it needs
  - **PostgreSQL**:
    - Final structured outputs: `ats_score`, `rank`, `skills_matched`, `skills_missing`, `linkedin_score`, `linkedin_flag`, `mismatches`, `summary/main_summary`, `pros`, `cons`, `eval_log`, `eval_status`, etc.

The frontend continues to use the same candidate/job APIs, but those rows are now powered by a retrieval‑first, multi‑agent backend instead of a single, state‑heavy pipeline.

---

## 👤 Default Login

| Field | Value |
|---|---|
| Email | admin@ats.com |
| Password | Admin@123 |

