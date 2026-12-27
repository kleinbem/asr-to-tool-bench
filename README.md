# ASR-to-Tool-Bench

**Open benchmark & CLI for evaluating LLM tool-calling reliability on noisy Whisper/`buzz` ASR voice transcripts vs. clean text.**

Standard function-calling benchmarks (BFCL, Tau-bench) assume clean typed text. Real local voice-agent pipelines (`buzz` / Whisper → `goose` → `mesh-llm` / `llama.cpp` on NixOS) receive speech-to-text transcripts with:

- **Homophones:** *"get status"* (`git_status`), *"pie test"* (`pytest`), *"cube cuddle"* (`kubectl`), *"engine x"* (`nginx`)
- **Spoken punctuation & paths:** *"pie project dot toml"*, *"source slash main dot pie"*, *"tilde slash dot config"*
- **Split identifiers:** *"mesh hyphen l l m"*, *"light dot office underscore desk"*
- **CLI flags & numbers:** *"dash dash all"*, *"eighty eighty"*, *"fifteen minutes"*
- **Hesitation fillers & no-tool distractors:** ensuring the model still executes valid JSON tool calls *and* doesn't hallucinate tools on conceptual questions.

`asr-to-tool-bench` pairs **36 deterministic scenarios** across matched `clean` and `asr` prompts (**72 total evaluations**) and works against **any OpenAI-compatible `/v1/chat/completions` endpoint**.

## Quickstart

Run against any local `llama-server`, `mesh-llm`, `ollama`, or `vLLM` endpoint:

```bash
nix run github:kleinbem/asr-to-tool-bench -- run \
  --base-url http://127.0.0.1:8080/v1 \
  --model Qwen3-4B-IQ4_XS
```

Or with Python (`>=3.11`, zero mandatory dependencies):

```bash
pip install git+https://github.com/kleinbem/asr-to-tool-bench
asr-to-tool-bench run --base-url http://127.0.0.1:11434/v1 --model qwen3:4b
```

Benchmark multiple local GGUFs automatically (spawns `llama-server --jinja --reasoning off` per model):

```bash
asr-to-tool-bench bench-gguf \
  --gguf "Qwen3-4B:IQ4_XS:/path/to/Qwen3-4B-IQ4_XS.gguf" \
  --gguf "Qwen3-4B:IQ3_M:/path/to/Qwen3-4B-IQ3_M.gguf" \
  --out results.json
```

## Hugging Face & Related Fleet Work

- **Dataset:** [`kleinbem/asr-to-tool-bench`](https://huggingface.co/datasets/kleinbem/asr-to-tool-bench)
- **Leaderboard Space:** [`kleinbem/asr-to-tool-bench`](https://huggingface.co/spaces/kleinbem/asr-to-tool-bench)
- **Edge Quantization & Orin Power Telemetry:** [`kleinbem/hf-bench`](https://github.com/kleinbem/hf-bench) · [`kleinbem/edge-llm-pareto`](https://huggingface.co/spaces/kleinbem/edge-llm-pareto)
