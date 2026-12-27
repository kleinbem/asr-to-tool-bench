# Architecture — asr-to-tool-bench

```mermaid
flowchart LR
  Schemas["python/asr_to_tool_bench/schemas.py"] --> Tasks["python/asr_to_tool_bench/tasks.py"]
  Tasks --> Runner["python/asr_to_tool_bench/runner.py"]
  Runner --> Verifier["python/asr_to_tool_bench/verifier.py"]
  Verifier --> Export["python/asr_to_tool_bench/export.py"]
  Export --> Space["SvelteKit Space (src/routes/+page.svelte)"]
```

## Components

| Component | Purpose | Key Files |
|---|---|---|
| Tool Schemas & Tasks | OpenAI-compatible tool definitions and paired clean vs. ASR transcript evaluation scenarios. | `python/asr_to_tool_bench/schemas.py`, `python/asr_to_tool_bench/tasks.py` |
| Runner & Verifier | Executes prompts against OpenAI-compatible inference endpoints and grades tool selection + normalized arguments. | `python/asr_to_tool_bench/runner.py`, `python/asr_to_tool_bench/verifier.py`, `python/asr_to_tool_bench/cli.py` |
| Exporter & Web Space | Publishes scored JSON summaries consumed by the static SvelteKit leaderboard Space. | `python/asr_to_tool_bench/export.py`, `src/routes/+page.svelte`, `src/app.css`, `nix/space.nix` |
| Tests & Packaging | Python unit tests, Vitest setup, and Nix flake derivations. | `python/tests/test_asr_to_tool_bench.py`, `test/setup.ts`, `flake.nix`, `nix/cli.nix` |

## Invariants

1. **Paired evaluation:** Every scenario expands into both `clean` and `asr` modalities so ASR degradation deltas remain directly comparable.
2. **Pure schema/verifier core:** Tool schemas (`schemas.py`) and argument matchers (`verifier.py`) have zero network I/O and are tested deterministically in `python/tests/`.
