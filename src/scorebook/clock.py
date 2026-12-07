"""Timestamps (PRD 3.2). The only module in ``src/`` that imports a time library (SB-08).

scorebook never reads the system clock. Every time it uses is a string from an input file or the command
line, in exactly one form: ``YYYY-MM-DDTHH:MM:SSZ``.
"""

from __future__ import annotations

import calendar
import re
from datetime import UTC, datetime

_FORM = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
SECONDS_PER_DAY = 86400


def parse(ts: str) -> int:
    """Seconds since 1970-01-01T00:00:00Z. Raises ``ValueError`` on anything but the one form."""
    if not _FORM.fullmatch(ts):
        raise ValueError(f"{ts!r} is not a timestamp of the form YYYY-MM-DDTHH:MM:SSZ")
    try:
        parsed = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError(f"{ts!r} is not a real date and time") from None
    return calendar.timegm(parsed.timetuple())


def is_timestamp(ts: str) -> bool:
    try:
        parse(ts)
    except ValueError:
        return False
    return True


def age_days(as_of: int, occurred_at: int) -> int:
    """Whole days between two parsed timestamps (PRD 3.2): 691,199 seconds is 7, 691,200 is 8."""
    return (as_of - occurred_at) // SECONDS_PER_DAY


def format_ts(seconds: int) -> str:
    """The inverse of ``parse``."""
    return datetime.fromtimestamp(seconds, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
