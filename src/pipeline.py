"""Collect timetable responses and grade saved attempts independently."""

import argparse
from dataclasses import asdict, is_dataclass
from importlib import import_module
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .model_client import ChatClient, ModelCallError
from .stats import summarize


SAMPLE_CONFIG = Path(__file__).resolve().parents[1] / "configs" / "timetable_sample.json"


def _record_dict(value):
    if is_dataclass(value):
        return asdict(value)
    return dict(value)


def _write_row(stream, row):
    stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def _timetable_schema(task):
    class_ids = [item["id"] for item in task["classes"]]
    room_ids = [item["id"] for item in task["rooms"]]
    return {
        "type": "array",
        "minItems": len(class_ids),
        "maxItems": len(class_ids),
        "prefixItems": [
            {
                "type": "object",
                "properties": {
                    "class_id": {"type": "string", "const": class_id},
                    "room_id": {"type": "string", "enum": room_ids},
                    "slot_id": {"type": "string", "enum": task["slots"]},
                },
                "required": ["class_id", "room_id", "slot_id"],
                "additionalProperties": False,
            }
            for class_id in class_ids
        ],
    }


def collect(raw_path, tasks, attempts, generate, *, source, model, settings, ollama_json_schema=False):
    """Write each attempt immediately and preserve any existing raw run."""
    succeeded = errors = 0
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    with raw_path.open("x", encoding="utf-8", newline="\n") as stream:
        for task, prompt in tasks:
            request_options = {"json_schema": _timetable_schema(task)} if ollama_json_schema else {}
            for attempt in range(1, attempts + 1):
                row = {
                    "run_id": uuid4().hex,
                    "task_id": task["task_id"],
                    "task": task,
                    "prompt": prompt,
                    "attempt": attempt,
                    "source": source,
                    "model": model,
                    "settings": {**settings, **request_options},
                }
                try:
                    row.update(status="OK", raw_output=generate(prompt, **request_options))
                    succeeded += 1
                except ModelCallError as exc:
                    row.update(status="ERROR", raw_output=None, reason_code=exc.code, reason=str(exc))
                    errors += 1
                _write_row(stream, row)
                stream.flush()
    return succeeded, errors


def grade(raw_path, output_dir, verify, *, fixture_only=False):
    """Rebuild the derived files from raw attempts using the supplied verifier."""
    filenames = ("judged.jsonl", "accepted.jsonl", "rejected.jsonl", "stats.json")
    if any((output_dir / name).resolve() == raw_path.resolve() for name in filenames):
        raise ValueError("Choose an output directory that will preserve the raw input.")

    judged = []
    versions = set()
    with raw_path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                row = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"Invalid JSON in {raw_path} at line {line_number}.") from exc
            if fixture_only and row["source"] != "fixture":
                raise ValueError("The fixture verifier only accepts fixture data.")
            if row["status"] == "OK":
                verdict = _record_dict(verify(row["task"], row["raw_output"]))
                passed = verdict["passed"]
                code, reason, version = (verdict[key] for key in ("reason_code", "reason", "verifier_version"))
                if type(passed) is not bool or not all(isinstance(v, str) and v for v in (code, reason, version)):
                    raise ValueError("Verifier must return a boolean and nonempty reason_code, reason, verifier_version.")
                versions.add(version)
                row.update(status="PASS" if passed else "FAIL", reason_code=code,
                           reason=reason, verifier_version=version)
            elif row["status"] != "ERROR":
                raise ValueError(f"Invalid raw status at line {line_number}.")
            judged.append(row)

    if len(versions) > 1:
        raise ValueError("Grade the entire run with one verifier version.")
    summary = summarize(judged)
    summary["verifier_version"] = next(iter(versions), None)
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir) as staging:
        staging = Path(staging)
        for name, status in zip(filenames[:3], (None, "PASS", "FAIL")):
            with (staging / name).open("w", encoding="utf-8", newline="\n") as stream:
                for row in judged:
                    if status is None or row["status"] == status:
                        _write_row(stream, row)
        (staging / "stats.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for name in filenames:
            (staging / name).replace(output_dir / name)
    return summary


def _sample():
    config = json.loads(SAMPLE_CONFIG.read_text(encoding="utf-8"))
    task = config["task"]
    class_ids = ", ".join(item["id"] for item in task["classes"])
    public_data = {key: task[key] for key in ("classes", "rooms", "slots")}
    prompt = (
        "Xếp lịch học theo dữ liệu và các ràng buộc dưới đây.\n\n"
        f"Dữ liệu đề: {json.dumps(public_data, ensure_ascii=False)}\n\n"
        f"1. Mảng có đúng {len(task['classes'])} phần tử, theo thứ tự lớp: {class_ids}. "
        "Mỗi lớp xuất hiện đúng một lần trong cả mảng.\n"
        "2. Mỗi phần tử có đúng ba trường chuỗi: class_id, room_id, slot_id. "
        "Chỉ dùng mã phòng và khung giờ có trong đề.\n"
        "3. Sức chứa phòng phải đủ cho sĩ số của lớp. Hai lớp cùng giờ phải dùng hai phòng khác nhau "
        "và có hai giảng viên khác nhau.\n\n"
        "Trước khi trả lời, tự kiểm số phần tử, lớp trùng, sức chứa và xung đột giờ. "
        "Chỉ xuất mảng JSON hợp lệ. Ký tự đầu tiên phải là [ và ký tự cuối cùng phải là ]. "
        "Không dùng Markdown, dấu backtick, lời giải thích hay văn bản ngoài mảng."
    )
    return task, prompt, config["cases"]


def _fixture_verifier(task, cases):
    by_output = {json.dumps(case["output"]): case for case in cases}

    def verify(seen_task, output):
        if seen_task != task or output not in by_output:
            raise ValueError("Fixture verifier accepts only the sample task and its recorded outputs.")
        case = by_output[output]
        return {key: case[key] for key in ("passed", "reason", "reason_code")} | {
            "verifier_version": "fixture-v1",
        }

    return verify


def _generated_tasks(args):
    tasks = import_module(args.task_source)
    for seed in range(args.start_seed, args.start_seed + args.task_count):
        task = tasks.make_task(seed, n_classes=args.n_classes)
        public = _record_dict(task)
        yield (
            {key: public[key] for key in ("task_id", "seed", "classes", "rooms", "slots")},
            tasks.render_prompt(task),
        )


def _load_verifier(spec):
    module, separator, name = spec.partition(":")
    if not separator or not module or not name:
        raise ValueError("Use --verifier module:function, for example src.verifier:verify.")
    return getattr(import_module(module), name)


def _positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Value must be at least 1.")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Run and grade the two offline fixtures.")
    demo.add_argument("--output-dir", type=Path, required=True)
    generate = commands.add_parser("generate", help="Call a configured model and save raw output.")
    task_mode = generate.add_mutually_exclusive_group(required=True)
    task_mode.add_argument("--sample", action="store_true")
    task_mode.add_argument("--task-source", metavar="MODULE")
    generate.add_argument("--output-dir", type=Path, required=True)
    generate.add_argument("--attempts", type=_positive_int, default=3)
    generate.add_argument("--task-count", type=_positive_int, default=10)
    generate.add_argument("--start-seed", type=int, default=0)
    generate.add_argument("--n-classes", type=_positive_int, default=4)
    generate.add_argument("--temperature", type=float, default=0.7)
    generate.add_argument("--timeout", type=_positive_int, default=60)
    generate.add_argument("--ollama-json-schema", action="store_true",
                          help="Constrain the timetable response using Ollama structured outputs.")
    replay = commands.add_parser("grade", help="Grade or regrade an existing raw.jsonl.")
    replay.add_argument("--raw", type=Path, required=True)
    replay.add_argument("--output-dir", type=Path)
    verifier_mode = replay.add_mutually_exclusive_group(required=True)
    verifier_mode.add_argument("--verifier", metavar="MODULE:FUNCTION")
    verifier_mode.add_argument("--fixture-verifier", action="store_true")
    args = parser.parse_args(argv)

    if args.command == "demo":
        task, prompt, cases = _sample()
        raw = args.output_dir / "raw.jsonl"
        outputs = iter(json.dumps(case["output"]) for case in cases)
        collect(raw, [(task, prompt)], len(cases), lambda _: next(outputs),
                source="fixture", model=None, settings={})
        summary = grade(raw, args.output_dir, _fixture_verifier(task, cases), fixture_only=True)
    elif args.command == "generate":
        base_url = os.getenv("LAB_MODEL_BASE_URL")
        model = os.getenv("LAB_MODEL")
        if not base_url or not model:
            raise ValueError("Set LAB_MODEL_BASE_URL and LAB_MODEL before generating model output.")
        if not 0 <= args.temperature <= 2:
            raise ValueError("Temperature must be between 0 and 2.")
        client = ChatClient(base_url, model, api_key=os.getenv("LAB_MODEL_API_KEY"),
                            temperature=args.temperature, timeout=args.timeout)
        if args.sample:
            task, prompt, _ = _sample()
            tasks = [(task, prompt)]
        else:
            tasks = list(_generated_tasks(args))
        raw = args.output_dir / "raw.jsonl"
        succeeded, errors = collect(
            raw, tasks, args.attempts, client.generate, source="model", model=model,
            settings={"temperature": args.temperature, "timeout": args.timeout},
            ollama_json_schema=args.ollama_json_schema,
        )
        print(f"Saved {succeeded} model responses and {errors} errors to {raw}.")
        return
    else:
        if args.fixture_verifier:
            task, _, cases = _sample()
            verify = _fixture_verifier(task, cases)
        else:
            verify = _load_verifier(args.verifier)
        summary = grade(args.raw, args.output_dir or args.raw.parent, verify,
                        fixture_only=args.fixture_verifier)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ImportError, AttributeError) as exc:
        raise SystemExit(f"Error: {exc}") from None
