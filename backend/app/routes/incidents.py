"""Incident submission, listing, detail, and feedback routes."""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import PlainTextResponse

from app.models import FeedbackCreate, IncidentCreate, IncidentResponse
from app.services.analysis_service import AnalysisService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/incidents", tags=["Incidents"])
service = AnalysisService()


@router.post("", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(payload: IncidentCreate) -> IncidentResponse:
    """Submit a new incident, recall Hindsight memory, analyze with Groq, and store."""
    try:
        return await service.submit_and_analyze(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error analyzing incident")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI analysis failed: {exc}",
        ) from exc


@router.get("", response_model=list[IncidentResponse])
def list_incidents(
    limit: int = 50,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status_filter: Optional[str] = None,
    q: Optional[str] = None,
) -> list[IncidentResponse]:
    """List recent incidents with optional category, severity, status, and search filters."""
    return service.list_incidents(
        limit=limit, category=category, severity=severity, status=status_filter, q=q
    )


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(incident_id: int) -> IncidentResponse:
    """Get a single incident by ID."""
    incident = service.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
    return incident


@router.post("/{incident_id}/feedback", response_model=IncidentResponse)
async def submit_feedback(incident_id: int, payload: FeedbackCreate) -> IncidentResponse:
    """Submit feedback/resolution status for an incident and retain in Hindsight."""
    updated = await service.submit_feedback(incident_id, payload)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
    return updated


@router.get("/{incident_id}/export", response_class=PlainTextResponse)
def export_incident_report(incident_id: int) -> str:
    """Export a clean Markdown post-mortem report for an incident."""
    inc = service.get_incident(incident_id)
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")

    ai = inc.ai_analysis
    causes = "\n".join(f"- {c}" for c in (ai.likely_causes if ai else [])) or "- None listed"
    steps = "\n".join(f"1. {s}" for s in (ai.troubleshooting_steps if ai else [])) or "1. None listed"
    memories = "\n".join(f"- {m.text}" for m in inc.recalled_memories) or "- None recalled"

    return (
        f"# IncidentIQ Post-Mortem Report — #{inc.id}: {inc.title}\n\n"
        f"- **Category:** {inc.category}\n"
        f"- **Severity:** {inc.severity}\n"
        f"- **Status:** {inc.status}\n"
        f"- **Feedback:** {inc.feedback or 'Pending'}\n"
        f"- **Created:** {inc.created_at}\n\n"
        f"## Description\n{inc.description}\n\n"
        f"## Classification\n{ai.classification if ai else 'N/A'}\n\n"
        f"## Likely Causes (Unconfirmed)\n{causes}\n\n"
        f"## Troubleshooting Steps\n{steps}\n\n"
        f"## Hindsight Recalled Memories\n{memories}\n"
    )
