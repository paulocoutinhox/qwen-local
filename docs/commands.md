# Commands

Run from the repository root after installing uv and llama.cpp as described in the [README](../README.md). Synchronize with `uv sync --locked`. No Make or Bash installation is required on Windows.

| Task (after uv run main.py) | Behavior |
| --- | --- |
| No task or `--help` | Show CLI help. |
| `smoke` | Download the small model, generate a sample and stop an owned server. |
| `download` | Download/resume selected model and verify new files. |
| `verify` | Recalculate SHA-256 checksums. |
| `start` / `stop` / `restart` | Manage owned server. |
| `status` / `logs` | Inspect health, configuration and log. |
| `run` | Stream chat with matching active settings. |
| `demo` | Start, stream and stop if started by demo. |
| `command` | Print native server command without launching it. |
| `doctor` | Diagnose runtime, hardware and memory. |
| `profiles` / `monitor` | Print profiles or monitor resources. |
| `benchmark` | Measure one selected profile. |
| `optimize` | Compare profiles, print measurements and save the selection (macOS). |
| `format` / `lint` / `test` / `check` | Development checks. |
| `clean` | Remove local Python and Ruff caches; preserve weights, logs, outputs and environment. |

## Options

`--model small|qwen4`, `--profile eco|balanced|performance|maximum|auto`, `--gpu-layers N`, `--quant NAME`, `--port N`, `--prompt TEXT`, `--output PATH`. Explicit options override corresponding environment variables. See [configuration](configuration.md).

```bash
uv run main.py smoke --gpu-layers 0
uv run main.py start --model small --profile eco
uv run main.py run --model small --profile eco --prompt "Implement a C++ queue." --output output/queue.md
uv run main.py stop
```

Existing outputs are never overwritten. Invalid prompts and existing output paths are rejected before smoke downloads or model startup. Restart checks the target port, runtime and model files before stopping an existing server; a subsequent native startup failure can still leave it stopped. Stop the server before benchmarking or updating. Do not send other client requests during benchmarks. `run` requires matching settings. `smoke` selects the small model and eco unless a different profile is explicitly supplied.

`make setup` synchronizes uv; native installation is platform-specific. Other Make targets wrap the CLI without extra behavior. The optimizer prints its measurements and saves `.runtime/optimization.json`; read that file directly for historical results.
