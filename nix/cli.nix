{
  lib,
  stdenvNoCC,
  makeWrapper,
  python3,
  llama-cpp,
  runCommand,
}:

let
  pyEnv = python3.withPackages (ps: [
    ps.huggingface-hub
    ps.pyarrow
  ]);

  runtimeDeps = [
    llama-cpp
  ];
in
stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "asr-to-tool-bench";
  version = "0.1.0";

  src = lib.fileset.toSource {
    root = ../python;
    fileset = ../python;
  };

  nativeBuildInputs = [ makeWrapper ];

  installPhase = ''
    runHook preInstall

    mkdir -p "$out/lib/python" "$out/bin"
    cp -r asr_to_tool_bench "$out/lib/python/"

    makeWrapper "${pyEnv}/bin/python3" "$out/bin/asr-to-tool-bench" \
      --prefix PYTHONPATH : "$out/lib/python" \
      --prefix PATH : "${lib.makeBinPath runtimeDeps}:$out/bin" \
      --add-flags "-m asr_to_tool_bench.cli"

    runHook postInstall
  '';

  passthru.tests.unit =
    runCommand "${finalAttrs.pname}-unit-tests"
      {
        nativeBuildInputs = [ pyEnv ];
      }
      ''
        PYTHONPATH="${../python}" python3 -m unittest discover -s "${../python}/tests" -v
        "${finalAttrs.finalPackage}/bin/asr-to-tool-bench" --help >/dev/null
        touch "$out"
      '';

  meta = {
    description = "Open benchmark for LLM tool-calling reliability on noisy Whisper/ASR voice transcripts";
    homepage = "https://github.com/kleinbem/asr-to-tool-bench";
    license = lib.licenses.mit;
    maintainers = [ lib.maintainers.kleinbem ];
    mainProgram = "asr-to-tool-bench";
  };
})
