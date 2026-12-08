# Qwen Local

## Purpose and capabilities

Qwen Local downloads and runs quantized Qwen GGUF weights for local code generation on Apple Silicon. It offers Make tasks, a Python CLI, a persistent local server and a one-shot demo that releases its owned server. It does not implement an autonomous coding agent or execute generated code.

## Architecture and repository map

`main.py` forwards to `qwen_local/cli.py`. The package separates settings, model storage, downloads, server lifecycle, process identity, runtime flags, local HTTP, streaming inference and diagnostics. Named execution profiles live in `config/profiles.toml`; never duplicate their settings in Make. The optimizer saves only measured, eligible results and the macOS guard watches only the owned native process. See [architecture](docs/architecture.md) for the exact module map. The CLI owns the nonblocking server operation lock. Downloads and verification share a separate nonblocking model lock. A demo stops only its own server. The download manifest and shard files live in `models/`. Local runtime state and logs live in `.runtime/`. Tests live in `tests/`.

## Development commands

Use `make setup` for the native tools and locked Python environment. Use `make download`, `make verify`, `make start`, `make run`, `make stop` and `make demo` for the workflow. Use `make format`, `make lint`, `make test` and `make check` for validation. `make doctor` inspects the local native runtime. Use `make command` to print native arguments without launching a server. Use `make profiles`, `make benchmark`, `make optimize`, `make performance` and `make monitor` for performance work; benchmark results must never be fabricated. All commands are described in [commands](docs/commands.md).

## Code standards

Use Python 3.15 and uv. Keep source code and comments in English. Use one class per named module, completely empty `__init__.py` files, explicit imports and meaningful names. Do not use `TYPE_CHECKING`. Separate validation, calculations and I/O with blank lines. Keep calls, signatures and string literals on one line. Ruff configuration in `pyproject.toml` uses line width 320, no magic trailing comma and no isort trailing-comma split. Keep native processing in llama.cpp and avoid adding unused abstractions. See the owner's [skills](https://github.com/paulocoutinhox/skills).

## Validation and delivery

Run `make check` where Ruff can be installed. Test affected lifecycle paths and check the real native runtime on Apple Silicon. Keep generated weights, state, outputs and caches out of version control. `KANBAN.md` is versioned at the owner's request. Keep it current with evidence-based card transitions. Deliver each task with one reviewed commit and one non-forced push to `main`. The Validate workflow runs once per push to `main`, uses only Python 3.15 and cancels obsolete runs in its concurrency group. Do not create intermediate commits or reruns as a substitute for local verification. Never publish a release, create a remote or commit on behalf of the owner without authorization. Do not claim hardware validation from offline mocks.
