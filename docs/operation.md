# Operation

## Local models and Cline

Download once with `uv run main.py download --model small` or `uv run main.py download --model qwen4`. Keep the `models/` directory when updating the source. The manifest pins the model revision and validates newly downloaded shards with SHA-256. `uv run main.py verify` performs full checksums on demand. Reserve disk space for the model and a download safety margin (2 GiB for small; 10 GiB for qwen4). An existing pinned revision is not silently updated.

```bash
uv run main.py start --model qwen4 --profile balanced
```

In Cline choose OpenAI Compatible, base URL `http://127.0.0.1:8080/v1`, model `qwen4`, placeholder key `local`, and the context size of the active profile. The placeholder is not authentication. Other clients on the same Mac can access this loopback endpoint. Check the native logs for actual context and device placement. For the small model, use `uv run main.py start --model small --profile eco` and model ID `qwen-coder`. Stop with `uv run main.py stop` when finished.

## Benchmark and auto

Stop the server, close heavy apps, and keep the Mac in a consistent power/thermal state. Run:

```bash
uv run main.py benchmark --model qwen4 --profile balanced
uv run main.py optimize --model qwen4
uv run main.py start --model qwen4 --profile auto
```

The benchmark uses the native `/completion` endpoint with one short C++ prompt and one longer synthetic Python prompt, 128 generated tokens each, fixed seed, greedy sampling and prompt-cache reuse disabled. It records time to first streamed token/text, native prefill/decode throughput, end-to-end throughput, sampled pressure and system swap growth. Optimization runs profiles serially from eco to maximum; the standalone benchmark measures one profile. It is a small throughput test, not a coding correctness evaluation or exhaustive parameter search.

Eligibility requires both complete samples, normal sampled pressure, available swap telemetry, and swap growth no greater than 128 MiB per sample and over startup plus both samples. If pressure remains elevated between trials, comparison stops and no new auto report is written. A failed profile cannot win. The highest median end-to-end throughput wins; within 3% of the best, the less aggressive named profile wins. The report is stored atomically in `.runtime/optimization.json`. If optimization fails, a previous report is retained; it is not replaced with fabricated results. Inspect `.runtime/optimization.json` directly for historical results. `PROFILE=auto` verifies fingerprint and quantization before resolving to a named profile. Rerun after updating weights, runtime or profile definitions, or if workload changes substantially.

## Memory protection

On macOS, startup and new Python-managed requests require normal memory pressure. The lightweight guard polls every three seconds during native server lifetime. Warning and unknown states are logged; three consecutive critical readings trigger SIGTERM to the matching owned server only. It is a best-effort graceful stop: if the OS or process is unresponsive, manually stop/inspect the server. The guard does not intercept direct Cline requests, so it cannot prevent their admission at warning pressure. The system may briefly enter pressure between samples. No `sudo`, `mlock`, GPU sysctl tuning or OS limit changes are used.

```bash
uv run main.py monitor
uv run main.py logs
uv run main.py status
uv run main.py stop
```

The monitor displays system-wide pressure and swap plus the owned server RSS (CPU-visible resident memory). RSS is not total GPU/unified-memory allocation; the monitor does not report temperature. Check Activity Monitor for these additional metrics. On platforms without macOS telemetry, the guard is not started and optimization is unavailable. The managed server can run on Windows and Linux with a compatible binary. Pressure and swap remain unavailable there; start with the small model, and monitor system resources externally.

## Troubleshooting

If Python 3.15 cannot be resolved, update uv using your platform's installation method and rerun `uv sync --locked`. If runtime flags are unavailable, update llama.cpp for your platform or try the small model. Run `uv run main.py doctor --model small` for hardware and runtime diagnostics. Check `uv run main.py logs` for errors involving KV quantization, MTP or GPU memory. Try `--model small --profile eco --gpu-layers 0` first. For qwen4, use `--profile eco`, `KV_TYPE=f16`, `MTP=false` or `--quant UD-IQ2_M` as appropriate. Changing quantization requires a different download. If model files are corrupt, remove only the affected shard or invalid `.part` file and rerun download. New shards must pass size, SHA-256 and GGUF header checks before promotion. If auto is stale, rerun optimize. Avoid concurrent benchmarks and other inference clients.

For the direct native server and other coding tools, see [Integrations](integrations.md). If memory pressure is already warning or critical before startup, close heavy applications and check Activity Monitor; substantial existing swap usage is a reason to defer model loading, not to disable the guard.
