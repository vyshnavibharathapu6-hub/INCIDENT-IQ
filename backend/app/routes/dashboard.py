"""Dashboard statistics and overview routes."""

from fastapi import APIRouter

from app.database import get_connection
from app.models import DashboardStats
from app.services.analysis_service import AnalysisService

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])
analysis_service = AnalysisService()


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats() -> DashboardStats:
    """Return aggregated incident counts, severity distribution, and recent history."""
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
        open_count = conn.execute(
            "SELECT COUNT(*) FROM incidents WHERE status = 'Open'"
        ).fetchone()[0]
        resolved_count = conn.execute(
            "SELECT COUNT(*) FROM incidents WHERE status = 'Resolved'"
        ).fetchone()[0]
        memory_assisted = conn.execute(
            "SELECT COUNT(*) FROM incidents WHERE recalled_memories IS NOT NULL AND recalled_memories != '[]'"
        ).fetchone()[0]

        sev_rows = conn.execute(
            "SELECT severity, COUNT(*) as cnt FROM incidents GROUP BY severity"
        ).fetchall()
        severity_dist = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
        for row in sev_rows:
            severity_dist[row["severity"]] = row["cnt"]

        cat_rows = conn.execute(
            "SELECT category, COUNT(*) as cnt FROM incidents GROUP BY category ORDER BY cnt DESC LIMIT 5"
        ).fetchall()
        frequent_categories = [
            {"category": row["category"], "count": row["cnt"]} for row in cat_rows
        ]

    recent = analysis_service.list_incidents(limit=5)
    resolution_rate = round((resolved_count / total) * 100) if total > 0 else 0
    return DashboardStats(
        total_incidents=total,
        open_incidents=open_count,
        resolved_incidents=resolved_count,
        memory_assisted_count=memory_assisted,
        resolution_rate=resolution_rate,
        severity_distribution=severity_dist,
        frequent_categories=frequent_categories,
        recent_incidents=recent,
    )
