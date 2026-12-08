# Integrations

The project exposes an OpenAI-compatible loopback endpoint. Start one managed server and reuse it across clients. The examples use the qwen4 model and balanced profile (8192 context tokens, 2048 output tokens). For the small model, use `uv run main.py start --model small --profile eco`, model ID `qwen-coder`, context 4096 and output 1024. The small model is intended for smoke tests, not reliable autonomous agent tool calling. Match client limits to the active server configuration; the server must fit the complete prompt and output budget.

## Start and verify the server

```bash
uv run main.py start --model qwen4 --profile balanced
curl --fail http://127.0.0.1:8080/health
curl --fail http://127.0.0.1:8080/v1/models
```

Use `uv run main.py status`, `uv run main.py monitor` and `uv run main.py logs` in other terminals. End with `uv run main.py stop`. If you change the port, update each client. This service is unauthenticated and bound to loopback; do not expose it publicly. Tool-calling reliability, edit quality and large agent prompts depend on the model, runtime and context; the integrations below are configuration examples, not certified agent tests. Disable cloud fallback and unnecessary telemetry in your client if offline operation is required. Approve commands and edits carefully.

## Browser and HTTP

Open `http://127.0.0.1:8080` for the llama.cpp web UI if included in the runtime build. Test the API independently of your IDE:

```bash
curl --fail http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4","messages":[{"role":"user","content":"Write a C function to add two integers."}],"max_tokens":256,"stream":false}'
```

## Python

No external SDK is required for the project CLI:

```bash
uv run main.py run --model qwen4 --profile balanced --prompt "Write a Python CSV parser." --output output/response.md
```

If building a separate application with the OpenAI SDK, install it in that application's environment and use:

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8080/v1", api_key="local")
response = client.chat.completions.create(model="qwen4", messages=[{"role": "user", "content": "Write a Python CSV parser."}], max_tokens=1024)
print(response.choices[0].message.content)
```

## Cline and Roo Code

In the extension provider settings, select OpenAI Compatible. Set the base URL to `http://127.0.0.1:8080/v1`, API key to `local`, model ID to `qwen4`, context window to `8192` and maximum output to `2048` for balanced. Use text only. Configure both Plan and Act where the client separates them. Large repository prompts may exceed the context; reduce included files or choose a larger profile only if memory allows.

- [Cline documentation](https://docs.cline.bot/)
- [Roo Code documentation](https://docs.roocode.com/)

## Qwen Code

Install the CLI from its official instructions. Start it with the OpenAI-compatible authentication type and local endpoint:

```bash
qwen --auth-type openai --model qwen4 --openai-api-key local --openai-base-url http://127.0.0.1:8080/v1
```

See [model providers](https://qwenlm.github.io/qwen-code-docs/en/users/configuration/model-providers/) for persistent provider settings. Tool calling depends on llama.cpp's chat template and parser.

## OpenCode

For the current provider configuration format, add a local model to your `opencode.json` (merge with existing settings):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "local/qwen4",
  "providers": {
    "local": {
      "name": "Qwen Local",
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": { "baseURL": "http://127.0.0.1:8080/v1" },
      "models": {
        "qwen4": {
          "modelID": "qwen4",
          "capabilities": { "tools": true, "input": ["text"], "output": ["text"] },
          "limit": { "context": 8192, "output": 2048 }
        }
      }
    }
  }
}
```

Run `opencode` in your project. Older versions use a different provider schema; consult the [OpenCode models documentation](https://opencode.ai/docs/models/) for your installed version. If tool calling fails, check the server logs and test plain chat first.

## Aider

From a Git working directory with Aider installed (Bash syntax; on Windows set `$env:OPENAI_API_BASE` and `$env:OPENAI_API_KEY` in PowerShell before invoking Aider):

```bash
OPENAI_API_BASE=http://127.0.0.1:8080/v1 OPENAI_API_KEY=local aider --model openai/qwen4 --no-auto-commits
```

See [OpenAI-compatible API configuration](https://aider.chat/docs/llms/openai-compat.html). Review edits before committing.

## llama.cpp directly

Use the same locally downloaded model without Python orchestration. Stop the managed server before occupying the same port. Print the exact command for a profile:

```bash
uv run main.py stop
uv run main.py command --model qwen4 --profile eco
```

Copy the printed command into your terminal (PowerShell on Windows, a POSIX shell on macOS/Linux). To obtain the smaller model command, download it first and use `uv run main.py command --model small --profile eco --gpu-layers 0`. For example, from the repository root with the default quantization already downloaded:

```bash
llama-server \
  -m models/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf \
  --alias qwen4 --host 127.0.0.1 --port 8080 \
  -c 4096 -np 1 -t 2 -tb 2 -b 128 -ub 64 \
  --load-mode mmap --lazy-mode on -fa on --fit on --fit-target 6144 \
  --cache-ram 0 --reasoning off --jinja --cache-type-k q8_0 --cache-type-v q8_0
```

Keep both shards together. Ctrl+C stops the foreground server. The managed memory guard and lifecycle commands do not control this manually started process. Check Activity Monitor before starting and while it runs. Do not use the project Python client against an unowned server; use HTTP or an external client.

The native runtime can also download independently using `llama-server -hf unsloth/Qwen4-35B-A3B-GGUF:UD-IQ3_XXS` with the appropriate flags. Its cache is separate from the project's model store. See the [model card](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) and [server reference](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).

## Windows and Linux

The managed CLI works with a compatible llama.cpp executable on Windows and Linux. The automatic memory guard and optimization remain macOS-only. For a lower-memory machine, use `uv run main.py smoke --gpu-layers 0` first. For independent native use, choose a CPU or compatible GPU release and a smaller model. For example, with a recent CPU-capable runtime on the PATH:

```powershell
llama-server.exe -hf Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q4_K_M --alias qwen-coder --host 127.0.0.1 --port 8080 -ngl 0 -c 4096 -np 1 -t 4
```

On Linux use `llama-server` instead of `llama-server.exe`. This independent 7B example is a starting point, not a benchmark or managed model catalogue entry. Set client model ID to `qwen-coder`. Do not force GPU offload on older GPUs without testing compatibility and available VRAM. Hosted CI uses small offline tests, not production model inference.
