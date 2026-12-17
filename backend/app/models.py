"""Pydantic schemas for request validation and API responses."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


SeverityLevel = Literal["Low", "Medium", "High", "Critical"]
IncidentStatus = Literal["Open", "Resolved", "Unresolved"]
FeedbackType = Literal["Helpful", "Not Helpful"]


class IncidentCreate(BaseModel):
    """Payload for submitting a new incident."""

    title: str = Field(..., min_length=3, max_length=200)
    error_message: str = Field(..., min_length=3, max_length=10000)
    category: str = Field(..., min_length=2, max_length=50)
    severity: SeverityLevel
    description: str = Field(..., min_length=5, max_length=5000)


class FeedbackCreate(BaseModel):
    """Payload for submitting user feedback on an incident."""

    feedback: Optional[FeedbackType] = None
    status: Optional[IncidentStatus] = None
    resolution_notes: Optional[str] = Field(default=None, max_length=2000)


class RecalledMemory(BaseModel):
    """A single memory item recalled from Hindsight."""

    text: str
    score: Optional[float] = None
    source: str = "hindsight"


class AIAnalysisResult(BaseModel):
    """Structured AI analysis returned by Groq."""

    classification: str
    likely_causes: list[str]
    confirmed_causes: list[str]
    troubleshooting_steps: list[str]
    reasoning: str
    memory_used: bool = False
    memory_summary: str = ""


class IncidentResponse(BaseModel):
    """Full incident record returned to the frontend."""

    id: int
    title: str
    error_message: str
    category: str
    severity: str
    description: str
    ai_analysis: Optional[AIAnalysisResult] = None
    recalled_memories: list[RecalledMemory] = []
    status: str
    feedback: Optional[str] = None
    created_at: str


class DashboardStats(BaseModel):
    """Aggregated metrics for the dashboard."""

    total_incidents: int
    open_incidents: int
    resolved_incidents: int
    memory_assisted_count: int = 0
    resolution_rate: int = 0
    severity_distribution: dict[str, int]
    frequent_categories: list[dict[str, object]]
    recent_incidents: list[IncidentResponse]
