import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from src.model_client import ChatClient, ModelCallError
from src.pipeline import collect, grade, main
from src.stats import summarize


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output_dir = Path(temp.name)
        self.raw = self.output_dir / "raw.jsonl"

    def test_demo_replays_both_expected_outcomes(self):
        main(["demo", "--output-dir", str(self.output_dir)])
        raw_before = self.raw.read_bytes()
        demo_rows = read_rows(self.output_dir / "judged.jsonl")
        self.assertEqual([r["status"] for r in demo_rows], ["PASS", "FAIL"])
        self.assertEqual(demo_rows[1]["reason_code"], "TEACHER_CONFLICT")
        self.assertEqual({r["source"] for r in demo_rows}, {"fixture"})
        self.assertEqual(len(read_rows(self.output_dir / "accepted.jsonl")), 1)
        self.assertEqual(len(read_rows(self.output_dir / "rejected.jsonl")), 1)
        stats = json.loads((self.output_dir / "stats.json").read_text(encoding="utf-8"))
        self.assertEqual(stats["by_source"]["fixture"]["pass_rate"], 0.5)
        self.assertNotIn("model", stats["by_source"])
        main(["grade", "--raw", str(self.raw), "--fixture-verifier"])
        self.assertEqual(self.raw.read_bytes(), raw_before)
        self.assertEqual(read_rows(self.output_dir / "judged.jsonl"), demo_rows)

    def test_model_collection_preserves_errors_empty_responses_and_raw(self):
        task = {"task_id": "t0", "seed": 0}
        responses = iter(["[]", ModelCallError("TIMEOUT", "Request timed out"), ""])

        def generate(_prompt):
            response = next(responses)
            if isinstance(response, Exception):
                raise response
            return response

        collect(self.raw, [(task, "prompt")], 3, generate,
                source="model", model="test-model", settings={"temperature": 0.7})
        rows = read_rows(self.raw)
        self.assertEqual(len({r["run_id"] for r in rows}), 3)
        self.assertEqual([(r["status"], r["raw_output"]) for r in rows],
                         [("OK", "[]"), ("ERROR", None), ("OK", "")])
        self.assertEqual(rows[0]["task"], task)
        self.assertEqual(rows[0]["prompt"], "prompt")
        self.assertEqual(rows[1]["reason_code"], "TIMEOUT")

        def verifier(seen_task, response):
            self.assertEqual(seen_task, task)
            return {"passed": bool(response),
                    "reason_code": "OK" if response else "INVALID_OUTPUT",
                    "reason": "test verdict", "verifier_version": "test-v1"}

        raw_before = self.raw.read_bytes()
        stats = grade(self.raw, self.output_dir, verifier)
        self.assertEqual(stats["by_source"]["model"],
                         {"attempts": 3, "passed": 1, "failed": 1, "errors": 1,
                          "accepted": 1, "pass_rate": 0.5})
        self.assertEqual(self.raw.read_bytes(), raw_before)
        self.assertEqual([r["status"] for r in read_rows(self.output_dir / "judged.jsonl")],
                         ["PASS", "ERROR", "FAIL"])
        with self.assertRaises(FileExistsError):
            collect(self.raw, [(task, "prompt")], 1, generate,
                    source="model", model="test-model", settings={})
        self.assertEqual(self.raw.read_bytes(), raw_before)

    def test_error_only_has_no_pass_rate_and_duplicates_are_rejected(self):
        row = {"run_id": "a", "source": "model", "status": "ERROR",
               "reason_code": "TIMEOUT"}
        self.assertIsNone(summarize([row])["by_source"]["model"]["pass_rate"])
        with self.assertRaisesRegex(ValueError, "run_id"):
            summarize([row, row])

    def test_fixture_verifier_refuses_actual_model_data(self):
        collect(self.raw, [({"task_id": "t0"}, "prompt")], 1, lambda _: "[]",
                source="model", model="test-model", settings={})
        with self.assertRaisesRegex(ValueError, "fixture"):
            main(["grade", "--raw", str(self.raw), "--fixture-verifier"])
        self.assertFalse((self.output_dir / "judged.jsonl").exists())

    @patch.dict(os.environ, {"LAB_MODEL_BASE_URL": "http://localhost:11434/v1",
                             "LAB_MODEL": "gemma3:4b"})
    @patch("src.model_client.urlopen")
    def test_ollama_schema_cli_sends_task_constraints_and_preserves_raw(self, urlopen):
        original = " [\n] "
        urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(
            {"choices": [{"message": {"content": original}}]}
        ).encode()
        main(["generate", "--sample", "--attempts", "1", "--ollama-json-schema",
              "--output-dir", str(self.output_dir)])

        request = json.loads(urlopen.call_args.args[0].data)
        response_format = request["response_format"]
        self.assertEqual(response_format["type"], "json_schema")
        schema = response_format["json_schema"]["schema"]
        self.assertEqual(schema["type"], "array")
        self.assertEqual((schema["minItems"], schema["maxItems"]), (4, 4))
        self.assertEqual([s["properties"]["class_id"]["const"] for s in schema["prefixItems"]],
                         ["TOAN", "LY", "TIN", "HOA"])
        self.assertEqual(schema["prefixItems"][0]["properties"]["room_id"]["enum"], ["P101", "P102"])
        self.assertEqual(schema["prefixItems"][0]["properties"]["slot_id"]["enum"],
                         ["08:00", "10:00", "13:00"])
        row, = read_rows(self.raw)
        self.assertEqual(row["settings"]["json_schema"], schema)
        self.assertEqual(row["raw_output"], original)


class ChatClientTests(unittest.TestCase):
    @patch("src.model_client.urlopen")
    def test_chat_request_preserves_response_text(self, urlopen):
        urlopen.return_value.__enter__.return_value.read.return_value = (
            b'{"choices":[{"message":{"content":"  []  "}}]}'
        )
        client = ChatClient("http://localhost:11434/v1", "test-model", api_key="test")
        self.assertEqual(client.generate("demo"), "  []  ")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:11434/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer test")
        body = json.loads(request.data)
        self.assertEqual(body["messages"], [{"role": "user", "content": "demo"}])
        self.assertNotIn("response_format", body)

    @patch("src.model_client.urlopen")
    def test_http_failure_exposes_status_without_response_body(self, urlopen):
        urlopen.side_effect = HTTPError("http://localhost", 429, "rate limited", {}, None)
        client = ChatClient("http://localhost/v1", "test-model")
        with self.assertRaises(ModelCallError) as exc:
            client.generate("demo")
        self.assertEqual(exc.exception.code, "HTTP_429")

    def test_missing_model_config_is_rejected(self):
        with patch.dict(os.environ, clear=True):
            with self.assertRaisesRegex(ValueError, "LAB_MODEL"):
                main(["generate", "--sample", "--output-dir", "unused"])
