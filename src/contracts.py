"""JSON-compatible records shared by the mini timetable lab components."""

from typing import TypedDict


class ClassInfo(TypedDict):
    id: str
    teacher_id: str
    size: int


class RoomInfo(TypedDict):
    id: str
    capacity: int


class Task(TypedDict):
    task_id: str
    seed: int
    classes: list[ClassInfo]
    rooms: list[RoomInfo]
    slots: list[str]


class Assignment(TypedDict):
    class_id: str
    room_id: str
    slot_id: str
