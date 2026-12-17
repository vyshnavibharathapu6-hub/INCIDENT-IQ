"""Hindsight memory inspection and reflection routes."""

from fastapi import APIRouter, Query

from app.services.hindsight_service import HindsightService

router = APIRouter(prefix="/api/memory", tags=["Memory"])
hindsight = HindsightService()


@router.get("/status")
async def memory_status() -> dict[str, object]:
    """Check Hindsight connectivity and bank configuration."""
    connected = await hindsight.health_check()
    return {
        "connected": connected,
        "bank_id": hindsight.bank_id,
        "api_url": hindsight.base_url,
    }


@router.get("/recall")
async def recall_memories(
    q: str = Query(..., min_length=2, description="Search query for Hindsight recall"),
    limit: int = Query(5, ge=1, le=20),
) -> dict[str, object]:
    """Query Hindsight for relevant past incident memories."""
    memories = await hindsight.recall(query=q, limit=limit)
    return {"query": q, "memories": [m.model_dump() for m in memories]}


@router.get("/insights")
async def memory_insights() -> dict[str, object]:
    """Use Hindsight reflect to summarize recurring incident patterns."""
    connected = await hindsight.health_check()
    if not connected:
        return {
            "connected": False,
            "insights": None,
            "message": "Hindsight server is not reachable. Start Hindsight or configure HINDSIGHT_API_URL.",
        }

    insights = await hindsight.reflect(
        "Summarize the most frequent recurring incident types, common root causes, and verified resolutions."
    )
    return {
        "connected": True,
        "insights": insights or "No synthesized insights available yet. Submit and resolve incidents to build memory.",
    }
