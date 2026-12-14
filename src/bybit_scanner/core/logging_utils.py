"""SQLite-backed structured logging, CWE-312 secret redaction, and exception utilities."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import functools
import logging
import re
import traceback
from typing import Any, Callable, Dict, List, Mapping, Optional, TypeVar

from bybit_scanner.core import database as db

VALID_LOG_TYPES = frozenset({"error", "alert", "transaction", "info", "warning"})
_F = TypeVar("_F", bound=Callable[..., Any])

_REDACTED = "[REDACTED]"

_SENSITIVE_KEY_RE = re.compile(
    r"(?:api[_-]?key|secret|password|passphrase|private[_-]?key|token|authorization|signature|x-bapi-sign)",
    re.IGNORECASE,
)

_SECRET_TEXT_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Known provider API keys and tokens
    re.compile(r"\b(?:sk-ant-[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{20,}|sk_live_[A-Za-z0-9]{16,})\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{30,}\b"),  # Telegram bot token
    # HTTP Authorization / API headers
    re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"(?i)((?:X-API-Key|X-BAPI-API-KEY|X-BAPI-SIGN)\s*[:=]\s*)['\"]?[^\s'\",;}{]+['\"]?"),
    # Generic key=value / JSON key:value secrets
    re.compile(
        r"(?i)(['\"]?(?:api[_-]?key|api[_-]?secret|secret[_-]?key|private[_-]?key|password|passphrase|"
        r"bot[_-]?token|access[_-]?token|signature)['\"]?\s*[:=]\s*['\"]?)([^\s'\",;}{]{6,})(['\"]?)"
    ),
)


def sanitize_for_logs(text: Any) -> str:
    """Scrub API keys, tokens, signatures, and secret assignments from arbitrary log text (CWE-312)."""
    cleaned = str(text)
    for pattern in _SECRET_TEXT_PATTERNS:
        if pattern.groups == 3:
            cleaned = pattern.sub(rf"\1{_REDACTED}\3", cleaned)
        elif pattern.groups == 1:
            cleaned = pattern.sub(rf"\1{_REDACTED}", cleaned)
        else:
            cleaned = pattern.sub(_REDACTED, cleaned)
    return cleaned


def sanitize_mapping(data: Any) -> Any:
    """Recursively redact sensitive keys and secret string values inside dicts/lists for safe logging."""
    if isinstance(data, Mapping):
        sanitized: Dict[str, Any] = {}
        for key, value in data.items():
            key_str = str(key)
            if _SENSITIVE_KEY_RE.search(key_str):
                sanitized[key_str] = _REDACTED
            else:
                sanitized[key_str] = sanitize_mapping(value)
        return sanitized
    if isinstance(data, list):
        return [sanitize_mapping(item) for item in data]
    if isinstance(data, tuple):
        return tuple(sanitize_mapping(item) for item in data)
    if isinstance(data, str):
        return sanitize_for_logs(data)
    return data


class RedactingLogFilter(logging.Filter):
    """Logging filter that scrubs credentials and tokens from standard Python log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = sanitize_for_logs(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    sanitize_for_logs(arg) if isinstance(arg, str) else arg for arg in record.args
                )
            elif isinstance(record.args, Mapping):
                record.args = sanitize_mapping(record.args)
        return True


def error_handler(title: str) -> Callable[[_F], _F]:
    """Decorator to catch and log sanitized exceptions into SQLite automatically."""

    def decorator(func: _F) -> _F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                stack = sanitize_for_logs(traceback.format_exc())
                safe_exc = sanitize_for_logs(str(exc))
                add_log("error", title, f"Exception in {func.__name__}: {safe_exc}\n{stack}")
                return None

        return wrapper  # type: ignore[return-value]

    return decorator


def add_log(
    log_type: str,
    title: str,
    description: str,
    timestamp: Optional[datetime] = None,
    db_path: Optional[str] = None,
) -> bool:
    """Persist a CWE-312 sanitized structured log entry into SQLite."""
    normalized_type = str(log_type).strip().lower()
    if normalized_type not in VALID_LOG_TYPES:
        return False
    if not title:
        return False

    ts = timestamp if timestamp is not None else datetime.now(timezone.utc)
    ts_str = ts.isoformat()
    safe_title = sanitize_for_logs(title)
    safe_desc = sanitize_for_logs(description)

    try:
        with db.write_transaction(db_path=db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO logs (type, title, description, timestamp) VALUES (?, ?, ?, ?)",
                (normalized_type, safe_title, safe_desc, ts_str),
            )
        return True
    except Exception as exc:
        print(f"Error adding log: {sanitize_for_logs(exc)}")
        return False


def get_logs(
    limit: int = 100,
    log_type: Optional[str] = None,
    date: Optional[str] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retrieve recent structured logs ordered from newest to oldest."""
    bounded_limit = max(1, min(int(limit), 1000))
    base_sql = "SELECT id, type, title, description, timestamp FROM logs"
    clauses: List[str] = []
    params: List[Any] = []

    if log_type:
        clauses.append("type = ?")
        params.append(str(log_type).strip().lower())
    if date:
        clauses.append("timestamp LIKE ?")
        params.append(f"{date}%")

    where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"{base_sql}{where_sql} ORDER BY id DESC LIMIT ?"
    params.append(bounded_limit)

    with closing(db.get_connection(db_path=db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

    return [
        {
            "id": row["id"],
            "type": row["type"],
            "title": row["title"],
            "description": row["description"],
            "timestamp": row["timestamp"],
        }
        for row in rows
    ]


def delete_historical_logs(days_ago: int, db_path: Optional[str] = None) -> bool:
    """Delete log entries older than `days_ago` days."""
    if not isinstance(days_ago, int) or days_ago < 0:
        return False
    if days_ago == 0:
        return True

    try:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
        with db.write_transaction(db_path=db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM logs WHERE timestamp < ?", (cutoff,))
        return True
    except Exception as exc:
        print(f"Error deleting historical logs: {sanitize_for_logs(exc)}")
        return False
