<p align="center">
    <a href="https://github.com/paulocoutinhox/qwen-local" target="_blank" rel="noopener noreferrer">
        <img width="420" src="extras/images/logo.svg" alt="Qwen Local">
    </a>
</p>

<p align="center">
  <a href="https://github.com/paulocoutinhox/qwen-local/actions/workflows/validate.yml"><img src="https://github.com/paulocoutinhox/qwen-local/actions/workflows/validate.yml/badge.svg" alt="Qwen Local - Validate"></a>
  <a href="https://github.com/paulocoutinhox/qwen-local/blob/main/LICENSE.md"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://www.python.org"><img src="https://img.shields.io/badge/python-3.15-blue.svg" alt="Python 3.15"></a>
  <a href="https://github.com/ggml-org/llama.cpp"><img src="https://img.shields.io/badge/runtime-llama.cpp-6366f1.svg" alt="llama.cpp"></a>
</p>

<p align="center">
Run Qwen models locally with a native inference server and connect your coding tools to its API.
</p>

<br>

## 🚀 Project

Qwen Local downloads and verifies GGUF weights, manages a native llama.cpp server and streams responses for programming tasks. It provides a Python CLI for macOS, Windows and Linux, with no Python runtime dependencies. Inference runs in llama.cpp, not Python.

The project is independent of the Qwen model publisher. It does not execute generated code or implement an autonomous coding agent.

## ✨ Features

- [x] One CLI for macOS, Windows and Linux.
- [x] Small Qwen2.5-Coder 1.5B test model and Qwen4 35B-A3B model.
- [x] Resumable downloads, pinned revisions and SHA-256 validation.
- [x] Persistent server, streaming chat, one-shot demo and smoke command.
- [x] Four named profiles and native GPU layer overrides.
- [x] macOS memory protection, benchmarking and measured automatic profile selection.
- [x] Loopback OpenAI-compatible API for external clients.
- [x] Offline test suite and Ruff checks targeting Python 3.15.

Native model and GPU acceptance must still be verified on each target machine.

## 📦 Install

Install [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/getting-started/installation/), curl and a compatible [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases). Use a recent uv version that can install Python 3.15.

### macOS

```bash
brew install uv llama.cpp
```

### Windows

```powershell
winget install --id astral-sh.uv -e
```

Download the appropriate Windows CPU or GPU archive from the llama.cpp releases page, extract it and add the directory containing `llama-server.exe` and its DLLs to PATH. Open a new PowerShell and verify `llama-server --version` and `curl.exe --version`.

### Linux

Install uv with its official instructions and curl through your distribution package manager. Download a compatible llama.cpp release or build using the [official instructions](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md). Add the directory containing `llama-server` and its runtime libraries to PATH.

### All platforms

```bash
git clone https://github.com/paulocoutinhox/qwen-local.git
cd qwen-local
uv sync --locked
uv run main.py doctor --model small
```

## 💡 How to use

The simplest real inference test uses the small model (approximately 1 GB of weights):

```bash
uv run main.py smoke
```

It downloads and checks the small model, starts a server, generates a C example and stops the server if it started it. Repeated runs reuse the weights. For a CPU-only test:

```bash
uv run main.py smoke --gpu-layers 0
```

For a persistent server and custom prompt:

```bash
uv run main.py download --model small
uv run main.py start --model small --profile eco
uv run main.py run --model small --profile eco --prompt "Write a C++ thread pool."
uv run main.py stop
```

## 🧠 Models

| ID | Model | Quantization | Use |
| --- | --- | --- | --- |
| `small` | [Qwen2.5-Coder 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) | Q4_K_M | First test, CPU and lower-memory machines |
| `qwen4` (default) | [Qwen4 35B-A3B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | UD-IQ3_XXS by default | Advanced coding, compatible runtime and sufficient resources |

The large model requires substantially more disk and memory. Existing large-model downloads retain their original directory layout.

```bash
uv run main.py download --model qwen4
uv run main.py demo --model qwen4 --profile eco
```

## 🔌 Integrations

| Setting | Value |
| --- | --- |
| Base URL | `http://127.0.0.1:8080/v1` |
| Model ID | `qwen-coder` for small; `qwen4` for qwen4 |
| API key | `local` (placeholder, not authentication) |

Use Cline, Roo Code, Qwen Code, OpenCode, Aider, Python or the native web UI. The [integration guide](docs/integrations.md) includes client configuration and direct llama.cpp commands.

## ⚙️ Commands

All commands use `uv run main.py` in every supported shell. Run it without a task to see help.

```bash
uv run main.py test
uv run main.py check
uv run main.py format
uv run main.py profiles
uv run main.py doctor --model small
uv run main.py monitor
uv run main.py status
uv run main.py logs
uv run main.py command --model small --profile eco
```

On macOS, `uv run main.py optimize --model qwen4` compares profiles and saves an eligible selection for `--profile auto`. Benchmark eligibility requires macOS pressure and swap telemetry. The optimization report is saved in `.runtime/optimization.json`. Make is optional; `make setup` synchronizes dependencies and other targets wrap the CLI.

## 🖥️ Platforms

| Platform | Native backend | Notes |
| --- | --- | --- |
| macOS | Metal or CPU | Native memory telemetry and optimization |
| Windows | CPU, CUDA or Vulkan | Compatible runtime required; start with CPU |
| Linux | CPU, CUDA, Vulkan or other compatible backend | Compatible runtime required |

The backend depends on the installed llama.cpp binary and driver. CI runs offline tests using Python 3.15 on the three platforms, once per push to main except for changes limited to `extras/`.

## 📚 Documentation

- [Architecture](docs/architecture.md)
- [Configuration](docs/configuration.md)
- [Commands](docs/commands.md)
- [Operation](docs/operation.md)
- [Integrations](docs/integrations.md)
- [Validation](docs/validation.md)
- [Kanban](KANBAN.md)

## ☕ Buy me a coffee

Support the continuous development of this project.

<a href='https://ko-fi.com/A0A412XEV' target='_blank'><img height='36' style='border:0px;height:36px;' src='https://storage.ko-fi.com/cdn/kofi2.png?v=6' border='0' alt='Buy Me a Coffee at ko-fi.com' /></a>

## 📄 License

[MIT](https://opensource.org/licenses/MIT)

Copyright (c) 2026, Paulo Coutinho

Model weights and llama.cpp are distributed separately under their respective licenses.

---

Made with ❤️ by [Paulo Coutinho](https://github.com/paulocoutinhox)
