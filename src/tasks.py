"""Generate solvable mini timetable tasks with the Python standard library.

Use make_task(seed) and render_prompt(task) to prepare input for the model.
Use make_task_with_reference(seed) to inspect a solution locally.
Run the checks with python -m unittest discover -s tests -p test_tasks.py -v.
"""

import json
import random

from .contracts import Assignment, ClassInfo, RoomInfo, Task


def make_task(seed: int, *, n_classes: int = 4) -> Task:
    """Return the public task for a seed and class count."""
    task, _ = make_task_with_reference(seed, n_classes=n_classes)
    return task


def make_task_with_reference(seed: int, *, n_classes: int = 4) -> tuple[Task, list[Assignment]]:
    """Return the task and a separate valid schedule for offline checks."""
    if type(seed) is not int:
        raise TypeError("seed must be an integer")
    if type(n_classes) is not int:
        raise TypeError("n_classes must be an integer")

    rooms: list[RoomInfo] = [{"id": "P101", "capacity": 40}, {"id": "P102", "capacity": 25}]
    slots = ["08:00", "10:00", "13:00"]
    positions = [(room["id"], slot) for room in rooms for slot in slots]
    if not 1 <= n_classes <= len(positions):
        raise ValueError(f"n_classes must be between 1 and {len(positions)}")

    task_id = f"timetable-v1:{seed}:{n_classes}"
    rng = random.Random(task_id)

    # Reserve a large room for the first class and a different time for its teacher's second class.
    first_position = (rooms[0]["id"], rng.choice(slots))
    chosen = [first_position]
    if n_classes > 1:
        chosen.append(rng.choice([position for position in positions if position[1] != first_position[1]]))
    available = [position for position in positions if position not in chosen]
    chosen.extend(rng.sample(available, n_classes - len(chosen)))

    capacities = {room["id"]: room["capacity"] for room in rooms}
    teachers = ("GV01", "GV02", "GV03")
    busy_teachers = {slot: set() for slot in slots}
    classes: list[ClassInfo] = []
    reference: list[Assignment] = []
    for index, (room_id, slot_id) in enumerate(chosen):
        class_id = f"L{index + 1:02}"
        teacher = teachers[0] if index < 2 else rng.choice(
            [teacher_id for teacher_id in teachers if teacher_id not in busy_teachers[slot_id]]
        )
        min_size = rooms[1]["capacity"] + 1 if index == 0 else 15
        classes.append({"id": class_id, "teacher_id": teacher,
                        "size": rng.randint(min_size, capacities[room_id])})
        reference.append({"class_id": class_id, "room_id": room_id, "slot_id": slot_id})
        busy_teachers[slot_id].add(teacher)

    rng.shuffle(classes)
    task: Task = {"task_id": task_id, "seed": seed, "classes": classes, "rooms": rooms, "slots": slots}
    return task, reference


def render_prompt(task: Task) -> str:
    """Render the public problem statement and requested answer format."""
    instructions = (
        "Xếp lịch cho các lớp theo bốn luật sau:\n"
        "1. Xếp mỗi lớp đúng một lần. Chỉ dùng mã lớp, mã phòng và mã giờ trong đề.\n"
        "2. Sức chứa của phòng phải lớn hơn hoặc bằng sĩ số của lớp.\n"
        "3. Mỗi phòng chỉ có tối đa một lớp trong mỗi khung giờ.\n"
        "4. Mỗi giảng viên chỉ dạy tối đa một lớp trong mỗi khung giờ, kể cả ở hai phòng khác nhau.\n"
        "Chỉ trả về một mảng JSON. Mỗi phần tử có đúng ba trường chuỗi class_id, room_id và slot_id.\n"
        "Dữ liệu đề:\n"
    )
    public_data = {key: task[key] for key in ("classes", "rooms", "slots")}
    return instructions + json.dumps(public_data, ensure_ascii=False)
