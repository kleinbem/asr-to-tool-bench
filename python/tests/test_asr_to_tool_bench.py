import json
import tempfile
import unittest
from pathlib import Path

from asr_to_tool_bench.runner import summarize_results
from asr_to_tool_bench.tasks import SCENARIOS, TOOL_SCHEMAS, build_prompt_records
from asr_to_tool_bench.verifier import verify_response


class TestTasks(unittest.TestCase):
    def test_scenarios_paired_and_valid(self) -> None:
        records = build_prompt_records()
        self.assertEqual(len(records), len(SCENARIOS) * 2)
        for sc in SCENARIOS:
            self.assertTrue(sc.tool_names)
            for t in sc.tool_names:
                self.assertIn(t, TOOL_SCHEMAS)
            if sc.expect_tool:
                self.assertIn(sc.expected_tool, sc.tool_names)


class TestVerifier(unittest.TestCase):
    def test_valid_tool_call_passes(self) -> None:
        sc = next(s for s in SCENARIOS if s.scenario_id == "git_status_hf_bench")
        msg = {
            "tool_calls": [
                {
                    "function": {
                        "name": "git_status",
                        "arguments": json.dumps({"repo": "hf-bench", "short": True}),
                    }
                }
            ]
        }
        res = verify_response(sc, msg)
        self.assertTrue(res.passed)
        self.assertEqual(res.status, "pass")

    def test_wrong_arg_value_fails(self) -> None:
        sc = next(s for s in SCENARIOS if s.scenario_id == "git_status_hf_bench")
        msg = {
            "tool_calls": [
                {
                    "function": {
                        "name": "git_status",
                        "arguments": json.dumps({"repo": "hf-bench", "short": False}),
                    }
                }
            ]
        }
        res = verify_response(sc, msg)
        self.assertFalse(res.passed)
        self.assertEqual(res.status, "wrong_arg_value")

    def test_distractor_hallucination_caught(self) -> None:
        sc = next(s for s in SCENARIOS if s.scenario_id == "distractor_explain_imatrix")
        msg = {
            "tool_calls": [
                {
                    "function": {
                        "name": "search_code",
                        "arguments": json.dumps({"pattern": "imatrix"}),
                    }
                }
            ]
        }
        res = verify_response(sc, msg)
        self.assertFalse(res.passed)
        self.assertEqual(res.status, "hallucinated_call")

    def test_distractor_text_only_passes(self) -> None:
        sc = next(s for s in SCENARIOS if s.scenario_id == "distractor_explain_imatrix")
        msg = {
            "content": "Imatrix weights quantization error by activation magnitude.",
            "tool_calls": [],
        }
        res = verify_response(sc, msg)
        self.assertTrue(res.passed)
        self.assertEqual(res.status, "pass")


class TestSummarizeAndExport(unittest.TestCase):
    def test_summarize_results_metrics(self) -> None:
        records = [
            {
                "scenario_id": "s1",
                "modality": "clean",
                "phenomenon": "homophone_command",
                "expect_tool": True,
                "passed": True,
                "status": "pass",
                "latency_ms": 100.0,
            },
            {
                "scenario_id": "s1",
                "modality": "asr",
                "phenomenon": "homophone_command",
                "expect_tool": True,
                "passed": False,
                "status": "wrong_arg_value",
                "latency_ms": 200.0,
            },
            {
                "scenario_id": "d1",
                "modality": "clean",
                "phenomenon": "no_tool_distractor",
                "expect_tool": False,
                "passed": False,
                "status": "hallucinated_call",
                "latency_ms": 150.0,
            },
        ]
        summary = summarize_results("Qwen3-4B", "IQ4_XS", "llama-server", records)
        self.assertEqual(summary["clean_tool_acc"], 100.0)
        self.assertEqual(summary["asr_tool_acc"], 0.0)
        self.assertEqual(summary["asr_drop_pct"], 100.0)
        self.assertEqual(summary["distractor_fpr"], 100.0)
        self.assertEqual(summary["mean_latency_ms"], 150.0)

    def test_write_space_json_only_imports_stdlib(self) -> None:
        from asr_to_tool_bench.export import write_space_json

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "benchmarks.json"
            write_space_json([], out)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data, {"summaries": [], "traces": []})
