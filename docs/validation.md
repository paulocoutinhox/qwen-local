# Validation

## Local checks

```bash
uv sync --locked
uv run main.py test
uv run main.py format
uv run main.py check
```

The offline tests cover existing model, lifecycle and inference paths plus profile resolution, native arguments, stale auto reports, native streaming benchmark metrics, sample eligibility, tie-breaking, cleanup after benchmark failure, pressure mapping, swap parsing and guard process identity checks. Regression coverage also checks restart preflight, rejection of invalid prompts before downloading, invalid GGUF headers before publishing, malformed stream events and continuation after failed runtime checks during profile comparison. Tests use synthetic weights and HTTP responses; they do not prove model accuracy or native speed.

## Native acceptance

```bash
uv run main.py doctor --model small
uv run main.py smoke --gpu-layers 0
uv run main.py download --model qwen4
uv run main.py demo --model qwen4 --profile eco
```

Confirm the native logs show the selected backend and intended context. On macOS, run `uv run main.py benchmark --model qwen4` and `uv run main.py optimize --model qwen4` when sufficient memory is available; confirm KV cache and MTP behavior. Confirm pressure telemetry, swap readings and guard logs on the target Mac. Test Cline independently. Do not intentionally induce critical pressure on a working machine. The guard's signal behavior is tested using mocks.

## Security and limits

The server is loopback-only and unauthenticated; other local processes can connect. The project uses explicit argument lists, validates model manifest metadata and checks new downloads. First-download trust rests on Hugging Face metadata and TLS, not independent publisher authentication. Generated code is not executed. Logs, output and models remain local. The project directory is trusted; process identity checks are not a security sandbox. The guard cannot guarantee memory availability, thermal limits or termination of an unresponsive process. External clients are not admission-controlled.

## Delivery scope

The source repository contains no model weights, environment, benchmark report, cache or log. The CI workflow runs lint and offline tests using Python 3.15 only, with one job per OS (macOS, Windows and Ubuntu). A push to `main` starts one workflow run unless all changed paths are under `extras/`. A push that changes both `extras/` and application code (or any other non-ignored path) still triggers validation. Newer runs cancel obsolete runs in the same concurrency group. The previous Python versions are not part of the matrix. See the Actions tab for the status of the actual commit. Real model downloads, Metal inference, memory telemetry, coding-agent compatibility and benchmark results require validation on target hardware. Hosted runner checks do not establish native inference performance.

## References

- [llama.cpp server flags and native API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- [Unsloth Qwen 4 guide](https://unsloth.ai/docs/models/qwen4)
- [Apple XNU memory pressure implementation](https://github.com/apple-oss-distributions/xnu/blob/main/doc/vm/memorystatus_notify.md)
- [Owner skills](https://github.com/paulocoutinhox/skills)
