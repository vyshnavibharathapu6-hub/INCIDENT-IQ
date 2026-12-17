"""Hindsight persistent memory service (retain, recall, reflect)."""

import logging
from typing import Any, Optional
import httpx

from app.config import get_settings
from app.models import RecalledMemory

logger = logging.getLogger(__name__)


class HindsightService:
    """Wrapper around Hindsight REST API for persistent incident memory."""

    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.hindsight_api_url.rstrip("/")
        self.api_key = settings.hindsight_api_key.strip()
        self.bank_id = settings.hindsight_bank_id.strip() or "incidentiq-memory"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _endpoint(self, action: str) -> str:
        return f"{self.base_url}/v1/default/banks/{self.bank_id}/{action}"

    async def retain(self, content: str, metadata: Optional[dict[str, Any]] = None) -> bool:
        """Store an incident or resolution memory in Hindsight."""
        payload: dict[str, Any] = {"items": [{"content": content}]}
        if metadata:
            payload["items"][0]["metadata"] = metadata

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    self._endpoint("retain"),
                    json=payload,
                    headers=self._headers(),
                )
                resp.raise_for_status()
                return True
        except Exception as exc:
            logger.warning("Hindsight retain failed: %s", exc)
            return False

    async def recall(self, query: str, limit: int = 5) -> list[RecalledMemory]:
        """Recall similar past incidents and resolutions from Hindsight."""
        payload = {"query": query, "max_tokens": 1500}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    self._endpoint("recall"),
                    json=payload,
                    headers=self._headers(),
                )
                resp.raise_for_status()
                data = resp.json()

            results = data.get("results", [])
            memories: list[RecalledMemory] = []
            for item in results[:limit]:
                text = item.get("text") or item.get("content") or str(item)
                score = item.get("score")
                memories.append(RecalledMemory(text=text, score=score, source="hindsight"))
            return memories
        except Exception as exc:
            logger.warning("Hindsight recall failed: %s", exc)
            return []

    async def reflect(self, query: str) -> Optional[str]:
        """Synthesize patterns and insights across stored memories."""
        payload = {"query": query}
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    self._endpoint("reflect"),
                    json=payload,
                    headers=self._headers(),
                )
                resp.raise_for_status()
                data = resp.json()
            return data.get("text") or data.get("answer") or str(data)
        except Exception as exc:
            logger.warning("Hindsight reflect failed: %s", exc)
            return None

    async def health_check(self) -> bool:
        """Check if Hindsight server is reachable."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/health", headers=self._headers())
                return resp.status_code < 500
        except Exception:
            return False
