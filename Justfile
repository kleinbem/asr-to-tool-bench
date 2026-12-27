default:
    @just --list

test:
    PYTHONPATH=python python3 -m unittest discover -s python/tests -v

check:
    nix flake check -L path:.

fmt:
    nix fmt

space-dev:
    npm run dev
