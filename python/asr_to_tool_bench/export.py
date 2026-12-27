"""Export Parquet dataset, Hugging Face cards, Space JSON, and publish to Hub."""

import json
from pathlib import Path
from typing import Any

from asr_to_tool_bench.tasks import build_prompt_records

DATASET_REPO = "kleinbem/asr-to-tool-bench"
SPACE_REPO = "kleinbem/asr-to-tool-bench"


def write_space_json(runs: list[dict[str, Any]], out_path: Path) -> None:
    """Write aggregated summaries + interesting failure traces for the SvelteKit Static Space."""
    summaries = [r["summary"] for r in runs]
    traces: list[dict[str, Any]] = []
    for run in runs:
        s = run["summary"]
        for rec in run["records"]:
            if not rec["passed"] or rec["modality"] == "asr":
                traces.append(
                    {
                        "model": s["model"],
                        "quant": s["quant"],
                        "scenario_id": rec["scenario_id"],
                        "modality": rec["modality"],
                        "phenomenon": rec["phenomenon"],
                        "prompt": rec["prompt"],
                        "passed": rec["passed"],
                        "status": rec["status"],
                        "actual_tool": rec["actual_tool"],
                        "actual_args": rec["actual_args"],
                        "detail": rec["detail"],
                        "latency_ms": rec["latency_ms"],
                    }
                )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "summaries": summaries,
        "traces": traces[:500],
    }
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def export_dataset(runs: list[dict[str, Any]], out_dir: Path, repo_root: Path) -> Path:
    """Export tasks + benchmark results to Parquet + Hugging Face Dataset README."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    task_rows = []
    for rec in build_prompt_records():
        task_rows.append(
            {
                "task_id": rec["task_id"],
                "scenario_id": rec["scenario_id"],
                "modality": rec["modality"],
                "phenomenon": rec["phenomenon"],
                "prompt": rec["prompt"],
                "tools_json": json.dumps(rec["tools"]),
                "expect_tool": rec["expect_tool"],
                "expected_tool": rec["expected_tool"] or "",
                "expected_args_json": json.dumps(rec["expected_args"]),
            }
        )
    pq.write_table(pa.Table.from_pylist(task_rows), data_dir / "tasks.parquet")

    if runs:
        summary_rows = []
        for run in runs:
            s = run["summary"]
            summary_rows.append(
                {
                    "model": s["model"],
                    "quant": s["quant"],
                    "backend": s["backend"],
                    "total_evals": s["total_evals"],
                    "clean_tool_acc": s["clean_tool_acc"],
                    "asr_tool_acc": s["asr_tool_acc"],
                    "asr_drop_pct": s["asr_drop_pct"],
                    "clean_overall_acc": s["clean_overall_acc"],
                    "asr_overall_acc": s["asr_overall_acc"],
                    "distractor_fpr": s["distractor_fpr"],
                    "mean_latency_ms": s["mean_latency_ms"],
                    "by_phenomenon_json": json.dumps(s["by_phenomenon"]),
                }
            )
        pq.write_table(pa.Table.from_pylist(summary_rows), data_dir / "results.parquet")

        write_space_json(runs, repo_root / "static" / "data" / "benchmarks.json")

    readme = """---
license: mit
task_categories:
  - text-generation
language:
  - en
tags:
  - tool-calling
  - function-calling
  - asr
  - whisper
  - quantization
  - mcp
  - goose
  - mesh-llm
  - edge-ai
pretty_name: ASR-to-Tool-Bench
---

# ASR-to-Tool-Bench

**Paired Clean-Text vs. Noisy Whisper/ASR Tool-Calling Benchmark for Local & Edge LLMs.**

Standard function-calling benchmarks (BFCL, Tau-bench) assume clean typed text. Real voice agents
(`buzz` / Whisper -> `goose` -> `mesh-llm` / `llama.cpp`) receive ASR transcripts with homophones
(*"get status"*, *"cube cuddle"*, *"engine x"*), spoken punctuation (*"pie project dot toml"*),
split identifiers (*"mesh hyphen l l m"*), and hesitation fillers.

`asr-to-tool-bench` pairs **36 deterministic developer & edge-ops scenarios** across matched
`clean` and `asr` prompts (**72 total evaluations**, including no-tool negative distractors) and
evaluates any OpenAI-compatible `/v1/chat/completions` endpoint.

## Quickstart (Run on Your Own Model)

```bash
nix run github:kleinbem/asr-to-tool-bench -- run \\
  --base-url http://127.0.0.1:8080/v1 \\
  --model your-model-name
```

Or with Python:

```bash
pip install git+https://github.com/kleinbem/asr-to-tool-bench
asr-to-tool-bench run --base-url http://127.0.0.1:11434/v1 --model qwen3:4b
```

## Links

- **GitHub & CLI:** https://github.com/kleinbem/asr-to-tool-bench
- **Interactive Leaderboard Space:** https://huggingface.co/spaces/kleinbem/asr-to-tool-bench
- **Edge Quantization Telemetry:** https://huggingface.co/datasets/kleinbem/edge-llm-benchmarks
"""
    (out_dir / "README.md").write_text(readme, encoding="utf-8")
    return out_dir


def publish_to_hub(dataset_dir: Path, space_build: Path | None) -> None:
    from huggingface_hub import HfApi

    api = HfApi()
    print(f"Publishing Dataset -> https://huggingface.co/datasets/{DATASET_REPO}")
    api.create_repo(
        repo_id=DATASET_REPO, repo_type="dataset", private=False, exist_ok=True
    )
    api.upload_folder(
        repo_id=DATASET_REPO,
        repo_type="dataset",
        folder_path=str(dataset_dir),
        commit_message="feat(dataset): publish asr-to-tool-bench tasks & measured results",
    )

    if space_build is not None:
        print(f"Publishing Static Space -> https://huggingface.co/spaces/{SPACE_REPO}")
        api.create_repo(
            repo_id=SPACE_REPO,
            repo_type="space",
            space_sdk="static",
            private=False,
            exist_ok=True,
        )
        api.upload_folder(
            repo_id=SPACE_REPO,
            repo_type="space",
            folder_path=str(space_build),
            commit_message="feat(space): deploy asr-to-tool-bench interactive leaderboard",
        )
