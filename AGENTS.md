# Qwen Local

## Purpose

Manage local GGUF downloads, native llama.cpp lifecycle and streaming chat. Python 3.15 and uv provide a shell-independent CLI on macOS, Windows and Linux. Native inference belongs to llama.cpp. The small model is the first smoke-test target; preserve the existing qwen4 storage layout.

## Architecture

Keep the entrypoint minimal and put the application package in `app/`. Separate model manifests, downloads, settings, process ownership, runtime flags, HTTP and benchmarks. See [architecture](docs/architecture.md). Profiles live in `config/profiles.toml`. Keep one CLI command per useful operation; do not introduce aliases or mutate the process environment to pass options. Make only wraps the same CLI and synchronizes dependencies. The Mac memory guard and automatic selection require native macOS telemetry. Windows process inspection and shutdown use PowerShell. Never signal a PID without checking ownership. Keep the unauthenticated endpoint on loopback.

## Development

Use `uv sync --locked`, `uv run main.py format`, `uv run main.py check`, and `uv run main.py smoke --gpu-layers 0`. Do not require GNU Make on Windows. Keep all source, comments and documentation in English. Use one class per named file, empty `__init__.py`, explicit imports, no `TYPE_CHECKING`, one-line calls and Ruff width 320. Follow the owner's [skills](https://github.com/paulocoutinhox/skills).

## Delivery

Version `KANBAN.md` at the owner's request. Update cards with actual evidence. Use one reviewed commit and one non-forced push to main per delivery. Validate once per push using only Python 3.15 on macOS, Windows and Linux. Changes limited to `extras/` must not trigger the workflow; mixed changes still trigger it. Keep `extras/` out of application lint and formatting. Cancel obsolete runs within the concurrency group. Never push intermediate experiments. Do not claim native hardware verification from mocks or offline CI. Keep weights, logs, environments, outputs and caches out of Git. Do not publish releases or rewrite history without explicit authorization.
