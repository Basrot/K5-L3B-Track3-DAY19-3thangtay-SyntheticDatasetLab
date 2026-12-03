"""Timetable verifier for LAB 19 mini timetable scheduling."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

VERIFIER_VERSION = "1.0.0"
REQUIRED_FIELDS = frozenset({"class_id", "room_id", "slot_id"})

try:
    from src.contracts import Verdict  # type: ignore
except ImportError:

    @dataclass(frozen=True)
    class Verdict:
        """Verification result for a single timetable output."""

        passed: bool
        reason_code: str
        reason: str
        verifier_version: str = VERIFIER_VERSION


def _fail(reason_code: str, reason: str) -> Verdict:
    return Verdict(
        passed=False,
        reason_code=reason_code,
        reason=reason,
        verifier_version=VERIFIER_VERSION,
    )


def _get_field(obj: Any, name: str) -> Any:
    if isinstance(obj, dict):
        return obj[name]
    return getattr(obj, name)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _parse_schedule(raw_output: Any) -> tuple[list[dict[str, str]] | None, Verdict | None]:
    if not isinstance(raw_output, str) or not raw_output.strip():
        return None, _fail("INVALID_OUTPUT", "Output must be a non-empty JSON string.")

    try:
        parsed = json.loads(raw_output, object_pairs_hook=_reject_duplicate_keys)
    except (json.JSONDecodeError, ValueError) as exc:
        return None, _fail("INVALID_OUTPUT", f"Invalid JSON output: {exc}")

    if not isinstance(parsed, list):
        return None, _fail("INVALID_OUTPUT", "Top-level JSON value must be an array.")

    items: list[dict[str, str]] = []
    for idx, entry in enumerate(parsed):
        if not isinstance(entry, dict):
            return None, _fail("INVALID_OUTPUT", f"Item {idx} must be a JSON object.")
        if set(entry.keys()) != REQUIRED_FIELDS:
            return None, _fail(
                "INVALID_OUTPUT",
                f"Item {idx} must have exact keys {sorted(REQUIRED_FIELDS)}.",
            )
        for field in REQUIRED_FIELDS:
            if not isinstance(entry[field], str):
                return None, _fail(
                    "INVALID_OUTPUT",
                    f"Item {idx} field '{field}' must be a string.",
                )
        items.append(entry)

    return items, None


def verify(task: Any, raw_output: Any) -> Verdict:
    """Verify a raw model output against the mini timetable scheduling rules."""
    schedule, error = _parse_schedule(raw_output)
    if error is not None:
        return error
    assert schedule is not None

    classes_by_id = {
        _get_field(cls, "id"): {
            "teacher_id": _get_field(cls, "teacher_id"),
            "size": _get_field(cls, "size"),
        }
        for cls in _get_field(task, "classes")
    }
    rooms_by_id = {
        _get_field(room, "id"): _get_field(room, "capacity")
        for room in _get_field(task, "rooms")
    }
    valid_slots = set(_get_field(task, "slots"))

    for idx, item in enumerate(schedule):
        if item["class_id"] not in classes_by_id:
            return _fail("UNKNOWN_ID", f"Item {idx} has unknown class_id '{item['class_id']}'.")
        if item["room_id"] not in rooms_by_id:
            return _fail("UNKNOWN_ID", f"Item {idx} has unknown room_id '{item['room_id']}'.")
        if item["slot_id"] not in valid_slots:
            return _fail("UNKNOWN_ID", f"Item {idx} has unknown slot_id '{item['slot_id']}'.")

    seen_classes: set[str] = set()
    for item in schedule:
        class_id = item["class_id"]
        if class_id in seen_classes:
            return _fail("DUPLICATE_CLASS", f"Class '{class_id}' appears more than once.")
        seen_classes.add(class_id)

    missing_classes = sorted(set(classes_by_id.keys()) - seen_classes)
    if missing_classes:
        return _fail(
            "MISSING_CLASS",
            f"Missing class(es) from schedule: {', '.join(missing_classes)}.",
        )

    used_room_slots: dict[tuple[str, str], str] = {}
    used_teacher_slots: dict[tuple[str, str], str] = {}

    for item in schedule:
        class_id = item["class_id"]
        room_id = item["room_id"]
        slot_id = item["slot_id"]

        cls_info = classes_by_id[class_id]
        room_capacity = rooms_by_id[room_id]

        if room_capacity < cls_info["size"]:
            return _fail(
                "CAPACITY_EXCEEDED",
                f"Class '{class_id}' (size {cls_info['size']}) exceeds room '{room_id}' capacity ({room_capacity}).",
            )

        room_slot = (room_id, slot_id)
        if room_slot in used_room_slots:
            return _fail(
                "ROOM_CONFLICT",
                f"Room '{room_id}' at '{slot_id}' is assigned to both '{used_room_slots[room_slot]}' and '{class_id}'.",
            )
        used_room_slots[room_slot] = class_id

        teacher_id = cls_info["teacher_id"]
        teacher_slot = (teacher_id, slot_id)
        if teacher_slot in used_teacher_slots:
            return _fail(
                "TEACHER_CONFLICT",
                f"Teacher '{teacher_id}' at '{slot_id}' is assigned to both '{used_teacher_slots[teacher_slot]}' and '{class_id}'.",
            )
        used_teacher_slots[teacher_slot] = class_id

    return Verdict(
        passed=True,
        reason_code="OK",
        reason="All scheduling constraints satisfied.",
        verifier_version=VERIFIER_VERSION,
    )
