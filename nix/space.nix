{
  lib,
  buildNpmPackage,
  nodejs,
  runCommand,
  caddy,
  curl,
  jq,
  writeText,
}:

let
  spaceReadme = writeText "hf-space-readme.md" ''
    ---
    title: ASR-to-Tool-Bench Leaderboard
    emoji: 🎙️
    colorFrom: emerald
    colorTo: blue
    sdk: static
    pinned: true
    license: mit
    short_description: Clean-text vs. noisy Whisper/ASR tool-calling accuracy across local GGUFs
    ---

    # ASR-to-Tool-Bench

    Evaluates how well local & edge LLMs (`Qwen3-4B`, `Qwen2.5-Coder-7B-Instruct`, and any OpenAI-compatible model via `mesh-llm` / `llama-server` / `ollama`) preserve strict JSON/MCP tool-calling accuracy when prompts come from noisy Whisper/`buzz` speech-to-text transcripts instead of clean typed text.

    - **Dataset**: [`kleinbem/asr-to-tool-bench`](https://huggingface.co/datasets/kleinbem/asr-to-tool-bench)
    - **CLI & Benchmark Source**: [`github.com/kleinbem/asr-to-tool-bench`](https://github.com/kleinbem/asr-to-tool-bench)
    - **Edge Quantization Telemetry**: [`kleinbem/edge-llm-pareto`](https://huggingface.co/spaces/kleinbem/edge-llm-pareto)
  '';
in
buildNpmPackage (finalAttrs: {
  pname = "asr-to-tool-bench-space";
  version = "0.1.0";

  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../package.json
      ../package-lock.json
      ../tsconfig.json
      ../vite.config.ts
      ../src
      ../static
      ../test
    ];
  };

  npmDepsHash = "sha256-QJh5p6k3SDdHkLc1XZhYjFqpAuK9M62maGy45DrHQek=";
  # no-link: standard buildNpmPackage option when unpacking git lockfile entries (@kleinbem/web-config).
  makeCacheWritable = true;

  strictDeps = true;
  __structuredAttrs = true;

  doCheck = true;

  checkPhase = ''
    runHook preCheck
    npm test
    npm run check
    runHook postCheck
  '';

  installPhase = ''
    runHook preInstall
    mkdir -p "$out"
    cp -r build/* "$out/"
    cp "${spaceReadme}" "$out/README.md"
    runHook postInstall
  '';

  doInstallCheck = true;

  installCheckPhase = ''
    runHook preInstallCheck

    for expected in index.html 200.html README.md data/benchmarks.json _app; do
      if [ ! -e "$out/$expected" ]; then
        echo "missing expected Space output: $expected" >&2
        exit 1
      fi
    done

    if grep -rn '/nix/store/' "$out"; then
      echo "unexpected /nix/store reference leaked into static Space bundle" >&2
      exit 1
    fi

    runHook postInstallCheck
  '';

  passthru.tests.smoke =
    runCommand "${finalAttrs.pname}-smoke-test"
      {
        nativeBuildInputs = [
          caddy
          curl
          jq
        ];
      }
      ''
        sock="$TMPDIR/caddy.sock"
        cat > Caddyfile <<EOF
        {
          admin off
          auto_https off
        }
        http:// {
          bind unix/$sock
          root * ${finalAttrs.finalPackage}
          try_files {path} /200.html
          file_server
        }
        EOF

        HOME="$TMPDIR" XDG_DATA_HOME="$TMPDIR" XDG_CONFIG_HOME="$TMPDIR" \
          caddy run --config Caddyfile >"$TMPDIR/caddy.log" 2>&1 &
        caddy_pid=$!
        trap 'kill "$caddy_pid" 2>/dev/null || true' EXIT

        ready=0
        for _ in $(seq 1 50); do
          if curl -fsS --unix-socket "$sock" http://localhost/ >/dev/null 2>&1; then
            ready=1
            break
          fi
          sleep 0.1
        done
        if [ "$ready" -ne 1 ]; then
          cat "$TMPDIR/caddy.log" >&2
          echo "caddy failed to start on $sock" >&2
          exit 1
        fi

        curl -fsS --unix-socket "$sock" http://localhost/ | grep -q "sveltekit"
        curl -fsS --unix-socket "$sock" http://localhost/data/benchmarks.json | jq -e '.summaries | type == "array"' >/dev/null

        touch "$out"
      '';

  meta = {
    description = "Interactive Whisper/ASR Tool-Calling Reliability Leaderboard";
    homepage = "https://github.com/kleinbem/asr-to-tool-bench";
    license = lib.licenses.mit;
    maintainers = [ lib.maintainers.kleinbem ];
    inherit (nodejs.meta) platforms;
  };
})
