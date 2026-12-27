"""OpenAI-compatible runner and local llama-server / mesh-llm benchmark harness."""

import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from asr_to_tool_bench.tasks import SCENARIOS, TOOL_SCHEMAS, EvalScenario
from asr_to_tool_bench.verifier import verify_response

SYSTEM_PROMPT = (
    "You are an edge developer assistant. When the user's request asks for an action or system "
    "lookup covered by the provided tools, call the single best tool with exact JSON arguments. "
    "Note that user inputs may come from speech-to-text (Whisper/ASR) and contain spoken punctuation "
    "('dot', 'slash', 'dash', 'underscore') or homophones. Normalize technical identifiers cleanly. "
    "If the user asks a conceptual question or explicitly says not to run commands, reply in plain text "
    "without calling any tool."
)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _post_chat_completion(
    base_url: str,
    model: str,
    prompt: str,
    tools: list[dict[str, Any]],
    *,
    api_key: str,
    timeout_sec: float,
) -> tuple[dict[str, Any], float]:
    url = base_url.rstrip("/") + "/chat/completions"
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Unsupported inference endpoint URL: {url!r}")
    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 512,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "tools": tools,
        "tool_choice": "auto",
    }
    req = urllib.request.Request(  # noqa: S310  # scheme validated to http/https above
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:  # noqa: S310  # scheme validated to http/https above
        body = json.loads(resp.read().decode("utf-8"))
    latency_ms = (time.perf_counter() - t0) * 1000.0
    choice = (body.get("choices") or [{}])[0]
    return choice.get("message") or {}, latency_ms


def summarize_results(
    model_label: str,
    quant_label: str,
    backend: str,
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute aggregate Clean vs. ASR accuracy, drop, distractor FPR, and phenomenon breakdown."""
    clean_tool = [r for r in records if r["modality"] == "clean" and r["expect_tool"]]
    asr_tool = [r for r in records if r["modality"] == "asr" and r["expect_tool"]]
    clean_all = [r for r in records if r["modality"] == "clean"]
    asr_all = [r for r in records if r["modality"] == "asr"]
    distractors = [r for r in records if not r["expect_tool"]]

    def _rate(items: list[dict[str, Any]]) -> float:
        return round(
            100.0 * sum(1 for x in items if x["passed"]) / max(1, len(items)), 2
        )

    clean_tool_acc = _rate(clean_tool)
    asr_tool_acc = _rate(asr_tool)
    hallucinated = sum(1 for r in distractors if r["status"] == "hallucinated_call")
    distractor_fpr = round(100.0 * hallucinated / max(1, len(distractors)), 2)
    mean_latency = round(
        sum(r["latency_ms"] for r in records) / max(1, len(records)), 1
    )

    by_phenom: dict[str, dict[str, float]] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        grouped[r["phenomenon"]].append(r)
    for phenom, items in sorted(grouped.items()):
        c_items = [x for x in items if x["modality"] == "clean"]
        a_items = [x for x in items if x["modality"] == "asr"]
        by_phenom[phenom] = {
            "clean_acc": _rate(c_items),
            "asr_acc": _rate(a_items),
        }

    status_counts: dict[str, int] = defaultdict(int)
    for r in records:
        status_counts[r["status"]] += 1

    return {
        "model": model_label,
        "quant": quant_label,
        "backend": backend,
        "total_evals": len(records),
        "clean_tool_acc": clean_tool_acc,
        "asr_tool_acc": asr_tool_acc,
        "asr_drop_pct": round(clean_tool_acc - asr_tool_acc, 2),
        "clean_overall_acc": _rate(clean_all),
        "asr_overall_acc": _rate(asr_all),
        "distractor_fpr": distractor_fpr,
        "mean_latency_ms": mean_latency,
        "by_phenomenon": by_phenom,
        "status_counts": dict(sorted(status_counts.items())),
    }


def run_endpoint_eval(
    *,
    base_url: str,
    model: str,
    model_label: str | None = None,
    quant_label: str = "unknown",
    backend: str = "openai-compat",
    api_key: str | None = None,
    timeout_sec: float = 90.0,
    scenarios: tuple[EvalScenario, ...] = SCENARIOS,
) -> dict[str, Any]:
    """Run all paired Clean + ASR scenarios against an OpenAI-compatible /v1 endpoint."""
    key = api_key or os.environ.get("OPENAI_API_KEY") or "local"
    label = model_label or model
    records: list[dict[str, Any]] = []

    for sc in scenarios:
        tools = [TOOL_SCHEMAS[name] for name in sc.tool_names]
        for modality, prompt in (("clean", sc.clean_prompt), ("asr", sc.asr_prompt)):
            try:
                msg, latency_ms = _post_chat_completion(
                    base_url,
                    model,
                    prompt,
                    tools,
                    api_key=key,
                    timeout_sec=timeout_sec,
                )
                verdict = verify_response(sc, msg)
                raw_calls = msg.get("tool_calls") or []
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                verdict = None
                latency_ms = 0.0
                raw_calls = []
                records.append(
                    {
                        "task_id": f"{sc.scenario_id}__{modality}",
                        "scenario_id": sc.scenario_id,
                        "modality": modality,
                        "phenomenon": sc.phenomenon,
                        "expect_tool": sc.expect_tool,
                        "prompt": prompt,
                        "passed": False,
                        "status": "request_error",
                        "actual_tool": None,
                        "actual_args": None,
                        "detail": str(exc),
                        "latency_ms": latency_ms,
                        "raw_tool_calls": raw_calls,
                    }
                )
                continue

            records.append(
                {
                    "task_id": f"{sc.scenario_id}__{modality}",
                    "scenario_id": sc.scenario_id,
                    "modality": modality,
                    "phenomenon": sc.phenomenon,
                    "expect_tool": sc.expect_tool,
                    "prompt": prompt,
                    "passed": verdict.passed,
                    "status": verdict.status,
                    "actual_tool": verdict.actual_tool,
                    "actual_args": verdict.actual_args,
                    "detail": verdict.detail,
                    "latency_ms": round(latency_ms, 1),
                    "raw_tool_calls": raw_calls,
                }
            )

    summary = summarize_results(label, quant_label, backend, records)
    return {"summary": summary, "records": records}


@contextmanager
def launch_llama_server(
    gguf_path: Path,
    *,
    ctx_size: int = 4096,
    threads: int | None = None,
    startup_timeout_sec: float = 120.0,
) -> Iterator[str]:
    """Start llama-server with --jinja tool calling on a free localhost port."""
    port = _find_free_port()
    cmd = [
        "llama-server",
        "-m",
        str(gguf_path),
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--ctx-size",
        str(ctx_size),
        "--jinja",
        "--reasoning",
        "off",
    ]
    if threads is not None:
        cmd.extend(["--threads", str(threads)])

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}/v1"
    health_url = f"http://127.0.0.1:{port}/health"
    deadline = time.monotonic() + startup_timeout_sec
    try:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                err = proc.stderr.read() if proc.stderr else ""
                raise RuntimeError(
                    f"llama-server exited early ({proc.returncode}): {err[-500:]}"
                )
            try:
                with urllib.request.urlopen(health_url, timeout=2.0) as resp:
                    if resp.status == 200:
                        break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.5)
        else:
            raise TimeoutError(
                f"llama-server did not become healthy within {startup_timeout_sec}s"
            )
        yield base_url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
