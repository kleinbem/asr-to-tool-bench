# AGENTS.md

Repo-local guidance for `kleinbem/asr-to-tool-bench`. Read `../AGENTS.md` (fleet root) first.

## What this repo is

Open benchmark, CLI, Parquet dataset, and SvelteKit Static Space for evaluating LLM
tool-calling reliability on noisy Whisper/`buzz` ASR voice transcripts vs. clean text,
with first-class NixOS, `goose`, and `mesh-llm` support.

## Layout

- `python/asr_to_tool_bench/` — Python CLI (`tasks.py`, `verifier.py`, `runner.py`, `export.py`, `cli.py`)
- `python/tests/` — deterministic unit tests (no network or live LLM required)
- `nix/` — Nix derivations (`cli.nix`, `space.nix`)
- `src/` + `static/` — Svelte 5 + Tailwind CSS 4 Static Space leaderboard
- `.github/workflows/` — `ci.yaml` and `fleet-lint.yaml`

## Dev & test commands

```bash
nix flake check -L path:.
nix build .#space
PYTHONPATH=python python3 -m unittest discover -s python/tests -v
```
