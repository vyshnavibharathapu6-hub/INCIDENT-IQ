"""Automated tests for IncidentIQ backend API."""

from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app
from app.models import AIAnalysisResult, RecalledMemory

init_db()
client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "groq_configured" in data
    assert "hindsight_connected" in data


def test_invalid_incident_rejected():
    resp = client.post(
        "/api/incidents",
        json={"title": "ab", "error_message": "x", "category": "API", "severity": "Invalid", "description": "no"},
    )
    assert resp.status_code == 422


def test_dashboard_stats():
    resp = client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_incidents" in data
    assert "severity_distribution" in data


def test_submit_incident_and_feedback_flow():
    mock_recalled = [RecalledMemory(text="Past 504 timeout fixed by increasing upstream timeout", score=0.92)]
    mock_analysis = AIAnalysisResult(
        classification="API Gateway Timeout",
        likely_causes=["Downstream payment-service latency"],
        confirmed_causes=[],
        troubleshooting_steps=["Check payment-service CPU and response times"],
        reasoning="Upstream timed out waiting for response headers.",
        memory_used=True,
        memory_summary="Recalled similar 504 timeout resolution.",
    )

    with (
        patch("app.services.analysis_service.HindsightService.recall", new=AsyncMock(return_value=mock_recalled)),
        patch("app.services.analysis_service.HindsightService.retain", new=AsyncMock(return_value=True)),
        patch("app.services.analysis_service.GroqService.analyze_incident", return_value=mock_analysis),
    ):
        resp = client.post(
            "/api/incidents",
            json={
                "title": "Payment API 504 Timeout",
                "error_message": "upstream timed out (110: Connection timed out)",
                "category": "API",
                "severity": "High",
                "description": "Checkout requests timing out under load.",
            },
        )
        assert resp.status_code == 201
        created = resp.json()
        assert created["status"] == "Open"
        assert len(created["recalled_memories"]) == 1
        assert created["ai_analysis"]["memory_used"] is True

        fb_resp = client.post(
            f"/api/incidents/{created['id']}/feedback",
            json={"feedback": "Helpful", "status": "Resolved", "resolution_notes": "Increased timeout to 60s"},
        )
        assert fb_resp.status_code == 200
        updated = fb_resp.json()
        assert updated["status"] == "Resolved"
        assert updated["feedback"] == "Helpful"
