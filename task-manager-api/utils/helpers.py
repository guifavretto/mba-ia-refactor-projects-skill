from datetime import datetime, timezone
import re

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def utc_now() -> datetime:
    """Return current UTC timestamp (naive UTC for consistent SQLite storage/comparison)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_date(date_obj: datetime | None) -> str | None:
    return str(date_obj) if date_obj is not None else None


def calculate_percentage(part: int, total: int) -> float:
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email: str) -> bool:
    return isinstance(email, str) and bool(EMAIL_PATTERN.match(email))


def is_valid_color(color: str) -> bool:
    return isinstance(color, str) and bool(HEX_COLOR_PATTERN.match(color))


def parse_date(date_string: str) -> datetime | None:
    if not isinstance(date_string, str):
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_string, fmt)
        except ValueError:
            continue
    return None


def normalize_tags(tags) -> str | None:
    if tags is None:
        return None
    if isinstance(tags, list):
        return ",".join(str(tag).strip() for tag in tags if str(tag).strip())
    if isinstance(tags, str):
        return tags
    return None
