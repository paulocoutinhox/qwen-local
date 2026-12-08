# Architecture

The native runtime owns inference and device acceleration. Python owns configuration, model storage, lifecycle and orchestration. The CLI is common to all platforms; Make is optional and uv provides the locked environment. No Python runtime dependencies are needed.

## Modules

| File | Responsibility |
| --- | --- |
| `main.py` | Minimal entrypoint. |
| `app/cli.py` | Parse tasks, merge CLI overrides into a local mapping and own operation locks. |
| `config/profiles.toml` | Named profile values and shared defaults. |
| `app/settings.py` | Merge and validate configuration. |
| `app/profiles.py` | Load profiles and validate persisted auto selection. |
| `app/hardware.py` | Read hardware, pressure and swap telemetry for diagnostics, guard and benchmarks. |
| `app/guard.py` | Watch one owned native server and request termination on critical pressure. |
| `app/benchmark.py` | Native completion measurements, comparison and persisted selection. |
| `app/downloader.py` | Download/resume model shards and publish verified files. |
| `app/model_store.py` | Model repository, shard layout and manifest validation. |
| `app/runtime.py` | Native command arguments and runtime capability checks. |
| `app/server.py` | Start, readiness, status and stop. |
| `app/process_state.py` | Process identity and owned shutdown. |
| `app/local_http.py` | Direct loopback connections and health checks. |
| `app/inference.py` | Streaming chat, validation and output persistence. |
| `app/json_store.py` | Atomic JSON persistence. |
| `app/project_lock.py` | Nonblocking process locks. |
| `app/paths.py` | Project-local paths. |

## Ownership and flow

```text
uv -> CLI -> Settings -> Runtime -> llama-server -> Native backend
                |                |              |
                |                |              +-> guard (macOS)
                |                +-> models/<quant>/
                +-> Inference / Benchmark -> loopback HTTP
                +-> Download -> pinned manifest and GGUF shards
```

The server-operation lock serializes lifecycle operations, client requests and benchmark runs. A separate download lock serializes downloads and deep verification. The guard does not acquire the server lock: it checks the native PID and its recorded process identity, sends SIGTERM only to that process on sustained critical pressure, and never mutates state. It exits when the watched process disappears or identity changes. The CLI removes stale state under its own lock. Identity uses the process PID and OS-reported start time, not mutable command-line text or process status. Unix uses ps with second resolution; Windows uses PowerShell process creation ticks. Windows shutdown is forced through the matching process object. POSIX shutdown uses SIGTERM. Failed process inspection is not treated as evidence that an existing process has exited. Stop the previous version's server before updating: older runtime state records used a different identity format.

The optimizer tries one server at a time; each trial releases the server in `finally`. Only a complete comparison with at least one eligible profile is persisted. The saved report is keyed by quantization and fingerprint of hardware/OS, runtime executable metadata, configuration and pinned model manifest. No model download happens when a profile is switched.

## Storage

- `models/<quant>/`: pinned manifest, model shards, and incomplete `.part` files.
- `.runtime/`: locks, server state, log and optimization report.
- `output/`: optional generated content.

These files are not tracked in Git. The qwen4 layout is unchanged from v0.3.0; the small model uses models/Q4_K_M/. Stop the previous server before replacing the project files, and preserve `models/`. Do not carry old server state into a new directory.
