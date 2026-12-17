"""Orchestrates incident submission, Hindsight recall/retain, Groq analysis, and SQLite storage."""

import json
from datetime import datetime, timezone
from typing import Optional

from app.database import get_connection
from app.models import (
    AIAnalysisResult,
    FeedbackCreate,
    IncidentCreate,
    IncidentResponse,
    RecalledMemory,
)
from app.services.groq_service import GroqService
from app.services.hindsight_service import HindsightService


class AnalysisService:
    """Coordinates the end-to-end incident response workflow."""

    def __init__(self) -> None:
        self.hindsight = HindsightService()
        self.groq = GroqService()

    async def submit_and_analyze(self, payload: IncidentCreate) -> IncidentResponse:
        """Recall past memories, analyze with Groq, retain in Hindsight, and save to SQLite."""
        query = f"{payload.category} {payload.title} {payload.error_message[:500]}"
        recalled = await self.hindsight.recall(query=query, limit=5)

        analysis = self.groq.analyze_incident(payload, recalled)

        created_at = datetime.now(timezone.utc).isoformat()
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO incidents (
                    title, error_message, category, severity, description,
                    ai_analysis, recalled_memories, status, feedback, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Open', NULL, ?)
                """,
                (
                    payload.title,
                    payload.error_message,
                    payload.category,
                    payload.severity,
                    payload.description,
                    analysis.model_dump_json(),
                    json.dumps([m.model_dump() for m in recalled]),
                    created_at,
                ),
            )
            conn.commit()
            incident_id = cursor.lastrowid

        # Store incident in Hindsight persistent memory
        memory_text = (
            f"Incident #{incident_id} [{payload.severity} | {payload.category}]: {payload.title}. "
            f"Error: {payload.error_message[:300]}. "
            f"Classification: {analysis.classification}. "
            f"Likely causes: {', '.join(analysis.likely_causes[:3])}. "
            f"Suggested steps: {', '.join(analysis.troubleshooting_steps[:3])}."
        )
        await self.hindsight.retain(
            content=memory_text,
            metadata={"incident_id": incident_id, "category": payload.category, "severity": payload.severity},
        )

        return self.get_incident(incident_id)  # type: ignore[return-value]

    def get_incident(self, incident_id: int) -> Optional[IncidentResponse]:
        """Fetch a single incident by ID."""
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
        if not row:
            return None
        return self._row_to_response(row)

    def list_incidents(
        self,
        limit: int = 50,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        q: Optional[str] = None,
    ) -> list[IncidentResponse]:
        """List incidents ordered by newest first, with optional filters."""
        clauses: list[str] = []
        params: list[object] = []
        if category:
            clauses.append("category = ?")
            params.append(category)
        if severity:
            clauses.append("severity = ?")
            params.append(severity)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if q:
            clauses.append("(title LIKE ? OR description LIKE ? OR error_message LIKE ?)")
            like = f"%{q}%"
            params.extend([like, like, like])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with get_connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM incidents {where_sql} ORDER BY id DESC LIMIT ?",
                tuple(params),
            ).fetchall()
        return [self._row_to_response(r) for r in rows]

    async def submit_feedback(
        self, incident_id: int, payload: FeedbackCreate
    ) -> Optional[IncidentResponse]:
        """Update incident feedback/status in SQLite and retain resolution in Hindsight."""
        existing = self.get_incident(incident_id)
        if not existing:
            return None

        new_status = payload.status or existing.status
        new_feedback = payload.feedback or existing.feedback

        with get_connection() as conn:
            conn.execute(
                "UPDATE incidents SET status = ?, feedback = ? WHERE id = ?",
                (new_status, new_feedback, incident_id),
            )
            conn.commit()

        # Retain feedback/resolution outcome in Hindsight so the agent learns
        feedback_text = (
            f"Feedback for Incident #{incident_id} ({existing.title}, {existing.category}): "
            f"Status={new_status}, Feedback={new_feedback or 'None'}."
        )
        if payload.resolution_notes:
            feedback_text += f" Resolution notes: {payload.resolution_notes}"

        await self.hindsight.retain(
            content=feedback_text,
            metadata={"incident_id": incident_id, "status": new_status, "type": "feedback"},
        )

        return self.get_incident(incident_id)

    @staticmethod
    def _row_to_response(row: object) -> IncidentResponse:
        ai_raw = row["ai_analysis"]  # type: ignore[index]
        mem_raw = row["recalled_memories"]  # type: ignore[index]

        ai_analysis = AIAnalysisResult(**json.loads(ai_raw)) if ai_raw else None
        recalled = [RecalledMemory(**m) for m in json.loads(mem_raw)] if mem_raw else []

        return IncidentResponse(
            id=row["id"],  # type: ignore[index]
            title=row["title"],  # type: ignore[index]
            error_message=row["error_message"],  # type: ignore[index]
            category=row["category"],  # type: ignore[index]
            severity=row["severity"],  # type: ignore[index]
            description=row["description"],  # type: ignore[index]
            ai_analysis=ai_analysis,
            recalled_memories=recalled,
            status=row["status"],  # type: ignore[index]
            feedback=row["feedback"],  # type: ignore[index]
            created_at=row["created_at"],  # type: ignore[index]
        )
