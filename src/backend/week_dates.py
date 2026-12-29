from __future__ import annotations

import re
from datetime import date
from typing import Any


MONTHS_LONG = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

MONTH_LOOKUP = {
    month.lower(): index + 1 for index, month in enumerate(MONTHS_LONG)
} | {
    month.lower(): index + 1 for index, month in enumerate(MONTHS_SHORT)
}


def _month_number(month: str | int) -> int:
    if isinstance(month, int):
        if 1 <= month <= 12:
            return month
        raise ValueError(f"Invalid month number: {month}")

    key = month.strip().lower()
    if key in MONTH_LOOKUP:
        return MONTH_LOOKUP[key]
    key = key[:3]
    if key in MONTH_LOOKUP:
        return MONTH_LOOKUP[key]
    raise ValueError(f"Invalid month name: {month}")


# One side of a window: (month, day, year), with year None when it was not given.
DatePart = tuple[int, int, "int | None"]


def _nearest_start(month: int, day: int, today: date) -> date:
    """The month/day in last, this or next year whose date is nearest to today."""
    candidates = []
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            candidates.append(date(year, month, day))
        except ValueError:  # Feb 29 outside a leap year
            continue
    if not candidates:
        raise ValueError(f"Invalid month/day: {month:02d}-{day:02d}")
    return min(candidates, key=lambda d: abs(d - today))


def resolve_week(start: DatePart, end: DatePart, *, today: date | None = None) -> dict[str, int]:
    """Resolve a window's two sides to a week dict with full dates.

    This is the only place a missing year is filled in. An explicit year always
    wins. With none, the start takes the year that puts it nearest to ``today``:
    the current year, except around New Year. The end falls in the start's year,
    or the next one if its month/day is before the start's.
    """
    start_month, start_day, start_year = start
    end_month, end_day, end_year = end
    wraps = (end_month, end_day) < (start_month, start_day)

    if start_year is None:
        if end_year is not None:
            start_year = end_year - 1 if wraps else end_year
        else:
            start_year = _nearest_start(start_month, start_day, today or date.today()).year
    if end_year is None:
        end_year = start_year + 1 if wraps else start_year

    start_date = date(start_year, start_month, start_day)
    end_date = date(end_year, end_month, end_day)
    if end_date < start_date:
        raise ValueError(f"Week ends ({end_date}) before it starts ({start_date})")

    return {
        "start_year": start_date.year,
        "start_month": start_date.month,
        "start_day": start_date.day,
        "end_year": end_date.year,
        "end_month": end_date.month,
        "end_day": end_date.day,
    }


def _parse_date_part(part: str, fallback_month: int | None = None) -> DatePart:
    cleaned = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", part.strip(), flags=re.IGNORECASE)
    # The year may be bare or in format_week's parentheses: "8, 2026", "8 (2026)".
    match = re.search(r"([A-Za-z]+)?\s*(\d{1,2})(?!\d)(?:,?\s*\(?(\d{4})\)?)?", cleaned)
    if not match:
        raise ValueError(f"Could not parse date part: {part}")

    month_text, day_text, year_text = match.groups()
    if month_text:
        month = _month_number(month_text)
    elif fallback_month:
        month = fallback_month
    else:
        raise ValueError(f"Missing month in date part: {part}")

    return month, int(day_text), int(year_text) if year_text else None


def normalize_week(value: dict[str, Any] | str, *, today: date | None = None) -> dict[str, int]:
    """A week dict with full integer dates, from a week dict or a date range string.

    Years missing from the input are filled in by ``resolve_week``.
    """
    if isinstance(value, dict) and all(
        key in value
        for key in ("start_month", "start_day", "end_month", "end_day")
    ):
        start, end = (
            (
                _month_number(value[f"{side}_month"]),
                int(value[f"{side}_day"]),
                int(value[f"{side}_year"]) if value.get(f"{side}_year") is not None else None,
            )
            for side in ("start", "end")
        )
        return resolve_week(start, end, today=today)

    if isinstance(value, dict) and "date_range" in value:
        value = value["date_range"]

    if not isinstance(value, str):
        raise ValueError("Week value must be a structured week object or date range string")

    parts = re.split(r"\s+[-–—]\s+", value.strip(), maxsplit=1)
    if len(parts) != 2:
        raise ValueError(f"Could not parse date range: {value}")

    start = _parse_date_part(parts[0])
    end = _parse_date_part(parts[1], fallback_month=start[0])
    return resolve_week(start, end, today=today)


def week_bounds(week: dict[str, Any]) -> tuple[date, date]:
    """The week's (start, end) dates."""
    w = normalize_week(week)
    return (
        date(w["start_year"], w["start_month"], w["start_day"]),
        date(w["end_year"], w["end_month"], w["end_day"]),
    )


def overlapping_weeks(week: dict[str, Any], others: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The weeks in ``others`` that share days with ``week``.

    A shared boundary day is not an overlap (each window starts on the day the
    previous one ends), and neither is a window with the same start: that is the
    same week being re-archived.
    """
    start, end = week_bounds(week)
    result = []
    for other in others:
        other_start, other_end = week_bounds(other)
        if other_start != start and other_start < end and start < other_end:
            result.append(other)
    return result


def week_slug(week: dict[str, Any]) -> str:
    normalized = normalize_week(week)
    return f"{normalized['start_year']:04d}-{normalized['start_month']:02d}-{normalized['start_day']:02d}"


def week_sort_key(week: dict[str, Any]) -> tuple[int, int, int]:
    normalized = normalize_week(week)
    return (normalized["start_year"], normalized["start_month"], normalized["start_day"])


def format_week(week: dict[str, Any], style: str = "long") -> str:
    normalized = normalize_week(week)
    month_names = MONTHS_SHORT if style == "short" else MONTHS_LONG
    start_month = month_names[normalized["start_month"] - 1]
    end_month = month_names[normalized["end_month"] - 1]

    start = f"{start_month} {normalized['start_day']}"
    if normalized["start_month"] == normalized["end_month"]:
        end = str(normalized["end_day"])
    else:
        end = f"{end_month} {normalized['end_day']}"

    if style == "short":
        return f"{start} - {end}"

    if normalized["start_year"] == normalized["end_year"]:
        return f"{start} - {end} ({normalized['start_year']})"

    return (
        f"{start} {normalized['start_year']} - "
        f"{end_month} {normalized['end_day']} {normalized['end_year']}"
    )
