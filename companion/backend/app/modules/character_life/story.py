"""Model-generated life events and their durable follow-up state."""
from datetime import date, timedelta

_FIELDS = {"fact": 260, "choice": 200, "consequence": 180, "contact": 60, "next_action": 180, "trace": 140}
SCHEMA = {
    "type": "object",
    "properties": {key: {"type": "string"} for key in _FIELDS},
    "required": list(_FIELDS),
    "additionalProperties": False,
}

INSTRUCTIONS = """When life_prompt is present, generate life_event in the character's language.
Use the card, recent experiences and prior consequences to invent a small, specific event in the character's own world.
life_event is a required top-level JSON object, with the keys fact, choice, consequence, contact, next_action, trace.
Set top-level today to life_event.fact and top-level choice to life_event.choice.
Use empty strings for optional details; never omit the life_event object.
Give recurring people motives and plans of their own. Work is one part of life. Use humor, misread intentions,
small acts of care, and details that can gain new meaning later. Let ordinary days stay ordinary.
fact is what happened; choice is what the character chose; consequence is what actually changed as a result.
Keep them distinct. A consequence can change an arrangement, relationship, habit, or understanding.
If due is true, make fact and consequence directly answer the pending next_action, keeping its contact.
When the pending action is not due or absent, write a separate event that makes sense on its own.
next_action is optional and belongs to the character, never a request for the user to return. Leave it empty when
the event stands alone or the thread naturally ends. trace is optional and must come from this event.
Do not invent interactions, promises or memories involving the user. Avoid emotional obligations and cliffhangers.
Render journal_today from the same event, in first person, only if the character elects to share it.
For a private event leave all journal fields empty. Use the user's current topic first when discussing these facts.
"""


def prompt(previous: dict, day: date) -> dict:
    pending = previous.get("life_pending")
    return {
        "pending": pending,
        "due": bool(pending and pending["due_on"] <= day.isoformat()),
        "last_consequence": previous.get("life_consequence", ""),
    }


def read(value: object, context: dict, previous: dict) -> dict | None:
    if not isinstance(value, dict):
        return None
    event = {}
    for key, limit in _FIELDS.items():
        field = value.get(key, "")
        if field is None and key in ("contact", "next_action", "trace"):
            field = ""
        if not isinstance(field, str):
            return None
        event[key] = " ".join(field.split())[:limit]
    if not all(event[key] for key in ("fact", "choice", "consequence")):
        return None
    if event["fact"].rstrip("。.!！") == previous.get("today", "").rstrip("。.!！"):
        return None
    pending = context["pending"]
    if context["due"] and pending["contact"]:
        event["contact"] = pending["contact"]
    return event


def pending_after(event: dict, context: dict, day: date, shared: bool) -> dict | None:
    pending = context["pending"]
    if pending and not context["due"]:
        return pending
    if not event["next_action"]:
        return None
    if pending and event["next_action"] == pending["next_action"]:
        return None
    return {
        "next_action": event["next_action"],
        "contact": event["contact"],
        "due_on": (day + timedelta(days=2)).isoformat(),
        "shared": shared,
    }
