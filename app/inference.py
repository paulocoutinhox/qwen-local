import http.client
import json
import os
import sys
import tempfile
import time
from collections.abc import Iterable, Iterator
from pathlib import Path

from app.local_http import connection
from app.settings import Settings

SYSTEM_PROMPT = "You are an expert software engineer. Write correct, maintainable code. Answer in the user's language. Source code and comments must be in English."


def stream_events(response: Iterable[bytes], *, native: bool = False) -> Iterator[dict]:
    for line in response:
        line = line.decode("utf-8").strip()
        if not line.startswith("data:"):
            continue

        payload = line[5:].strip()
        if payload == "[DONE]":
            return

        if payload:
            event = json.loads(payload)
            if not isinstance(event, dict):
                raise ValueError("Expected a JSON object in the completion stream.")

            yield event
            if native and event.get("stop") is True:
                return

    raise RuntimeError("Stream closed without a completion sentinel.")


def save_response(path: Path, response: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, filename = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temporary_path = Path(filename)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(response)

        os.link(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)


def validate_request(prompt: str, output: Path | None) -> None:
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if output is not None and (output.exists() or output.is_symlink()):
        raise FileExistsError(f"Output already exists: {output}")


def generate(settings: Settings, prompt: str, output: Path | None = None) -> None:
    validate_request(prompt, output)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}]
    payload = {"model": settings.alias, "messages": messages, "temperature": settings.temperature, "max_tokens": settings.max_tokens, "stream": True, "stream_options": {"include_usage": True}}
    headers = {"Content-Type": "application/json", "Authorization": "Bearer local"}

    start_time = time.perf_counter()
    first = None
    chunks = []
    tokens = None
    finish = None
    client = connection(settings.port, timeout=300)
    try:
        client.request("POST", "/v1/chat/completions", body=json.dumps(payload).encode("utf-8"), headers=headers)
        with client.getresponse() as response:
            if response.status != 200:
                detail = response.read(8192).decode("utf-8", errors="replace")
                raise RuntimeError(f"Local HTTP {response.status}: {detail}")

            for event in stream_events(response):
                if event.get("error"):
                    raise RuntimeError(str(event["error"]))

                if event.get("usage"):
                    tokens = event["usage"].get("completion_tokens")

                for choice in event.get("choices", []):
                    finish = choice.get("finish_reason") or finish
                    content = choice.get("delta", {}).get("content")
                    if content:
                        if first is None:
                            first = time.perf_counter()

                        print(content, end="", flush=True)
                        if output is not None:
                            chunks.append(content)
    except http.client.HTTPException as error:
        raise RuntimeError(f"Local HTTP transport failed: {error}") from error
    finally:
        client.close()

    end = time.perf_counter()
    if finish is None:
        raise RuntimeError("Stream ended without a completion finish reason.")

    if finish not in ("stop", "length"):
        raise RuntimeError(f"Unexpected completion finish reason: {finish}")

    print(f"\n\nElapsed: {end - start_time:.2f}s | Finish: {finish}", file=sys.stderr)
    if first is not None:
        print(f"Time to first text: {first - start_time:.2f}s", file=sys.stderr)

    if tokens is not None:
        print(f"Completion tokens: {tokens} | End-to-end tokens/s: {tokens / max(end - start_time, 0.001):.2f}", file=sys.stderr)

    if finish == "length":
        print("Output reached the token limit and may be incomplete.", file=sys.stderr)

    if output is not None:
        save_response(output, "".join(chunks))
        print(f"Response saved to {output}", file=sys.stderr)
