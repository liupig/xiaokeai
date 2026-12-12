"""Calendar boundaries and public projection for a character's own plans."""
import re
from calendar import monthrange
from datetime import date, timedelta

_PERIODS = {"today": 5, "week": 5, "month": 4}
_KINDS = ("work", "hobby", "rest", "social", "errand", "other")
_ENTRY = {
    "type": "object",
    "properties": {
        **{key: {"type": "string"} for key in ("date", "time", "title")},
        "kind": {"type": "string", "enum": list(_KINDS)},
        "shared": {"type": "boolean"},
    },
    "required": ["date", "time", "title", "kind", "shared"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "hobbies": {"type": "array", "items": {"type": "string"}, "maxItems": 4},
        **{key: {"type": "array", "items": _ENTRY, "maxItems": count} for key, count in _PERIODS.items()},
    },
    "required": ["hobbies", *_PERIODS],
    "additionalProperties": False,
}

INSTRUCTIONS = """
The required top-level agenda object must contain hobbies, today, week, and month.
Put at least one dated entry in each array, including when the calendar says a period ends today.
For new entries use dates from calendar_dates.today through the corresponding inclusive end date. The calendar is the character's own life.
Use the local date and preserve existing appointments. Put today's actual blocks in today (work if applicable,
one distinct off-duty activity or rest), a few intentionally scheduled days in week, and up to four dated
commitments or milestones in month. Free hours can stay blank. Dates are YYYY-MM-DD and times are HH:MM or
empty when flexible. Each item has date, time, title, kind and shared. kind uses the literal codes
work, hobby, rest, social, errand, or other. A running practice is hobby. shared is true only if the character
would casually disclose it. Use the character's language for titles and hobbies.
Hobbies are stable personal interests distinct from her main job; the card is the starting point, but she can try
a new interest. If the card gives only one hobby, suggest a second plausible interest and put one small
activity for it into the week or month. Across the calendar include some combination of solitude, friends,
and rest. A named training plan can recur, but leave room for at least one unrelated activity.
Choose an off-duty hobby that would still make sense if the character changed jobs tomorrow.
Sorting work tools, training for the current profession, and doing unpaid job tasks do not count as hobbies.
If one hobby already dominates, add an activity in a different area such as reading, music, making something
by hand, games, cooking for oneself, or a neighborhood event. Pick what fits this character.
Use the month for a larger goal or a different occasion, rather than copying the weekly items. Prior commitments and interests should
actually shape the event, if relevant. When a week or month plan falls today, carry it into today if it fits.
Keep morning, afternoon and evening compatible with the calendar. Never invent a plan with the user.
"""


def windows(day: date) -> dict:
    return {
        "today": day.isoformat(),
        "week_ends": (day + timedelta(days=6 - day.weekday())).isoformat(),
        "month_ends": day.replace(day=monthrange(day.year, day.month)[1]).isoformat(),
    }


def _in_period(period: str, value: date, day: date) -> bool:
    if period == "today":
        return value == day
    if period == "week":
        return value.isocalendar()[:2] == day.isocalendar()[:2]
    return (value.year, value.month) == (day.year, day.month)


def _entries(values: object, period: str, day: date):
    for raw in values if isinstance(values, list) else ():
        if not isinstance(raw, dict):
            continue
        try:
            planned = date.fromisoformat(raw.get("date", ""))
        except (ValueError, TypeError):
            continue
        title = raw.get("title")
        kind = raw.get("kind")
        if not isinstance(title, str) or not title.strip() or not _in_period(period, planned, day):
            continue
        time = raw.get("time")
        yield {
            "date": planned.isoformat(), "title": " ".join(title.split())[:100], "kind": kind if kind in _KINDS else "other",
            "time": time if isinstance(time, str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", time) else "",
            "shared": raw.get("shared") is True,
        }


def advance(value: object, previous: dict, day: date) -> dict:
    draft = value if isinstance(value, dict) else {}
    hobbies = draft.get("hobbies")
    interests = list(previous.get("hobbies", []))
    for hobby in hobbies if isinstance(hobbies, list) else ():
        if isinstance(hobby, str) and (label := " ".join(hobby.split())[:45]) and label not in interests:
            interests.append(label)
    result = {"hobbies": interests[:4]}
    for period in ("week", "month", "today"):
        kept = list(_entries(previous.get(period), period, day))
        new = _entries(draft.get(period), period, day)
        if period == "today":
            planned = [*result["week"], *result["month"]]
            kept.extend(_entries(planned, period, day))
        unique = {}
        for item in (*kept, *new):
            key = (item["date"], item["time"], item["title"] if not item["time"] else "")
            unique.setdefault(key, item)
        result[period] = sorted(list(unique.values())[:_PERIODS[period]], key=lambda row: (row["date"], row["time"] or "24:00"))
    return result


def public(agenda: dict, secrets: list[str]) -> dict:
    return {
        period: [{key: value for key, value in item.items() if key != "shared"}
                 for item in agenda.get(period, [])
                 if item["shared"] and not any(secret in item["title"] for secret in secrets)]
        for period in _PERIODS
    }
