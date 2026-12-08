# Architecture

The native runtime owns inference and Metal. Python owns configuration, model storage, lifecycle and orchestration. Make provides task names, and uv provides the locked Python environment. No Python runtime dependencies are needed.

## Modules

| File | Responsibility |
| --- | --- |
| `main.py` | Minimal entrypoint. |
| `qwen_local/cli.py` | Parse tasks and own operation locks. |
| `config/profiles.toml` | Named profile values and shared defaults. |
| `qwen_local/settings.py` | Merge and validate configuration. |
| `qwen_local/profiles.py` | Load profiles and validate persisted auto selection. |
| `qwen_local/hardware.py` | Read hardware, pressure and swap telemetry. |
| `qwen_local/guard.py` | Watch one owned native server and request termination on critical pressure. |
| `qwen_local/benchmark.py` | Native completion measurements, comparison and persisted selection. |
| `qwen_local/downloader.py` | Download/resume model shards and publish verified files. |
| `qwen_local/model_store.py` | Model repository, shard layout and manifest validation. |
| `qwen_local/runtime.py` | Native command arguments and runtime capability checks. |
| `qwen_local/server.py` | Start, readiness, status and stop. |
| `qwen_local/process_state.py` | Process identity and owned shutdown. |
| `qwen_local/local_http.py` | Direct loopback connections and health checks. |
| `qwen_local/inference.py` | Streaming chat, validation and output persistence. |
| `qwen_local/json_store.py` | Atomic JSON persistence. |
| `qwen_local/project_lock.py` | Nonblocking process locks. |
| `qwen_local/paths.py` | Project-local paths. |

## Ownership and flow

```text
Make + uv -> CLI -> Settings -> Runtime -> llama-server -> Metal
                |                |              |
                |                |              +-> guard (macOS)
                |                +-> models/<quant>/
                +-> Inference / Benchmark -> loopback HTTP
                +-> Download -> pinned manifest and GGUF shards
```

The server-operation lock serializes lifecycle operations, client requests and benchmark runs. A separate download lock serializes downloads and deep verification. The guard does not acquire the server lock: it checks the native PID and its recorded process identity, sends SIGTERM only to that process on sustained critical pressure, and never mutates state. It exits when the watched process disappears or identity changes. The CLI removes stale state under its own lock. Identity uses the process PID and OS-reported start time (second resolution), not mutable command-line text or process status. Failed process inspection is not treated as evidence that an existing process has exited. Stop the previous version's server before updating: older runtime state records used a different identity format.

The optimizer tries one server at a time; each trial releases the server in `finally`. Only a complete comparison with at least one eligible profile is persisted. The saved report is keyed by quantization and fingerprint of hardware/OS, runtime executable metadata, configuration and pinned model manifest. No model download happens when a profile is switched.

## Storage

- `models/<quant>/`: pinned manifest, model shards, and incomplete `.part` files.
- `.runtime/`: locks, server state, log and optimization report.
- `output/`: optional generated content.

These files are not tracked in Git. The model layout is unchanged from v0.3.0. Stop the previous server before replacing the project files, and preserve `models/`. Do not carry old server state into a new directory.
