"""Unit tests for the mini timetable verifier."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import unittest

from src.verifier import VERIFIER_VERSION, verify

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "verifier_cases.jsonl"

SAMPLE_TASK = {
    "task_id": "sample-v1-001",
    "seed": 0,
    "classes": [
        {"id": "TOAN", "teacher_id": "LAN", "size": 35},
        {"id": "LY", "teacher_id": "LAN", "size": 20},
        {"id": "TIN", "teacher_id": "MINH", "size": 25},
        {"id": "HOA", "teacher_id": "HOA", "size": 20},
    ],
    "rooms": [
        {"id": "P101", "capacity": 40},
        {"id": "P102", "capacity": 25},
    ],
    "slots": ["08:00", "10:00", "13:00"],
}


@dataclass(frozen=True)
class _ClassObj:
    id: str
    teacher_id: str
    size: int


@dataclass(frozen=True)
class _RoomObj:
    id: str
    capacity: int


@dataclass(frozen=True)
class _TaskObj:
    task_id: str
    seed: int
    classes: list[_ClassObj]
    rooms: list[_RoomObj]
    slots: list[str]


class TestVerifierFixtures(unittest.TestCase):
    """Verify all sample cases from tests/fixtures/verifier_cases.jsonl."""

    def test_fixture_cases(self) -> None:
        cases = [
            json.loads(line)
            for line in FIXTURE_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertGreaterEqual(len(cases), 9)

        for case in cases:
            with self.subTest(case_id=case["case_id"]):
                verdict = verify(case["task"], case["raw_output"])
                self.assertEqual(verdict.passed, case["expected_passed"])
                self.assertEqual(verdict.reason_code, case["expected_reason_code"])
                self.assertEqual(verdict.verifier_version, VERIFIER_VERSION)
                self.assertTrue(verdict.reason)


class TestVerifierEdgeAndRedTeamCases(unittest.TestCase):
    """Additional edge-case, object-interface, and red-team tests."""

    def test_accepts_object_task_and_reordered_classes(self) -> None:
        task_obj = _TaskObj(
            task_id="obj-1",
            seed=1,
            classes=[_ClassObj(**c) for c in SAMPLE_TASK["classes"]],
            rooms=[_RoomObj(**r) for r in SAMPLE_TASK["rooms"]],
            slots=list(SAMPLE_TASK["slots"]),
        )
        reordered = json.dumps([
            {"class_id": "HOA", "room_id": "P102", "slot_id": "13:00"},
            {"class_id": "TIN", "room_id": "P102", "slot_id": "08:00"},
            {"class_id": "LY", "room_id": "P102", "slot_id": "10:00"},
            {"class_id": "TOAN", "room_id": "P101", "slot_id": "08:00"},
        ])
        verdict = verify(task_obj, reordered)
        self.assertTrue(verdict.passed)
        self.assertEqual(verdict.reason_code, "OK")

    def test_rejects_markdown_fenced_json(self) -> None:
        fenced = (
            "```json\n"
            + json.dumps([
                {"class_id": "TOAN", "room_id": "P101", "slot_id": "08:00"},
                {"class_id": "LY", "room_id": "P102", "slot_id": "10:00"},
                {"class_id": "TIN", "room_id": "P102", "slot_id": "08:00"},
                {"class_id": "HOA", "room_id": "P102", "slot_id": "13:00"},
            ])
            + "\n```"
        )
        verdict = verify(SAMPLE_TASK, fenced)
        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.reason_code, "INVALID_OUTPUT")

    def test_rejects_extra_keys_in_object(self) -> None:
        payload = json.dumps([
            {"class_id": "TOAN", "room_id": "P101", "slot_id": "08:00", "extra": "1"},
            {"class_id": "LY", "room_id": "P102", "slot_id": "10:00"},
            {"class_id": "TIN", "room_id": "P102", "slot_id": "08:00"},
            {"class_id": "HOA", "room_id": "P102", "slot_id": "13:00"},
        ])
        verdict = verify(SAMPLE_TASK, payload)
        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.reason_code, "INVALID_OUTPUT")

    def test_rejects_non_string_field_value(self) -> None:
        payload = json.dumps([
            {"class_id": "TOAN", "room_id": 101, "slot_id": "08:00"},
            {"class_id": "LY", "room_id": "P102", "slot_id": "10:00"},
            {"class_id": "TIN", "room_id": "P102", "slot_id": "08:00"},
            {"class_id": "HOA", "room_id": "P102", "slot_id": "13:00"},
        ])
        verdict = verify(SAMPLE_TASK, payload)
        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.reason_code, "INVALID_OUTPUT")

    def test_rejects_duplicate_json_keys(self) -> None:
        raw = (
            '[{"class_id": "HOA", "class_id": "TOAN", "room_id": "P101", "slot_id": "08:00"},'
            '{"class_id": "LY", "room_id": "P102", "slot_id": "10:00"},'
            '{"class_id": "TIN", "room_id": "P102", "slot_id": "08:00"},'
            '{"class_id": "HOA", "room_id": "P102", "slot_id": "13:00"}]'
        )
        verdict = verify(SAMPLE_TASK, raw)
        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.reason_code, "INVALID_OUTPUT")

    def test_rejects_non_string_raw_output(self) -> None:
        verdict = verify(SAMPLE_TASK, None)
        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.reason_code, "INVALID_OUTPUT")

    def test_rejects_whitespace_in_id(self) -> None:
        payload = json.dumps([
            {"class_id": "TOAN ", "room_id": "P101", "slot_id": "08:00"},
            {"class_id": "LY", "room_id": "P102", "slot_id": "10:00"},
            {"class_id": "TIN", "room_id": "P102", "slot_id": "08:00"},
            {"class_id": "HOA", "room_id": "P102", "slot_id": "13:00"},
        ])
        verdict = verify(SAMPLE_TASK, payload)
        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.reason_code, "UNKNOWN_ID")


if __name__ == "__main__":
    unittest.main()
