from collections import Counter
import json
import unittest

from src.tasks import make_task, make_task_with_reference, render_prompt


class TaskTests(unittest.TestCase):
    def test_default_task_has_the_public_json_schema(self):
        task = make_task(42)

        self.assertEqual(set(task), {"task_id", "seed", "classes", "rooms", "slots"})
        self.assertEqual(task["seed"], 42)
        self.assertEqual(len(task["classes"]), 4)
        self.assertEqual(len(task["rooms"]), 2)
        self.assertEqual(len(task["slots"]), 3)
        self.assertEqual(len(set(task["slots"])), 3)
        self.assertEqual(len({row["id"] for row in task["classes"]}), 4)
        self.assertEqual(len({row["id"] for row in task["rooms"]}), 2)
        for row in task["classes"]:
            self.assertEqual(set(row), {"id", "teacher_id", "size"})
        for row in task["rooms"]:
            self.assertEqual(set(row), {"id", "capacity"})
        self.assertEqual(json.loads(json.dumps(task)), task)

    def test_seed_and_class_count_reproduce_the_task_and_reference(self):
        first = make_task_with_reference(-42, n_classes=5)
        make_task_with_reference(3, n_classes=6)

        self.assertEqual(first, make_task_with_reference(-42, n_classes=5))
        self.assertEqual(first[0], make_task(-42, n_classes=5))
        self.assertEqual(render_prompt(first[0]), render_prompt(make_task(-42, n_classes=5)))
        self.assertNotEqual(first[0]["task_id"], make_task(-41, n_classes=5)["task_id"])
        self.assertNotEqual(first[0]["task_id"], make_task(-42, n_classes=6)["task_id"])
        sizes_by_seed = {tuple(row["size"] for row in make_task(seed)["classes"])
                         for seed in range(10)}
        self.assertGreater(len(sizes_by_seed), 1)

    def test_every_reference_schedule_obeys_the_four_rules(self):
        for n_classes in range(1, 7):
            for seed in range(100):
                with self.subTest(seed=seed, n_classes=n_classes):
                    task, schedule = make_task_with_reference(seed, n_classes=n_classes)
                    classes = {row["id"]: row for row in task["classes"]}
                    capacities = {row["id"]: row["capacity"] for row in task["rooms"]}
                    self.assertEqual(len(classes), n_classes)
                    self.assertEqual(Counter(row["class_id"] for row in schedule),
                                     Counter(classes.keys()))

                    room_slots = set()
                    teacher_slots = set()
                    for row in schedule:
                        self.assertEqual(set(row), {"class_id", "room_id", "slot_id"})
                        course = classes[row["class_id"]]
                        room_id, slot_id = row["room_id"], row["slot_id"]
                        self.assertIn(room_id, capacities)
                        self.assertIn(slot_id, task["slots"])
                        self.assertGreater(course["size"], 0)
                        self.assertLessEqual(course["size"], capacities[room_id])
                        self.assertNotIn((room_id, slot_id), room_slots)
                        self.assertNotIn((course["teacher_id"], slot_id), teacher_slots)
                        room_slots.add((room_id, slot_id))
                        teacher_slots.add((course["teacher_id"], slot_id))

                    self.assertTrue(any(row["size"] > min(capacities.values())
                                        for row in classes.values()))
                    if n_classes >= 2:
                        self.assertLess(len({row["teacher_id"] for row in classes.values()}),
                                        n_classes)

    def test_invalid_class_counts_are_rejected(self):
        for count in (-1, 0, 7):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "n_classes"):
                make_task(0, n_classes=count)
        for count in (True, "4", 4.5):
            with self.subTest(count=count), self.assertRaisesRegex(TypeError, "n_classes"):
                make_task(0, n_classes=count)

    def test_prompt_lists_the_rules_and_contains_only_public_task_data(self):
        task = make_task(42)
        instructions, raw_data = render_prompt(task).rsplit("\n", 1)

        for phrase in ("đúng một lần", "sức chứa", "mỗi phòng", "mỗi giảng viên",
                       "một mảng JSON", "class_id", "room_id", "slot_id"):
            self.assertIn(phrase.casefold(), instructions.casefold())
        self.assertEqual(json.loads(raw_data),
                         {key: task[key] for key in ("classes", "rooms", "slots")})


if __name__ == "__main__":
    unittest.main()
