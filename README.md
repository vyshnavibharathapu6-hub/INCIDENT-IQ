# IncidentIQ — AI-Powered Incident Response Agent

IncidentIQ is an AI-powered incident response assistant for software development and DevOps teams. It analyzes errors and logs using **Groq**, stores structured incident state in **SQLite**, and uses **Hindsight** as its persistent memory system so the agent learns from past incidents and verified resolutions.

---

## Architecture

```text
[React.js Dashboard (Vite)]
           |  REST API (JSON)
           v
[FastAPI Backend]
   |---> [SQLite]     (Structured incident records, status, feedback)
   |---> [Hindsight]  (Persistent memory: recall, retain, reflect)
   |---> [Groq LLM]   (Incident analysis & troubleshooting)
```

---

## Setup Instructions

### 1. Backend Setup
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
```
Edit `backend/.env` and add your `GROQ_API_KEY` and `HINDSIGHT_API_URL` (either Hindsight Cloud or local Hindsight server on `http://localhost:8888`).

Run the backend:
```bash
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 3. Run Backend Tests
```bash
cd backend
pytest
```

---

## Project Structure
- `backend/app/main.py` — FastAPI entry point & health check
- `backend/app/database.py` — SQLite schema & connection helper
- `backend/app/services/hindsight_service.py` — Hindsight `retain`, `recall`, `reflect` client
- `backend/app/services/groq_service.py` — Groq LLM structured incident analysis
- `backend/app/services/analysis_service.py` — End-to-end orchestration
- `backend/app/routes/` — `incidents.py`, `dashboard.py`, `memory.py`
- `frontend/src/App.jsx` — Dashboard, Submit Incident, AI Analysis, History, Memory Insights
