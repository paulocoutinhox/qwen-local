<h1 align="center">Qwen Local</h1>
<p align="center">Run Qwen locally with Python, uv and llama.cpp, and connect your coding tools to a local API.</p>
<p align="center">
  <a href="https://github.com/paulocoutinhox/qwen-local/actions/workflows/validate.yml"><img src="https://github.com/paulocoutinhox/qwen-local/actions/workflows/validate.yml/badge.svg?branch=main" alt="Validate"></a>
  <img src="https://img.shields.io/badge/Python-3.15-blue?style=flat" alt="Python 3.15">
</p>

## 🚀 Project

Qwen Local automates downloading quantized GGUF weights, starting a native llama.cpp server and streaming code generation. It is designed for Apple Silicon Macs and provides a loopback OpenAI-compatible API for coding assistants. Python orchestrates the native runtime; it does not execute generated code or implement an autonomous agent.

## ✨ Features

- Download weights once, resume transfers and verify SHA-256 checksums.
- Run a persistent server or a one-shot demo that releases its own server.
- Choose four performance profiles or a locally measured automatic profile.
- Monitor macOS memory pressure and swap; stop the owned server under sustained critical pressure.
- Stream responses to the terminal or save them to a new file.
- Connect Cline, Qwen Code, OpenCode, Aider and compatible API clients.

## 📦 Install

Use an Apple Silicon Mac with [Homebrew](https://brew.sh), Git, Make, curl and a recent [llama.cpp](https://github.com/ggml-org/llama.cpp) build supporting Qwen 4. Reserve at least 40 GB of free SSD space for the default model and download headroom. Installation and the first download require internet access. The project uses Python 3.15; update uv if an older installation cannot resolve it.

```bash
git clone https://github.com/paulocoutinhox/qwen-local.git
cd qwen-local
make setup
make doctor
make download
```

## 💡 How to use

```bash
make demo PROFILE=eco PROMPT='Write a C++23 thread pool.'
```

The demo streams the answer and stops the server if it started it. Use `make all` for setup, diagnostics, download and demo in one step. For a persistent server:

```bash
make start PROFILE=balanced
make run PROFILE=balanced PROMPT='Write a FastAPI application.'
make stop
```

While the server runs, configure your coding tool with `http://127.0.0.1:8080/v1`, model ID `qwen4`, and placeholder API key `local` if required. The key is not authentication. See [integrations](docs/integrations.md) for client-specific examples and direct llama.cpp commands.

## ⚙️ Commands

| Command | Purpose |
| --- | --- |
| `make help` | List every task. |
| `make command PROFILE=eco` | Print the native server command. |
| `make profiles` | Inspect named settings. |
| `make monitor` | Watch memory pressure, swap and server RSS. |
| `make optimize` | Benchmark all profiles and save the fastest eligible one. |
| `make performance` | Inspect the saved benchmark report. |
| `make start PROFILE=auto` | Use the measured selection. |
| `make check` | Run lint and offline tests. |

## 🖥️ Platforms

The managed inference workflow targets macOS on Apple Silicon. Linux is used for offline tests; native Windows lifecycle and memory protection are not implemented. On Windows and Linux, llama.cpp can be used independently with a suitable model and backend. Standard GitHub-hosted runners run offline checks, not this large model. See [operation](docs/operation.md) and [integrations](docs/integrations.md).

## 📚 Documentation

Read the [documentation index](docs/README.md) for configuration, profiles, commands, architecture, client integrations, troubleshooting and validation. Track planned work in the [project Kanban](KANBAN.md).
