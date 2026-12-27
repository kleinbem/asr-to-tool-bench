{
  description = "Open benchmark for LLM tool-calling reliability on noisy Whisper/ASR transcripts";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs =
    { self, nixpkgs }:
    let
      inherit (nixpkgs) lib;
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAllSystems = f: lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      formatter = forAllSystems (pkgs: pkgs.nixfmt-tree);

      packages = forAllSystems (
        pkgs:
        let
          space = pkgs.callPackage ./nix/space.nix { };
          asr-to-tool-bench = pkgs.callPackage ./nix/cli.nix { };
        in
        {
          inherit space asr-to-tool-bench;
          default = asr-to-tool-bench;
        }
      );

      checks = forAllSystems (
        pkgs:
        let
          inherit (self.packages.${pkgs.stdenv.hostPlatform.system}) space asr-to-tool-bench;
        in
        {
          default = asr-to-tool-bench;
          cli = asr-to-tool-bench.tests.unit;
          inherit space;
          smoke = space.tests.smoke;
        }
      );

      devShells = forAllSystems (
        pkgs:
        let
          inherit (self.packages.${pkgs.stdenv.hostPlatform.system}) asr-to-tool-bench;
        in
        {
          default = pkgs.mkShell {
            packages = [
              pkgs.nodejs
              pkgs.just
              asr-to-tool-bench
            ];
          };
        }
      );
    };
}
