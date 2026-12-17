# Hackathon Demo & Submission Guide

## 4-Step Live Demo Script (Memory Demonstration)

1. **Interaction 1 (No Memory Yet):**
   - Go to **Submit Incident** and click **Demo 1: API Gateway 504 Timeout**.
   - Click **Analyze Incident**.
   - Point out that **Hindsight Recalled Memories (0)** is empty, and the incident is now retained in Hindsight.
2. **Interaction 2 (Feedback & Learning):**
   - On the **AI Analysis** page, enter resolution notes: `"Increased upstream_read_timeout to 60s and scaled payment-service."`
   - Click **Helpful & Issue Resolved**. This retains the verified fix in Hindsight.
3. **Interaction 3 (Memory Recall in Action):**
   - Go to **Submit Incident** and click **Demo 2: Similar API Timeout (Tests Hindsight Recall)**.
   - Click **Analyze Incident**.
   - Show that **Hindsight Recalled Memories** now surfaces Interaction 1 and its verified resolution, and the AI incorporates it into **How Hindsight Helped**.
4. **Interaction 4 (Memory Insights):**
   - Open **Memory Insights** to show Hindsight `reflect` and test a direct `recall` query (`504 timeout payment-service`).

---

## Live Demonstration & Video Checklist
- [ ] Backend running on `http://localhost:8000` (`/api/health` shows Groq Ready & Hindsight Connected)
- [ ] Frontend running on `http://localhost:5173`
- [ ] Band AI desktop running as required by the hackathon
- [ ] `.env` configured with valid `GROQ_API_KEY` (never committed to Git)
- [ ] Clear narration of **before memory** vs **after memory**

## Article & Social Media Outline
- **Title:** *Building IncidentIQ: An AI Incident Response Agent That Learns with Hindsight*
- **Hook:** Why stateless chatbots repeat the same debugging steps—and how persistent memory solves it.
- **Architecture:** React + FastAPI + SQLite + Groq + Hindsight (`recall`, `retain`, `reflect`).
- **Demo Highlight:** Showing how a 504 timeout resolution from Incident #1 automatically improves Incident #2.
