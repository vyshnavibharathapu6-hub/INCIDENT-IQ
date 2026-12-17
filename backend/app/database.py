"""SQLite database connection and schema initialization."""

import sqlite3
from contextlib import contextmanager
from typing import Generator

from app.config import get_settings


def get_db_path() -> str:
    return get_settings().database_path


def init_db() -> None:
    """Create the incidents table if it does not already exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                error_message TEXT NOT NULL,
                category TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                ai_analysis TEXT,
                recalled_memories TEXT,
                status TEXT NOT NULL DEFAULT 'Open',
                feedback TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
        _seed_demo_data(conn)


def _seed_demo_data(conn: sqlite3.Connection) -> None:
    """Seed realistic sample incidents if the database is empty."""
    count = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
    if count > 0:
        return

    import json
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()
    samples = [
        (
            "Payment API 504 Gateway Timeout",
            "upstream timed out (110: Connection timed out) while reading response header from upstream http://payment-service:8080/v1/charge",
            "API",
            "High",
            "Checkout requests timed out after 30s during peak traffic.",
            json.dumps({
                "classification": "API Gateway Timeout",
                "likely_causes": ["Downstream payment-service thread pool saturation", "Nginx upstream_read_timeout too low (30s)"],
                "confirmed_causes": ["Nginx upstream_read_timeout set to 30s"],
                "troubleshooting_steps": ["Increase upstream_read_timeout to 60s", "Scale payment-service replicas from 2 to 4"],
                "reasoning": "Gateway waited 30s for payment-service response headers under peak load.",
                "memory_used": False,
                "memory_summary": "",
            }),
            json.dumps([]),
            "Resolved",
            "Helpful",
            now,
        ),
        (
            "Redis Cache Eviction Spike",
            "OOM command not allowed when used memory > 'maxmemory' (redis-cluster-01)",
            "Server",
            "Medium",
            "Session cache hit rate dropped from 98% to 61% causing slower page loads.",
            json.dumps({
                "classification": "In-Memory Cache Exhaustion",
                "likely_causes": ["Missing TTL on session keys", "maxmemory limit too small for traffic"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Set 24h TTL on session:* keys", "Switch eviction policy to allkeys-lru"],
                "reasoning": "Redis reached maxmemory and began rejecting writes.",
                "memory_used": True,
                "memory_summary": "Recalled previous cache TTL misconfiguration pattern.",
            }),
            json.dumps([{"text": "Previous Redis OOM resolved by setting 24h TTL on session keys", "score": 0.89, "source": "hindsight"}]),
            "Resolved",
            "Helpful",
            now,
        ),
        (
            "Auth Service DB Connection Pool Exhausted",
            "sqlalchemy.exc.TimeoutError: QueuePool limit of size 10 overflow 20 reached, connection timed out",
            "Database",
            "Critical",
            "Users unable to log in; auth-service cannot acquire PostgreSQL connections.",
            json.dumps({
                "classification": "Database Connection Pool Exhaustion",
                "likely_causes": ["Unclosed DB sessions in login handler", "Long-running queries holding connections"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Check pg_stat_activity for idle-in-transaction queries", "Ensure async session context managers close properly"],
                "reasoning": "All 30 pooled connections are occupied longer than the 30s wait timeout.",
                "memory_used": False,
                "memory_summary": "",
            }),
            json.dumps([]),
            "Open",
            None,
            now,
        ),
        (
            "JWT Token Signature Verification Failed",
            "jose.exceptions.JWTError: Signature verification failed for /api/v1/profile",
            "Auth",
            "High",
            "Mobile clients receiving 401 Unauthorized after key rotation.",
            json.dumps({
                "classification": "Authentication Key Mismatch",
                "likely_causes": ["Stale JWKS cache on API gateway", "Mismatched signing secret across pods"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Flush JWKS cache on gateway", "Verify JWT_PUBLIC_KEY env var across all replicas"],
                "reasoning": "Tokens signed with the new key are rejected by pods holding the old public key.",
                "memory_used": True,
                "memory_summary": "Recalled previous JWKS cache staleness during key rotation.",
            }),
            json.dumps([{"text": "JWKS cache flush resolved 401 errors after key rotation", "score": 0.91, "source": "hindsight"}]),
            "Unresolved",
            "Not Helpful",
            now,
        ),
        (
            "React Dashboard Bundle ChunkLoadError",
            "ChunkLoadError: Loading chunk 42 failed. (error: https://app.example.com/assets/chunk-42.js)",
            "Frontend",
            "Low",
            "Users on older browser tabs hit a blank screen right after a new deployment.",
            json.dumps({
                "classification": "Stale Frontend Asset Cache",
                "likely_causes": ["Old index.html referencing removed hashed JS chunks"],
                "confirmed_causes": ["CDN serving cached index.html after deployment"],
                "troubleshooting_steps": ["Set Cache-Control: no-cache on index.html", "Add error boundary to prompt page reload"],
                "reasoning": "Browser requested an old chunk hash that was replaced in the latest Vite build.",
                "memory_used": False,
                "memory_summary": "",
            }),
            json.dumps([]),
            "Resolved",
            "Helpful",
            now,
        ),
        (
            "Order Service 504 Timeout on Payment",
            "HttpTimeoutException: Read timed out after 30000ms calling http://payment-service:8080/v1/charge",
            "API",
            "High",
            "Order confirmation failing with 504 when calling payment microservice.",
            json.dumps({
                "classification": "Downstream API Timeout",
                "likely_causes": ["payment-service replica saturation", "Low upstream read timeout"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Apply 60s upstream_read_timeout", "Scale payment-service replicas"],
                "reasoning": "Matches prior Payment API 504 timeout pattern.",
                "memory_used": True,
                "memory_summary": "Recalled Payment API 504 fix: increasing upstream_read_timeout to 60s.",
            }),
            json.dumps([{"text": "Payment API 504 Gateway Timeout fixed by increasing upstream_read_timeout to 60s", "score": 0.94, "source": "hindsight"}]),
            "Resolved",
            "Helpful",
            now,
        ),
        (
            "Kubernetes Pod OOMKilled in Worker",
            "Exit Code 137: Container worker-pdf killed due to memory limit (512Mi)",
            "Server",
            "Critical",
            "PDF export worker pods are restarting repeatedly under batch load.",
            json.dumps({
                "classification": "Container Out-Of-Memory (OOMKilled)",
                "likely_causes": ["Memory leak in PDF renderer", "Container memory limit too low for large exports"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Increase pod memory limit to 1Gi", "Stream PDF chunks instead of buffering in RAM"],
                "reasoning": "Linux kernel OOM killer terminated the container with exit code 137.",
                "memory_used": False,
                "memory_summary": "",
            }),
            json.dumps([]),
            "Open",
            None,
            now,
        ),
        (
            "PostgreSQL Deadlock on Inventory Update",
            "psycopg2.errors.DeadlockDetected: deadlock detected; Process 1421 waits for ShareLock on transaction 88412",
            "Database",
            "High",
            "Concurrent checkout requests failing with 500 Internal Server Error.",
            json.dumps({
                "classification": "Database Transaction Deadlock",
                "likely_causes": ["Inconsistent row lock ordering across transactions"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Sort product_id list before SELECT FOR UPDATE", "Add retry with exponential backoff"],
                "reasoning": "Two transactions acquired row locks in opposite order.",
                "memory_used": True,
                "memory_summary": "Recalled previous inventory lock-ordering fix.",
            }),
            json.dumps([{"text": "Inventory deadlock resolved by sorting product_id before locking", "score": 0.88, "source": "hindsight"}]),
            "Resolved",
            "Helpful",
            now,
        ),
        (
            "CORS Blocked on Staging Upload Endpoint",
            "Access to fetch at 'https://api.staging.example.com/upload' blocked by CORS policy",
            "Frontend",
            "Medium",
            "File uploads fail from staging frontend origin.",
            json.dumps({
                "classification": "CORS Misconfiguration",
                "likely_causes": ["Staging origin missing from CORS_ORIGINS allowlist"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Add staging frontend URL to CORS_ORIGINS", "Verify preflight OPTIONS returns 204"],
                "reasoning": "Browser blocked cross-origin request because Access-Control-Allow-Origin header is missing.",
                "memory_used": False,
                "memory_summary": "",
            }),
            json.dumps([]),
            "Open",
            None,
            now,
        ),
        (
            "OAuth2 Callback State Mismatch",
            "AuthError: Invalid OAuth2 state parameter on /auth/callback",
            "Auth",
            "Medium",
            "Users redirected from Google login occasionally see 400 Bad Request.",
            json.dumps({
                "classification": "OAuth2 Session State Mismatch",
                "likely_causes": ["Session cookie lost across multiple backend instances without shared Redis store"],
                "confirmed_causes": [],
                "troubleshooting_steps": ["Store OAuth state in Redis instead of in-memory", "Check SameSite=Lax cookie attribute"],
                "reasoning": "Callback hit a different pod than the one that initiated login.",
                "memory_used": False,
                "memory_summary": "",
            }),
            json.dumps([]),
            "Unresolved",
            "Not Helpful",
            now,
        ),
    ]
    conn.executemany(
        """
        INSERT INTO incidents (
            title, error_message, category, severity, description,
            ai_analysis, recalled_memories, status, feedback, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        samples,
    )
    conn.commit()


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with row_factory enabled."""
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
