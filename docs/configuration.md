# Configuration

`config/profiles.toml` is the source of truth for named defaults. Explicit CLI options override environment variables. Select `--model small` for Qwen2.5-Coder 1.5B Q4_K_M or `--model qwen4` for the original large model.

## Profiles

| Parameter | Eco | Balanced | Performance | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Context | 4096 | 8192 | 8192 | 16384 |
| Threads | 2 | 4 | Native auto | Native auto |
| Batch | 128 | 512 | 1024 | 2048 |
| Microbatch | 64 | 256 | 512 | 512 |
| Fit target (MiB) | 6144 | 4096 | 3072 | 2048 |
| Max output tokens | 1024 | 2048 | 2048 | 4096 |
| MTP depth | Off | Off | 2 | 2 |
| KV cache K/V | q8_0 | q8_0 | q8_0 | q8_0 |

All profiles use a single slot. The qwen4 model also requests Flash Attention, mmap, lazy loading, native automatic device placement and no extra RAM prompt cache. The small model uses basic runtime flags, f16 KV cache and no MTP by default. GPU acceleration relies on the installed native runtime and driver. Set `--gpu-layers 0` for CPU-only inference. `q8_0` KV cache can reduce memory relative to f16; if the runtime/model combination rejects it, explicitly use `KV_TYPE=f16`. MTP requires weights containing the MTP head and a compatible runtime. Existing older pinned model revisions may not include it: use `MTP=false` or acquire a fresh model in a separate project directory. No silent downgrade occurs.

## Environment variables

| Variable | Meaning |
| --- | --- |
| `MODEL` | qwen4 (default) or small. |
| `GPU_LAYERS` | 0 for CPU, 1–999 for explicit offload; unset uses native default. |
| `PROFILE` | eco, balanced, performance, maximum or auto. |
| `QUANT` | qwen4: UD-IQ2_M, UD-IQ3_XXS (default), UD-IQ4_XS; small: Q4_K_M. |
| `PORT` | Loopback port (8080). |
| `CONTEXT` | Context tokens, 1024–131072. |
| `THREADS` | 1–64 or auto. |
| `BATCH` | Logical batch, up to 4096. |
| `MICROBATCH` | Physical batch, no larger than BATCH. |
| `FIT_MARGIN` | Target spare device memory in MiB, at least 2048. |
| `MAX_TOKENS` | Positive output cap smaller than context. |
| `TEMPERATURE` | Python chat sampling temperature (0.2 by default). |
| `REASONING` | Native reasoning setting: on, off or auto. |
| `MTP` | true or false. |
| `KV_TYPE` | q8_0 or f16. |
| `PROMPT` | Optional input to run/demo. |
| `OUTPUT` | Optional new output file. |

`auto` rejects overrides affecting native inference performance; `PORT`, `MAX_TOKENS` and `TEMPERATURE` remain adjustable. Quantization must match the optimization report. Optimize also rejects performance overrides, ensuring comparison of the named profiles. Changing a native setting requires a restart. Download and verify depend on `MODEL` and `QUANT`, not the active profile. CLI options are merged into a local settings mapping; the process environment is never modified.

```bash
uv run main.py demo --model small --profile eco --gpu-layers 0
uv run main.py demo --model qwen4 --profile balanced
```

The fit target is a llama.cpp device-allocation hint, not a macOS RAM reservation. Larger context and batch can increase memory use without increasing decode speed. Default settings are deliberately conservative and are not hardware-validated.
