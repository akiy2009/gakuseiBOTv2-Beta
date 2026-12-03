"""Check the Discord Bot runtime heartbeat using only the Python standard library.

The script is intended for a scheduled GitHub Actions workflow. It writes
GitHub Actions outputs and never prints credentials or response bodies.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


def _write_outputs(values: dict[str, str]) -> None:
    output_path = os.getenv("GITHUB_OUTPUT")
    if not output_path:
        for key, value in values.items():
            print(f"{key}={value}")
        return
    with Path(output_path).open("a", encoding="utf-8") as output:
        for key, value in values.items():
            safe_value = (
                value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            )
            output.write(f"{key}={safe_value}\n")


def _parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Heartbeat timestamp must include a timezone")
    return parsed.astimezone(UTC)


def check_heartbeat(
    base_url: str,
    service_key: str,
    *,
    max_age_seconds: int = 600,
    now: datetime | None = None,
) -> dict[str, str]:
    parsed_url = urlsplit(base_url.strip())
    if parsed_url.scheme != "https" or not parsed_url.netloc:
        raise ValueError("SUPABASE_URL must be a valid HTTPS URL")
    if (
        parsed_url.username
        or parsed_url.password
        or parsed_url.query
        or parsed_url.fragment
    ):
        raise ValueError(
            "SUPABASE_URL must not contain credentials, query, or fragment"
        )
    if not service_key.strip():
        raise ValueError("SUPABASE_SERVICE_ROLE_KEY is missing")
    if max_age_seconds < 1:
        raise ValueError("MAX_AGE_SECONDS must be positive")

    query = urlencode({"key": "eq.discord-bot", "select": "checked_at", "limit": "1"})
    endpoint = f"{base_url.strip().rstrip('/')}/rest/v1/ops_heartbeat?{query}"
    request = Request(
        endpoint,
        headers={
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=10) as response:
            rows = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        return {
            "healthy": "false",
            "detail": f"Supabase returned HTTP {error.code}",
            "last_seen": "unknown",
            "age_seconds": "unknown",
        }
    except (TimeoutError, URLError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {
            "healthy": "false",
            "detail": "Supabase request failed",
            "last_seen": "unknown",
            "age_seconds": "unknown",
        }

    if not isinstance(rows, list) or not rows:
        return {
            "healthy": "false",
            "detail": "Discord Bot heartbeat row is missing",
            "last_seen": "never",
            "age_seconds": "unknown",
        }

    try:
        last_seen = _parse_timestamp(str(rows[0]["checked_at"]))
    except (KeyError, TypeError, ValueError):
        return {
            "healthy": "false",
            "detail": "Discord Bot heartbeat timestamp is invalid",
            "last_seen": "invalid",
            "age_seconds": "unknown",
        }

    current = now or datetime.now(UTC)
    if current.tzinfo is None:
        raise ValueError("Current time must include a timezone")
    age = max(0, int((current.astimezone(UTC) - last_seen).total_seconds()))
    healthy = age <= max_age_seconds
    return {
        "healthy": "true" if healthy else "false",
        "detail": (
            f"Heartbeat is fresh ({age}s old)"
            if healthy
            else f"Heartbeat is stale ({age}s old; limit {max_age_seconds}s)"
        ),
        "last_seen": last_seen.isoformat(),
        "age_seconds": str(age),
    }


def main() -> int:
    try:
        max_age = int(os.getenv("MAX_AGE_SECONDS", "600"))
        result = check_heartbeat(
            os.getenv("SUPABASE_URL", ""),
            os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
            max_age_seconds=max_age,
        )
    except (TypeError, ValueError) as error:
        result = {
            "healthy": "false",
            "detail": str(error),
            "last_seen": "unknown",
            "age_seconds": "unknown",
        }
    _write_outputs(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
