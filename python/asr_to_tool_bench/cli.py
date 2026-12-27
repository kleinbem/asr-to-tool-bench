"""CLI entrypoint for asr-to-tool-bench."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from asr_to_tool_bench.export import export_dataset, publish_to_hub
from asr_to_tool_bench.runner import launch_llama_server, run_endpoint_eval
from asr_to_tool_bench.tasks import SCENARIOS


def _print_summary_table(summaries: list[dict[str, Any]]) -> None:
    header = (
        f"{'Model':<26} {'Quant':<12} {'Clean%':>7} {'ASR%':>7} "
        f"{'Drop':>7} {'FPR%':>6} {'Lat(ms)':>8}"
    )
    print(header)
    print("-" * len(header))
    for s in summaries:
        print(
            f"{s['model']:<26} {s['quant']:<12} "
            f"{s['clean_tool_acc']:>6.1f}% {s['asr_tool_acc']:>6.1f}% "
            f"{s['asr_drop_pct']:>+6.1f}% {s['distractor_fpr']:>5.1f}% "
            f"{s['mean_latency_ms']:>8.1f}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="asr-to-tool-bench",
        description="Benchmark LLM tool-calling reliability on Whisper/ASR transcripts vs. clean text.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-tasks", help="Print summary of paired benchmark scenarios.")

    p_run = sub.add_parser("run", help="Evaluate any OpenAI-compatible /v1 endpoint.")
    p_run.add_argument(
        "--base-url",
        required=True,
        help="OpenAI-compatible base URL (e.g. http://127.0.0.1:8080/v1)",
    )
    p_run.add_argument(
        "--model", required=True, help="Model name sent to /chat/completions"
    )
    p_run.add_argument("--label", help="Display label for the model")
    p_run.add_argument(
        "--quant", default="api", help="Quantization label (e.g. IQ4_XS, Q4_K_M, fp16)"
    )
    p_run.add_argument(
        "--backend",
        default="openai-compat",
        help="Backend label (e.g. mesh-llm, llama-server, ollama)",
    )
    p_run.add_argument(
        "--api-key", help="Bearer token (defaults to OPENAI_API_KEY or 'local')"
    )
    p_run.add_argument("--timeout", type=float, default=90.0)
    p_run.add_argument("--out", type=Path, help="Optional JSON output file")

    p_gguf = sub.add_parser(
        "bench-gguf",
        help="Spawn llama-server for one or more local GGUFs and evaluate all.",
    )
    p_gguf.add_argument(
        "--gguf",
        action="append",
        required=True,
        help="Spec: model_label:quant_label:/path/to/model.gguf",
    )
    p_gguf.add_argument("--ctx-size", type=int, default=4096)
    p_gguf.add_argument("--threads", type=int, default=None)
    p_gguf.add_argument(
        "--out", type=Path, required=True, help="JSON file to store all runs"
    )

    p_exp = sub.add_parser(
        "export",
        help="Export Parquet dataset + Space benchmarks.json from a bench-gguf JSON file.",
    )
    p_exp.add_argument("--results", type=Path, required=True)
    p_exp.add_argument("--out-dir", type=Path, default=Path(".cache/hf-export"))
    p_exp.add_argument("--repo-root", type=Path, default=Path("."))

    p_pub = sub.add_parser(
        "publish", help="Publish dataset and Static Space to Hugging Face."
    )
    p_pub.add_argument("--results", type=Path, required=True)
    p_pub.add_argument("--out-dir", type=Path, default=Path(".cache/hf-export"))
    p_pub.add_argument("--repo-root", type=Path, default=Path("."))
    p_pub.add_argument("--space-build", type=Path, default=None)

    args = parser.parse_args(argv)

    if args.cmd == "list-tasks":
        print(
            f"Scenarios: {len(SCENARIOS)} ({len(SCENARIOS) * 2} paired clean+asr prompts)"
        )
        for sc in SCENARIOS:
            print(
                f"  - {sc.scenario_id} [{sc.phenomenon}] expect_tool={sc.expect_tool}"
            )
        return 0

    if args.cmd == "run":
        result = run_endpoint_eval(
            base_url=args.base_url,
            model=args.model,
            model_label=args.label,
            quant_label=args.quant,
            backend=args.backend,
            api_key=args.api_key,
            timeout_sec=args.timeout,
        )
        _print_summary_table([result["summary"]])
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 0

    if args.cmd == "bench-gguf":
        runs: list[dict[str, Any]] = []
        for spec in args.gguf:
            parts = spec.split(":", 2)
            if len(parts) != 3:
                print(
                    f"Invalid --gguf spec {spec!r}; expected model:quant:/path",
                    file=sys.stderr,
                )
                return 2
            model_label, quant_label, gguf_str = parts
            gguf_path = Path(gguf_str)
            print(f"Benchmarking {model_label} [{quant_label}] ({gguf_path.name})...")
            with launch_llama_server(
                gguf_path, ctx_size=args.ctx_size, threads=args.threads
            ) as base_url:
                run_res = run_endpoint_eval(
                    base_url=base_url,
                    model=gguf_path.name,
                    model_label=model_label,
                    quant_label=quant_label,
                    backend="llama-server",
                )
            runs.append(run_res)
            _print_summary_table([run_res["summary"]])
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")
        print("\n=== Overall Summary ===")
        _print_summary_table([r["summary"] for r in runs])
        return 0

    if args.cmd == "export":
        runs = json.loads(args.results.read_text(encoding="utf-8"))
        out_dir = export_dataset(runs, args.out_dir, args.repo_root)
        print(f"Exported dataset & Space JSON to {out_dir}")
        return 0

    if args.cmd == "publish":
        runs = json.loads(args.results.read_text(encoding="utf-8"))
        out_dir = export_dataset(runs, args.out_dir, args.repo_root)
        publish_to_hub(out_dir, args.space_build)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
